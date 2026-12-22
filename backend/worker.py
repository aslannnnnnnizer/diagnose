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
from .report import interrupt_observations, observation
from .sample import verdict_text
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
            if deadline is not None and time.monotonic() >= deadline:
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
    budget = (selection or {}).get("budget") or settings.budget(level)
    deadline = None if budget["seconds"] is None else time.monotonic()+budget["seconds"]
    result = dict(history=[],events=[],turns=0,run=work.name)
    status = "prepare_error"
    accepted = None
    journal = work/"observations.jsonl"
    offset = 0
    positions = {}

    def read_observation(stream, notification=None):
        nonlocal offset
        line = stream.readline()
        # A killed worker may leave a partial last line. Only replay complete records.
        if not line.endswith(b"\n"):
            if notification is not None:
                raise End("invalid_evidence")
            return False
        try:
            event = json.loads(line)
            call_id = event["callId"]
            phase = event.get("phase")
            if notification is not None and (call_id, phase) != (notification["callId"], notification.get("phase")):
                raise ValueError("observation notification mismatch")
            history = result["history"]
            position_key = (event["step"], call_id)
            index = positions.get(position_key)
            if index is not None and (phase == "started" or history[index]["result"]["status"] != "running"):
                raise ValueError("duplicate observation")
            entry = observation(event, result["snapshot"], history)
            if index is None:
                positions[position_key] = len(history)
                history.append(entry)
            else:
                history[index] = entry
        except (ValueError, KeyError, TypeError, RecursionError) as ex:
            raise End("invalid_evidence") from ex
        offset = stream.tell()
        return True

    try:
        selection = selection or settings.plan()
        selection = dict(selection,budget=budget)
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
        result["investigationDeclarations"] = cfg["declarations"]
        (work/"run.json").write_text(json.dumps(cfg,allow_nan=False),encoding="utf8")
        task = dict(query=row["query"],verdict=verdict_text(row["verdict"]),snapshot=snapshot,
                    context=prepared[0].get("context",""))
        final = {}
        def consume(data):
            nonlocal accepted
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
                with journal.open("rb") as stream:
                    stream.seek(offset)
                    read_observation(stream, e)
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
            elif tag=="investigation_notice":
                entry = {k: e[k] for k in ("step", "callId", "message", "blocked") if k in e}
                result.setdefault("investigationNotices", []).append(entry)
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
        elif ((final.get("reason") or {}).get("error") or {}).get("code") == "CONTEXT_WINDOW_EXCEEDED":
            raise End("context_overflow")
        elif ((final.get("reason") or {}).get("error") or {}).get("code") == "STRICT_TOOL_UNSUPPORTED":
            raise End("strict_tool_unsupported")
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
    finally:
        # process_lines has stopped the worker before control reaches here. Its
        # journal may contain records whose stdout notifications were still queued.
        try:
            with journal.open("rb") as stream:
                stream.seek(offset)
                while read_observation(stream):
                    pass
        except FileNotFoundError:
            pass
        except (End, OSError):
            if status not in ("cancelled", "timeout", "interrupted"):
                status = "invalid_evidence"
        interrupt_observations(result["history"])
    result.pop("acceptedStatus", None)
    return dict(result,status=accepted or status)
