import json
import sqlite3
from .report import interrupt_observations
from .sample import parse, verdict_text  # Keep existing imports available to callers.
from contextlib import contextmanager
from datetime import datetime
from uuid import uuid4

GOOD = {"submitted","insufficient"}


class Store:
    def __init__(self, base, busy_timeout=30):
        base.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.db = base/"diagnose.sqlite"
        self.busy_timeout = busy_timeout
        with self.tx() as db:
            db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS batches(
              id TEXT PRIMARY KEY,name TEXT,file TEXT,level TEXT,time TEXT,stopped INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS samples(
              batch TEXT,line INTEGER,raw TEXT,state TEXT,result TEXT,PRIMARY KEY(batch,line));
            CREATE INDEX IF NOT EXISTS queue ON samples(state);
            CREATE INDEX IF NOT EXISTS batch_status ON samples(batch,state,line);
            CREATE TABLE IF NOT EXISTS attempts(batch TEXT,line INTEGER,state TEXT,result TEXT);
            """)
            if "selection" not in {column["name"] for column in db.execute("PRAGMA table_info(batches)")}:
                db.execute("ALTER TABLE batches ADD COLUMN selection TEXT")
            for sample in db.execute("SELECT rowid,result FROM samples WHERE state='running'").fetchall():
                result = json.loads(sample["result"] or "{}")
                accepted = result.pop("acceptedStatus", None)
                state = accepted if accepted in GOOD and result.get("report") else "interrupted"
                interrupt_observations(result.get("history", []))
                db.execute("UPDATE samples SET state=?,result=? WHERE rowid=?", (state, json.dumps(result), sample["rowid"]))

    @contextmanager
    def tx(self,write=False):
        # StreamingResponse may advance its synchronous iterator on different
        # worker threads; each connection still belongs to one serial operation.
        con = sqlite3.connect(self.db,timeout=self.busy_timeout,check_same_thread=False)
        con.row_factory = sqlite3.Row
        con.create_function("casefold", 1, lambda value: str(value or "").casefold())
        try:
            with con:
                if write:
                    con.execute("BEGIN IMMEDIATE")
                yield con
        finally:
            con.close()

    def create(self, name, file, level, rows, selection=None):
        bid = uuid4().hex
        with self.tx(True) as db:
            db.execute("INSERT INTO batches(id,name,file,level,time,selection) VALUES(?,?,?,?,?,?)",
                       (bid,name,file,level,datetime.now().isoformat(sep=" ",timespec="seconds"),
                        json.dumps(selection) if selection is not None else None))
            inserted = db.executemany("INSERT INTO samples(batch,line,raw,state) VALUES(?,?,?,?)",
                                      ((bid,*r) for r in rows))
            if not inserted.rowcount:
                raise ValueError("empty batch")
        return bid

    def claim(self, legacy_selection=None, legacy_budget=None):
        with self.tx(True) as db:
            job = db.execute("""SELECT s.rowid,s.*,b.level,b.selection FROM samples s JOIN batches b
                ON b.id=s.batch WHERE state='pending' AND NOT stopped ORDER BY s.rowid LIMIT 1""").fetchone()
            if job:
                db.execute("UPDATE samples SET state='running' WHERE rowid=?",(job["rowid"],))
                job = dict(job)
                selection = json.loads(job["selection"]) if job["selection"] else legacy_selection
                if selection is not None and legacy_budget is not None and "budget" not in selection:
                    budget = legacy_budget(job["level"])
                    if budget is not None:
                        selection = dict(selection, budget=budget)
                if selection is not None and job["selection"] != json.dumps(selection):
                    job["selection"] = json.dumps(selection)
                    db.execute("UPDATE batches SET selection=? WHERE id=?", (job["selection"], job["batch"]))
                return job

    def save(self, job, result):
        with self.tx(True) as db:
            db.execute("UPDATE samples SET state=?,result=? WHERE rowid=? AND state='running'",
                       (result["status"],json.dumps(result),job["rowid"]))

    def stopped(self, bid):
        with self.tx() as db:
            return db.execute("SELECT stopped FROM batches WHERE id=?",(bid,)).fetchone()[0]

    def change(self, bid, action):
        with self.tx(True) as db:
            if not db.execute("SELECT 1 FROM batches WHERE id=?",(bid,)).fetchone():
                raise KeyError()
            if action=="stop":
                db.execute("UPDATE batches SET stopped=1 WHERE id=?",(bid,))
                db.execute("UPDATE samples SET state='cancelled' WHERE batch=? AND state='pending'",(bid,))
            else:
                if db.execute("SELECT 1 FROM samples WHERE batch=? AND state IN ('pending','running')",(bid,)).fetchone():
                    raise ValueError("busy")
                where = " WHERE batch=? AND state NOT IN ('submitted','insufficient','invalid_row')"
                db.execute("INSERT INTO attempts SELECT batch,line,state,result FROM samples"+where,(bid,))
                db.execute("UPDATE samples SET state='pending',result=NULL"+where,(bid,))
                db.execute("UPDATE batches SET stopped=0 WHERE id=?",(bid,))

    def _summaries(self, db, bid=None, offset=None, limit=None):
        sql = """SELECT b.*,count(*) total,
                sum(state NOT IN ('pending','running')) done,
                sum(state NOT IN ('pending','running','submitted','insufficient','cancelled')) failed,
                sum(state IN ('invalid_row','prepare_error')) preparation,
                sum(state NOT IN ('pending','running','submitted','insufficient','invalid_row')) retryable
                FROM batches b JOIN samples s ON s.batch=b.id"""
        params = []
        if limit is not None:
            # Select only the requested recent batches before aggregating their
            # sample counts, rather than aggregating every historical batch.
            sql += " WHERE b.id IN (SELECT id FROM batches ORDER BY rowid DESC LIMIT ? OFFSET ?)"
            params = [limit, offset]
        elif bid is not None:
            sql += " WHERE b.id=?"
            params = [bid]
        sql += " GROUP BY b.id ORDER BY b.rowid DESC"
        batches = []
        for row in db.execute(sql, params):
            batch = dict(row)
            selection = json.loads(batch.pop("selection") or "null")
            if selection:
                batch.update(provider=selection["provider"], model=selection["model"])
                for key in ("budget", "levelLabel"):
                    if key in selection:
                        batch[key] = selection[key]
            batches.append(batch)
        return batches

    @staticmethod
    def _item(s, *, brief=False):
        state = s["state"]
        if brief:
            result = None if state == "pending" else dict(status=state)
            return dict(id=s["id"], query=s["query"], line=s["line"],
                        running=state=="running", result=result)
        row = json.loads(s["raw"])
        result = json.loads(s["result"] or "{}")
        result.pop("acceptedStatus", None)
        if state!="pending":
            result.update(status=state,id=row["id"])
        return dict(id=row["id"],query=row["query"],verdict=verdict_text(row["verdict"]),
                    line=s["line"],running=state=="running",result=result or None)

    def batches(self, bid=None, *, summary=False):
        with self.tx() as db:
            db.execute("BEGIN")
            batches = self._summaries(db, bid)
            if bid is None:
                return batches
            if not batches:
                raise KeyError()
            if summary:
                return batches[0]
            return dict(batches[0],items=[self._item(s) for s in db.execute(
                "SELECT * FROM samples WHERE batch=? ORDER BY line", (bid,))])

    def batch_page(self, offset, limit):
        with self.tx() as db:
            db.execute("BEGIN")
            total = db.execute("SELECT count(*) FROM batches").fetchone()[0]
            return dict(items=self._summaries(db, offset=offset, limit=limit),
                        total=total, offset=offset, limit=limit)

    def sample_page(self, bid, offset, limit, query="", state="", anchor=None):
        states = {"prep": ("invalid_row", "prepare_error"), "cancelled": ("cancelled",),
                  "ok": ("submitted",), "warn": ("insufficient",),
                  "running": ("running",), "pending": ("pending",)}
        if state and state not in states and state != "fail":
            raise ValueError("invalid state")
        where, params = "batch=?", [bid]
        if query:
            where += " AND instr(casefold(json_extract(raw,'$.id') || ' ' || json_extract(raw,'$.query')), ?) > 0"
            params.append(query.casefold())
        if state in states:
            values = states[state]
            where += " AND state IN (" + ",".join("?" for _ in values) + ")"
            params.extend(values)
        elif state == "fail":
            where += " AND state NOT IN ('pending','running','submitted','insufficient','invalid_row','prepare_error','cancelled')"
        with self.tx() as db:
            db.execute("BEGIN")
            if not db.execute("SELECT 1 FROM batches WHERE id=?", (bid,)).fetchone():
                raise KeyError()
            total = db.execute("SELECT count(*) FROM samples WHERE " + where, params).fetchone()[0]
            if anchor is not None:
                before = db.execute("SELECT count(*) FROM samples WHERE " + where + " AND line < ?", (*params, anchor)).fetchone()[0]
                offset = before // limit * limit
            offset = min(offset, max(0, (total - 1) // limit * limit))
            rows = db.execute("SELECT line,json_extract(raw,'$.id') id,json_extract(raw,'$.query') query,state FROM samples WHERE " + where +
                              " ORDER BY line LIMIT ? OFFSET ?", (*params,limit,offset))
            return dict(items=[self._item(s, brief=True) for s in rows], total=total, offset=offset, limit=limit)

    def sample(self, bid, line):
        with self.tx() as db:
            row = db.execute("SELECT * FROM samples WHERE batch=? AND line=?", (bid, line)).fetchone()
            if row is None:
                raise KeyError()
            return self._item(row)

    def export(self, bid):
        with self.tx() as db:
            db.execute("BEGIN")
            level = db.execute("SELECT level FROM batches WHERE id=?", (bid,)).fetchone()[0]
            for s in db.execute("SELECT * FROM samples WHERE batch=? ORDER BY line", (bid,)):
                item = self._item(s)
                row = dict(item, batch=bid, level=level)
                result = item["result"] or {}
                if "provider" in result and "model" in result:
                    row.update(provider=result["provider"], model=result["model"])
                yield json.dumps(row, ensure_ascii=False) + "\n"
