import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from queue import Queue, Empty
from .settings import NODE, ROOT, WIN
from .report import validate, observation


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


def run(settings, work, row, level, cancelled, save):
    work.mkdir(parents=True,mode=0o700)
    deadline = time.monotonic()+settings.levels[level]["seconds"]
    result = dict(history=[],events=[],turns=0,run=work.name)
    status = "prepare_error"
    try:
        prepared = []
        env = dict(os.environ,PYTHONUTF8="1")
        rc = process_lines([sys.executable,ROOT/"backend/prepare.py",settings.prepare],
                           row,work,env,deadline,cancelled,lambda line:prepared.append(json.loads(line)))
        if rc or len(prepared)!=1 or not isinstance(prepared[0],dict):
            raise End(status)
        snapshot = prepared[0].get("snapshot","")
        if not isinstance(snapshot,str) or not re.fullmatch("[A-Za-z0-9._:-]{1,256}",snapshot):
            reason = prepared[0].get("error")
            result["reason"] = reason if reason in ("download_failed","mismatch","invalid_log","not_found") else status
            raise End(status)
        result.update(snapshot=snapshot,status="running")
        save(result)
        status = "worker_error"
        cfg = settings.profile(level,snapshot,work.name)
        (work/"run.json").write_text(json.dumps(cfg,allow_nan=False),encoding="utf8")
        task = dict(query=row["query"],verdict=row["verdict"],snapshot=snapshot,
                    context=prepared[0].get("context",""))
        final = {}
        offset = 0
        def consume(data):
            nonlocal offset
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
            elif tag=="budget":
                final["exhausted"] = True
            elif tag=="final":
                final.update(e)
        rc = process_lines([NODE,ROOT/"build/worker.mjs","run.json"],task,work,
                           dict(settings.env,DSH_HOME=str(work)),deadline,cancelled,consume)
        if final.get("exhausted"):
            raise End("budget")
        if rc or (final.get("reason") or {}).get("kind")!="completed":
            raise End("model_error" if "reason" in final else status)
        status = "invalid_report"
        # Native Headless final is lossless even when intermediate events were clipped.
        report = json.loads(final["text"])
        status = validate(report,result["history"],snapshot)
        result["report"] = report
    except End as exc:
        status = str(exc)
    except (ValueError,TypeError,OSError,KeyError,RecursionError):
        # Never expose model contents, credentials or internal tracebacks to the web.
        pass
    return dict(result,status=status)
