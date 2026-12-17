import json
import sqlite3
from .report import interrupt_observations
from contextlib import contextmanager
from datetime import datetime
from uuid import uuid4

GOOD = {"submitted","insufficient"}
ACTIVE = {"running","pending"}


def parse(raw):
    rows, ids = [],set()
    for line, text in enumerate(raw.decode("utf-8-sig").splitlines(),1):
        if not text.strip():
            continue
        try:
            row = json.loads(text)
            if not isinstance(row,dict):
                raise ValueError()
            json.dumps(row,ensure_ascii=False,allow_nan=False).encode()
            if type(row.get("id")) not in (str,int):
                raise ValueError()
            row["id"] = str(row["id"])
            verdict = row.get("verdict")
            if (row["id"] in ids or not all(isinstance(row.get(k),str) and row[k].strip() for k in ("id","query"))
                    or not ((isinstance(verdict, str) and verdict.strip()) or isinstance(verdict, dict) and verdict)):
                raise ValueError()
            ids.add(row["id"])
            rows.append((line,json.dumps(row),"pending"))
        except (ValueError,TypeError,RecursionError):
            rows.append((line,json.dumps(dict(id=f"line-{line}",query="无效样本",verdict="")),"invalid_row"))
    if not 1<=len(rows)<=500:
        raise ValueError("row count")
    return rows


def verdict_text(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2)


class Store:
    def __init__(self, base):
        base.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.db = base/"diagnose.sqlite"
        with self.tx() as db:
            db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS batches(
              id TEXT PRIMARY KEY,name TEXT,file TEXT,level TEXT,time TEXT,stopped INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS samples(
              batch TEXT,line INTEGER,raw TEXT,state TEXT,result TEXT,PRIMARY KEY(batch,line));
            CREATE INDEX IF NOT EXISTS queue ON samples(state);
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
        con = sqlite3.connect(self.db,timeout=15)
        con.row_factory = sqlite3.Row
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
            db.executemany("INSERT INTO samples(batch,line,raw,state) VALUES(?,?,?,?)",
                           [(bid,*r) for r in rows])
        return bid

    def claim(self, legacy_selection=None):
        with self.tx(True) as db:
            job = db.execute("""SELECT s.rowid,s.*,b.level,b.selection FROM samples s JOIN batches b
                ON b.id=s.batch WHERE state='pending' AND NOT stopped ORDER BY s.rowid LIMIT 1""").fetchone()
            if job:
                db.execute("UPDATE samples SET state='running' WHERE rowid=?",(job["rowid"],))
                job = dict(job)
                if job["selection"] is None and legacy_selection is not None:
                    job["selection"] = json.dumps(legacy_selection)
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

    def batches(self, bid=None):
        with self.tx() as db:
            db.execute("BEGIN")
            rows = db.execute("""SELECT b.*,count(*) total,
                sum(state NOT IN ('pending','running')) done,
                sum(state NOT IN ('pending','running','submitted','insufficient','cancelled')) failed,
                sum(state IN ('invalid_row','prepare_error')) preparation,
                sum(state NOT IN ('pending','running','submitted','insufficient','invalid_row')) retryable
                FROM batches b JOIN samples s ON s.batch=b.id
                WHERE (? IS NULL OR b.id=?) GROUP BY b.id ORDER BY b.rowid DESC""",(bid,bid))
            batches = []
            for row in rows:
                batch = dict(row)
                selection = json.loads(batch.pop("selection") or "null")
                if selection:
                    batch.update(provider=selection["provider"], model=selection["model"])
                batches.append(batch)
            if bid is None:
                return batches
            if not batches:
                raise KeyError()
            items = []
            for s in db.execute("SELECT * FROM samples WHERE batch=? ORDER BY line",(bid,)):
                row = json.loads(s["raw"])
                state = s["state"]
                result = json.loads(s["result"] or "{}")
                result.pop("acceptedStatus", None)
                if state!="pending":
                    result.update(status=state,id=row["id"])
                items.append(dict(id=row["id"],query=row["query"],verdict=verdict_text(row["verdict"]),
                                  line=s["line"],running=state=="running",result=result or None))
            return dict(batches[0],items=items)
