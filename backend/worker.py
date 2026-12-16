import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from queue import Queue, Empty
from .settings import ModelUnavailable, NODE, ROOT, WIN
from .report import observation
from .storage import verdict_text
from .verdict import presentation


class End(Exception):
    pass


def terminate(process):
    if WIN:
        subprocess.run(["taskkill.exe","/F","/T","/PID",str(process.pid)],
                       capture_output=True,check=False)
    else:
        try:
            os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:
            pass
    if process.poll() is None:
        process.kill()
    process.wait()


def process_lines(cmd, body, work, env, deadline, cancelled, handler):
    # A separate pipe reader works with both Windows and POSIX subprocesses.
    p = subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                         start_new_session=not WIN)
    lines = Queue()
    def pump():
        try:
            with p.stdin:
                p.stdin.write(json.dumps(body,ensure_ascii=False).encode()+b"\n")
            with p.stdout:
                for line in p.stdout:
                    lines.put(line)
        except OSError:
            pass
        finally:
            lines.put(None)
    thread = threading.Thread(target=pump,daemon=True)
    thread.start()
    try:
        eof = False
        while not eof or p.poll() is None:
            reason = cancelled()
            if reason:
                raise End(reason)
            if time.monotonic() >= deadline:
                raise End("timeout")
            try:
                data = lines.get(timeout=.15)
            except Empty:
                continue
            if data is None:
                eof = True
            else:
                handler(data)
        return p.wait()
    finally:
        if p.poll() is None:
            terminate(p)
        thread.join(2)


def run(settings, work, row, level, cancelled, save, selection=None):
    work.mkdir(parents=True,mode=0o700)
    deadline = time.monotonic()+settings.levels[level]["seconds"]
    result = dict(history=[],events=[],turns=0,run=work.name)
    status = "prepare_error"
    accepted = None
    try:
        selection = selection or settings.plan()
        provider, worker_env = settings.connection(selection)
        prepared = []
        env = dict(os.environ,PYTHONUTF8="1")
        rc = process_lines([sys.executable,ROOT/"backend/prepare.py",settings.prepare],
                           row,work,env,deadline,cancelled,lambda line:prepared.append(json.loads(line)))
        if rc or len(prepared)!=1 or not isinstance(prepared[0],dict):
            raise End(status)
        verdict_view = presentation(prepared[0].get("verdictView"))
        if verdict_view is not None:
            result["verdictView"] = verdict_view
        snapshot = prepared[0].get("snapshot","")
        if not isinstance(snapshot,str) or not re.fullmatch("[A-Za-z0-9._:-]{1,256}",snapshot):
            reason = prepared[0].get("error")
            result["reason"] = reason if reason in ("download_failed","mismatch","invalid_log","not_found") else status
            raise End(status)
        result.update(snapshot=snapshot, status="running", provider=selection["provider"], model=selection["model"])
        save(result)
        status = "worker_error"
        cfg = settings.profile(level,snapshot,work.name,selection,provider)
        (work/"run.json").write_text(json.dumps(cfg,allow_nan=False),encoding="utf8")
        task = dict(query=row["query"],verdict=verdict_text(row["verdict"]),snapshot=snapshot,
                    context=prepared[0].get("context",""))
        final = {}
        offset = 0
        def consume(data):
            nonlocal offset, accepted
            try:
                e = json.loads(data)
            except ValueError:
                return
            if not isinstance(e,dict):
                return
            tag = e.get("type")
            if tag=="session":
                result["session"] = e["sessionId"]
            elif tag=="observation":
                with (work/"observations.jsonl").open("rb") as stream:
                    stream.seek(offset)
                    event = json.loads(stream.readline())
                    offset = stream.tell()
                if event["callId"]!=e["callId"]:
                    raise End("invalid_evidence")
                try:
                    result["history"].append(observation(event,snapshot,result["history"]))
                except ValueError as ex:
                    raise End("invalid_evidence") from ex
                save(result)
            elif tag=="status" and e.get("phase") in ("step_start","step_end"):
                result["events"].append({k:e[k] for k in ("phase","step","usage") if k in e})
                if e["phase"]=="step_end":
                    result["turns"]+=1
            elif tag=="checkpoint":
                result["events"].append({"phase":e["phase"]})
            elif tag=="pruned":
                result["events"].append({"phase":"context_pruned", **{k:e[k] for k in ("callId","step","time","seq")}})
                save(result)
            elif tag=="judgment":
                checks = {h["callId"] for h in result["history"]}
                evidence = {h["result"].get("id") for h in result["history"] if h["kind"] == "execution"}
                if set(e["callIds"]) <= checks and set(e["evidenceIds"]) <= evidence:
                    result.setdefault("judgments", []).append({k:e[k] for k in ("step", "callIds", "evidenceIds", "text")})
                    save(result)
            elif tag=="correction":
                result.setdefault("corrections", []).append(e["message"])
                save(result)
            elif tag=="report_accepted" and accepted is None and e.get("status") in ("submitted", "insufficient"):
                accepted = e["status"]
                result.update(report=e["report"], acceptedStatus=accepted)
                save(result)
            elif tag=="budget":
                final["exhausted"] = True
            elif tag=="final":
                final.update(e)
        rc = process_lines([NODE,ROOT/"build/worker.mjs","run.json"],task,work,
                           dict(worker_env,DSH_HOME=str(work)),deadline,cancelled,consume)
        if accepted:
            status = accepted
        elif final.get("exhausted"):
            raise End("budget")
        elif rc or (final.get("reason") or {}).get("kind")!="completed":
            raise End("model_error" if "reason" in final else status)
        else:
            result.setdefault("corrections", []).append("模型结束前未通过 submit_report 提交报告")
            status = "invalid_report"
    except ModelUnavailable as exc:
        status = "model_unavailable"
        result["reason"] = str(exc)
    except End as exc:
        status = accepted or str(exc)
    except (ValueError,TypeError,OSError,KeyError,RecursionError):
        # Never expose model contents, credentials or internal tracebacks to the web.
        pass
    result.pop("acceptedStatus", None)
    return dict(result,status=accepted or status)
