import json
import sqlite3
import threading
import time
import sys
from pathlib import Path
from uuid import uuid4
from copy import deepcopy
from http.server import ThreadingHTTPServer
import pytest
from fastapi.testclient import TestClient
from backend import worker as worker_module
from backend.app import create
from backend.settings import ROOT, ModelUnavailable, Settings, connection_revision
from backend.worker import run,process_lines,End
from backend.storage import Store,parse
from backend.report import accept,validate,observation
from backend.verdict import presentation
from examples import model as model_fixture, prepare as demo_prepare
from examples.model import start


@pytest.fixture(scope="module")
def model():
    server = start()
    server.record = []
    yield server
    server.shutdown()
    server.server_close()


def case(i):
    return dict(id=str(i),query="调高屏幕亮度",verdict="音量增加",dm_log_path=f"synthetic/{i}")


def investigate(base, model, i, *, level="basic", steps=10, **overrides):
    cfg = Settings()
    if model:
        cfg.cfg["provider"]["baseURL"]=f"http://127.0.0.1:{model.server_port}/v1"
    cfg.cfg.update(overrides)
    cfg.levels[level].update(steps=steps,seconds=45)
    return run(cfg,base/uuid4().hex,case(i),level,lambda:None,lambda r:None)


@pytest.fixture(scope="module")
def chain(tmp_path_factory,model):
    return investigate(tmp_path_factory.mktemp("chain"),model,1)


def test_native_session_and_tools(chain,model):
    assert chain["status"]=="submitted"
    assert chain["report"]["roots"]==["intent"]
    assert len(chain["report"]["links"])==2
    assert chain["history"][0]["result"]["status"]=="loaded"
    assert [e["step"] for e in chain["history"]]==[1,2,2,2,3,4]
    assert "问题样本归因调查员" in str(model.record[0])
    assert "device-check" in str(model.record[0])
    assert all("kb__" not in str(r["tools"]) for r in model.record[:5])
    assert chain["report"]["version"] == 4
    assert {c["findingId"]: c["name"] for c in chain["report"]["findingCategories"]} == {
        "intent": "分发错误", "service": "分发错误", "action": "执行错误",
    }
    executions = {h["callId"] for h in chain["history"] if h["kind"] == "execution" and h["check"].get("question")}
    assert len(executions) == 4 and executions <= {cid for j in chain["judgments"] for cid in j["callIds"]}
    wire_tools = {t["function"]["name"]: t["function"] for t in model.record[0]["tools"]}
    assert "declare_investigation" not in wire_tools
    assert "declare_investigation" not in {t["function"]["name"] for t in model.record[1]["tools"]}
    declaration = next(t["function"] for req in model.record for t in req["tools"] if t["function"]["name"] == "declare_investigation")
    assert declaration["strict"] is True
    assert declaration["parameters"]["required"] == ["assessments"]
    assert declaration["parameters"]["properties"]["assessments"]["items"]["required"] == ["callIds", "text"]
    assert "record_judgment" not in wire_tools
    assert wire_tools["mcp__trace__read"]["strict"] is not True
    assert set(wire_tools["mcp__trace__read"]["parameters"]["properties"]) == {"target", "question", "if_yes", "if_no"}
    assert chain["history"][3]["result"]["status"]=="loaded"


@pytest.mark.parametrize("defect",["unknown","snapshot","history","cycle","root","impact","edge","missing"])
def test_reject_unsupported(chain,defect):
    r = deepcopy(chain)
    p=r["report"]
    p.pop("categoryCatalogVersion", None)
    for category in p.get("findingCategories", []):
        category.pop("name", None)
    if defect=="unknown":
        p["findings"][0]["evidence"]=["fake"]
    if defect=="snapshot":
        r["history"][1]["result"]["snapshot"]="other"
    if defect=="history":
        r["history"][1]["kind"]="history"
    if defect=="cycle":
        p["links"].append(dict(p["links"][0],**{"from":"action","to":"service"}))
    if defect=="root":
        p["roots"]=["service"]
    if defect=="impact":
        p["findings"][-1]["impact"]="uncertain"
    if defect=="edge":
        p["links"][0]["evidence"]=p["findings"][0]["evidence"]
    if defect=="missing":
        p["roots"]=[]
    with pytest.raises(ValueError):
        validate(p,r["history"],r["snapshot"])


def test_observation_boundaries(chain):
    h=chain["history"][1]
    event=dict(h,observation=h["result"],args={})
    assert observation(event,"wrong",[])["result"]["status"]=="unavailable"
    with pytest.raises(ValueError):
        observation(event,chain["snapshot"],[h])


def test_independent_conflict_neutral(tmp_path,model,chain):
    independent=investigate(tmp_path,model,4)["report"]
    assert len(independent["findings"])==2 and not independent["links"]
    assert independent["roots"]==["action"]
    conflict=investigate(tmp_path,model,5)
    assert conflict["status"]=="insufficient" and "冲突" in conflict["report"]["gaps"][0]
    neutral=investigate(tmp_path,model,6)
    assert neutral["report"]["roots"]==chain["report"]["roots"]


@pytest.mark.parametrize("phase",["compaction/prune","compaction/summary"])
def test_pressure(tmp_path,model,phase):
    extra = dict(compaction={"auto":True},pruner={"enabled":True}) if phase.endswith("prune") else dict(
        compaction={"auto":True,"retainTokens":0},pruner={"enabled":False})
    result=investigate(tmp_path,model,7,**extra)
    assert result["status"]=="submitted"
    assert phase in [e["phase"] for e in result["events"]]
    proof=result["history"][1]["result"]
    assert len(proof["value"]["padding"])==270000 and not proof["truncated"]
    assert proof["id"] in result["report"]["findings"][0]["evidence"]
    if phase == "compaction/prune":
        cut = next(event for event in result["events"] if event["phase"]=="context_pruned"
                   and event["callId"]==result["history"][1]["callId"])
        assert cut["seq"] > 0 and cut["time"] > 0 and cut["step"] >= result["history"][1]["step"]
    sessions = (tmp_path/result["run"]/"sessions").resolve()
    if sys.platform == "win32":
        sessions = Path("\\\\?\\"+str(sessions))
    assert list(sessions.rglob("session.v4.jsonl*"))


def test_limits_and_model_error(tmp_path,model):
    r=investigate(tmp_path,model,1,steps=2)
    assert r["status"]=="budget" and r["turns"]==2 and r["history"]
    assert investigate(tmp_path,None,1)["status"]=="model_error"
    with pytest.raises(End,match="timeout"):
        process_lines([sys.executable,"-c","import time; time.sleep(10)"],{},tmp_path,
                      Settings().env,time.monotonic()+.2,lambda:None,lambda _:None)


@pytest.mark.parametrize("stop_reason", ["cancelled", "timeout"])
def test_stop_replays_journal_without_stdout_notifications(tmp_path, monkeypatch, stop_reason):
    snapshot = "stop-test"
    first = dict(phase="started", tool="trace", callId="first", kind="execution",
                 step=1, args={"target": "action"}, intent="确认实际下发的指令")
    returned = dict(first, phase="finished", observation=dict(
        status="ok", id="E1", snapshot=snapshot, locator="$.action", value={"called": "volume"},
        redacted=False, truncated=False,
    ))
    unfinished = dict(first, callId="second", intent="区分路由和工具映射")

    def stop_during_execution(cmd, body, work, env, deadline, cancelled, handler):
        if cmd[1] == ROOT/"backend/prepare.py":
            handler(json.dumps({"snapshot": snapshot}).encode())
            return 0
        journal = work/"observations.jsonl"
        with journal.open("wb") as stream:
            for event in (first, returned, unfinished):
                stream.write(json.dumps(event).encode()+b"\n")
            stream.write(b'{"phase":')
        raise End(stop_reason)

    monkeypatch.setattr(worker_module, "process_lines", stop_during_execution)
    result = investigate(tmp_path, None, 1)
    assert result["status"] == stop_reason
    completed, interrupted = result["history"]
    assert completed["callId"] == "first" and completed["result"]["id"] == "E1"
    assert interrupted["callId"] == "second" and interrupted["intent"] == unfinished["intent"]
    assert interrupted["result"] == {"status": "interrupted", "reason": "调查已中断，未取得工具结果"}


def test_batch_persistence(tmp_path):
    headers={"X-Diagnose":"1"}
    samples=(ROOT/"examples/samples.jsonl").read_bytes()
    raw=samples+b'\n'+json.dumps(case(999)).encode()+b'\n{bad}'
    with TestClient(create(tmp_path)) as client:
        assert client.post("/api/batches",content=raw).status_code==403
        assert client.post("/api/batches",headers=headers,content=b"\xff").status_code==422
        bid=client.post("/api/batches?level=deep",headers=headers,content=raw).json()["id"]
        path="/api/batches/"+bid
        for _ in range(240):
            b=client.get(path).json()
            if b["done"]==5:
                break
            time.sleep(.25)
        results=[x["result"] for x in b["items"]]
        assert [r["status"] for r in results]==["submitted","submitted","insufficient","prepare_error","invalid_row"]
        assert b["preparation"]==2 and b["failed"]==2
        assert results[0]["report"]["roots"]==["intent"] and results[1]["report"]["roots"]==["action"]
        assert [r["verdictView"]["kind"] for r in results[:3]]==["decision","scores","checks"]
        assert not results[2]["report"]["roots"] and results[2]["report"]["gaps"]
        assert len({r["session"] for r in results[:3]})==3
        for r in results[:3]:
            assert all(e["result"]["snapshot"]==r["snapshot"] for e in r["history"] if e["result"].get("id"))
        assert "dm_log_path" not in client.get(path+"/export").text
        assert len(client.get(path+"/export").text.splitlines())==5
        retry=client.post(path+"/retry",headers=headers).json()
        assert retry["items"][0]["result"]==results[0] and retry["done"]==4
    with TestClient(create(tmp_path)) as client:
        assert client.get(path).json()["items"][0]["result"]==results[0]
        assert client.get("/api/batches").json()[0]["id"]==bid


def test_recovery_stop_retry(tmp_path):
    store=Store(tmp_path)
    bid=store.create("test","file","basic",parse((ROOT/"examples/samples.jsonl").read_bytes()))
    job = store.claim()
    store.save(job, {"status": "running", "history": [
        {"callId": "started", "intent": "核对实际指令", "result": {"status": "running"}},
    ]})
    store=Store(tmp_path)
    recovered = store.batches(bid)["items"][0]["result"]
    assert recovered["status"] == "interrupted"
    assert recovered["history"][0]["intent"] == "核对实际指令"
    assert recovered["history"][0]["result"]["status"] == "interrupted"
    assert store.claim()["line"]==2
    store.change(bid,"stop")
    assert store.stopped(bid) and store.claim() is None
    assert store.batches(bid)["items"][2]["result"]["status"]=="cancelled"
    with pytest.raises(ValueError):
        store.change(bid,"retry")
    store=Store(tmp_path)
    store.change(bid,"retry")
    assert store.claim()["line"]==1


def test_active_stop(tmp_path):
    with TestClient(create(tmp_path)) as client:
        headers={"X-Diagnose":"1"}
        bid=client.post("/api/batches",headers=headers,content=(ROOT/"examples/samples.jsonl").read_bytes()).json()["id"]
        path="/api/batches/"+bid
        for _ in range(100):
            if client.get(path).json()["items"][0]["running"]:
                break
            time.sleep(.05)
        else:
            pytest.fail("no claim")
        assert client.post(path+"/stop",headers=headers).status_code==200
        for _ in range(100):
            b=client.get(path).json()
            if b["done"]==3:
                break
            time.sleep(.1)
        assert {item["result"]["status"] for item in b["items"]}=={"cancelled"}


def test_inventory():
    inventory=(ROOT/"docs/inventory.md").read_text("utf8")
    rows=[r.split(" | ") for r in inventory.splitlines() if r.startswith("| ")][1:]
    assert len(rows)==476
    inputs=json.loads((ROOT/"build/sources.json").read_text("utf8"))
    assert any("/agent-loop/" in x for x in inputs)
    assert any("/bundle/headless/" in x for x in inputs)
    for _,path,decision,*_ in rows:
        if decision in ("隔离","删除"):
            assert not any(x.startswith("dsh/"+path+"/") for x in inputs)
        if decision=="隔离":
            assert (ROOT/"dsh"/path/"src").is_dir()
    for x in ("tool-ask-user","plan-mode","tool-todo","sdk-minimal","tool-bash","tool-pwsh","tool-subagent","tool-write","otel","web-search"):
        assert not any("/"+x+"/" in f for f in inputs)

def test_external_config(tmp_path,model,monkeypatch):
    cfg=json.loads((ROOT/"examples/demo.json").read_text("utf8"))
    cfg["provider"]["baseURL"]=f"http://127.0.0.1:{model.server_port}/v1"
    cfg["preparation"]=str(ROOT/"examples/prepare.py")
    cfg["categoryCatalog"]=str(ROOT/"examples/categories.json")
    cfg["servers"][0]["args"]=[str(ROOT/"examples/mcp.py")]
    cfg["skills"]=[str(ROOT/"examples/skills")]
    cfg["viewer"]="https://viewer.invalid/embed"
    (tmp_path/"business.md").write_text("INTERNAL_TEST_ONLY",encoding="utf8")
    cfg["prompts"]=["business.md"]
    file=tmp_path/"config.json"
    file.write_text(json.dumps(cfg),encoding="utf8")
    monkeypatch.setenv("EXAMPLE_KEY","test-only")
    settings=Settings(file)
    assert not settings.demo and settings.viewer==cfg["viewer"]
    result=run(settings,tmp_path/"internal",case(2),"basic",lambda:None,lambda r:None)
    assert result["status"]=="submitted"
    assert "INTERNAL_TEST_ONLY" in str(model.record[-1])
    assert "test-only" not in (tmp_path/"internal/run.json").read_text("utf8")


def test_report_correction_and_budget(tmp_path, model, monkeypatch):
    original = model_fixture.decide

    def reject_first(payload):
        result = original(payload)
        if isinstance(result, list) and any(tool == "submit_report" for tool, _ in result):
            if not any("unknown-proof" in str(message.get("content")) for message in payload["messages"] if message["role"]=="tool"):
                report = next(args["report"] for name, args in result if name == "submit_report")
                report["findings"][0]["evidence"] = ["unknown-proof"]
        return result

    monkeypatch.setattr(model_fixture, "decide", reject_first)
    repaired = investigate(tmp_path, model, 1)
    assert repaired["status"]=="submitted" and len(repaired["corrections"])==1
    assert "unknown-proof" in repaired["corrections"][0] and repaired["judgments"]
    assessed = [cid for judgment in repaired["judgments"] for cid in judgment["callIds"]]
    assert len(assessed) == len(set(assessed))
    assert len(repaired["history"])==6
    exhausted = investigate(tmp_path, model, 1, steps=5)
    assert exhausted["status"]=="budget" and exhausted["corrections"] and exhausted["judgments"] and exhausted["history"]
    assert "report" not in exhausted

    def text_only(payload):
        result = original(payload)
        if isinstance(result, list) and any(tool == "submit_report" for tool, _ in result):
            return "这是我的最终报告"
        return result

    monkeypatch.setattr(model_fixture, "decide", text_only)
    unsubmitted = investigate(tmp_path, model, 1)
    assert unsubmitted["status"]=="invalid_report" and unsubmitted["history"] and unsubmitted["corrections"]


def test_report_feedback_preserves_uncertain_findings(tmp_path, model, monkeypatch):
    original = model_fixture.decide
    rejected = None

    def decide(payload):
        nonlocal rejected
        actions = original(payload)
        if not isinstance(actions, list) or not any(name == "submit_report" for name, _ in actions):
            return actions
        report = next(args["report"] for name, args in actions if name == "submit_report")
        if rejected is None:
            for finding in report["findings"]:
                finding["impact"] = "uncertain"
            edge = report["links"][0]
            edge["evidence"] = next(f["evidence"] for f in report["findings"] if f["id"] == edge["from"])
            rejected = deepcopy(report)
        else:
            feedback = "\n".join(str(message["content"]) for message in payload["messages"] if message["role"] == "tool")
            assert "links[0]" in feedback and "缺少发现 action 一端的证据" in feedback
            assert "impact=uncertain" in feedback and "roots=[]" in feedback and "insufficient" in feedback
            report.update(deepcopy(rejected))
            report["links"] = report["links"][1:]
            report["roots"] = []
            report["gaps"] = ["现有执行观测无法确认这些偏差对问题的影响"]
        return actions

    monkeypatch.setattr(model_fixture, "decide", decide)
    result = investigate(tmp_path, model, 1)
    assert result["status"] == "insufficient" and len(result["corrections"]) == 1
    assert result["report"]["findings"] == rejected["findings"]
    assert result["report"]["links"] == rejected["links"][1:]
    assert result["report"]["roots"] == [] and result["report"]["gaps"]

    malformed = deepcopy(rejected)
    malformed.pop("gaps")
    malformed["summary"] = ""
    with pytest.raises(ValueError) as error:
        validate(malformed, result["history"], result["snapshot"])
    assert "summary" in str(error.value) and "gaps" in str(error.value)


def test_dynamic_declarations_and_failed_check(tmp_path, model, monkeypatch):
    step = 0

    def decide(payload):
        nonlocal step
        step += 1
        messages = payload["messages"]
        visible = {t["function"]["name"] for t in payload["tools"]}
        if step == 1:
            assert "declare_investigation" not in visible
            return [("skill", {"name": "device-check"}),
                    ("mcp__trace__read", {"target": "action", "question": "哪项指令实际下发？"})]
        if step == 2:
            assert "declare_investigation" in visible
            return [("mcp__trace__read", {"target": "service", "question": "哪个服务发出指令？"}),
                    ("mcp__trace__read", {"target": "note", "question": "有无伴随告警？"})]
        if step == 3:
            assert "declare_investigation" in visible
            text = next(m["content"] for m in messages if m["role"] == "tool" and "$.device.action" in str(m["content"]))
            if isinstance(text, list):
                text = "\n".join(item.get("text", "") for item in text)
            observation = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
            short_id = text.split("DIAGNOSE_CHECK_ID=")[-1].split()[0]
            assert short_id == "C02"
            declaration = {"assessments": json.dumps([
                {"callIds": ["1"], "evidenceIds": [observation["id"], "unknown-proof"], "text": "实际指令存在偏差"},
                {"callIds": ["C01"], "text": "单独复核技能"},
                {"callIds": None, "text": "无效条目"},
                {"callIds": ["C02"], "text": "重新描述旧判断"},
                {"callIds": ["C02", "C03"], "text": "结合服务与实际指令定位偏差"},
                {"callIds": ["C04"], "text": "调用失败，无法核实伴随告警"},
                {"callIds": ["C04"], "text": "改写同一判断"},
            ])}
            return [("declare_investigation", declaration)]
        if step == 4:
            assert "declare_investigation" not in visible
            return [("mcp__trace__read", {"target": "intent", "question": "核实意图是否正确"})]
        if step == 5:
            assert "declare_investigation" in visible
            return [("declare_investigation", {"assessments": [{"callIds": ["C05"], "text": "意图选择正确"}]})]
        assert "declare_investigation" not in visible
        return model_fixture.choose_actions(payload)

    monkeypatch.setattr(model_fixture, "decide", decide)
    result = investigate(tmp_path, model, 8, steps=6)
    assert result["status"] == "submitted" and result["turns"] == 6
    failed = next(h for h in result["history"] if h["result"]["status"] == "error")
    assert failed["check"]["question"] and "id" not in failed["result"]
    assert any(failed["callId"] in note["callIds"] and "无法" in note["text"] for note in result["judgments"])
    action = next(h for h in result["history"] if h["check"].get("target") == "action")
    assert any(j["callIds"] == [action["callId"]] and j["evidenceIds"] == [action["result"]["id"]] for j in result["judgments"])
    assert len(result["judgments"]) == 4
    assert any(action["callId"] in j["callIds"] and len(j["callIds"]) == 2 for j in result["judgments"])
    assert all(result["history"][0]["callId"] not in j["callIds"] for j in result["judgments"])
    assert any('unknown-proof' in notice["message"] and 'C02' in notice["message"] for notice in result["investigationNotices"])
    assert any('尚待判断的新检查' in notice["message"] for notice in result["investigationNotices"])
    assert result["report"]["roots"] == ["action"]


def test_unresolved_assessment_does_not_block_report(tmp_path, model, monkeypatch):
    original = model_fixture.decide
    injected = False

    def decide(payload):
        nonlocal injected
        actions = original(payload)
        if not injected and isinstance(actions, list) and any(tool == "submit_report" for tool, _ in actions):
            injected = True
            return [("declare_investigation", {"assessments": [{"callIds": ["99"], "text": "无有效引用"}]}), actions[-1]]
        return [action for action in actions if action[0] != "declare_investigation"] if isinstance(actions, list) else actions

    monkeypatch.setattr(model_fixture, "decide", decide)
    result = investigate(tmp_path, model, 2)
    assert result["status"] == "submitted"
    assert not result.get("judgments")
    assert not any(n["blocked"] for n in result["investigationNotices"])
    assert any("99" in n["message"] and "待判断检查编号" in n["message"] for n in result["investigationNotices"])


@pytest.mark.parametrize("mode", ["enforce", "observe"])
def test_question_gate_per_call(tmp_path, model, monkeypatch, mode):
    original = model_fixture.decide
    injected = False

    def decide(payload):
        nonlocal injected
        actions = original(payload)
        if not isinstance(actions, list):
            return actions
        checks = [args for tool, args in actions if tool == "mcp__trace__read"]
        if not injected and len(checks) == 2:
            injected = True
            next(args for args in checks if args["target"] == "note").pop("question")
        return actions

    monkeypatch.setattr(model_fixture, "decide", decide)
    result = investigate(tmp_path, model, 2, investigationDeclarations=mode)
    assert result["status"] == "submitted"
    checks = [h for h in result["history"] if h["tool"] == "mcp__trace__read"]
    blocked = [h for h in checks if h["result"]["status"] == "not_executed"]
    assert len(blocked) == (1 if mode == "enforce" else 0)
    if mode == "observe":
        assert any(h["check"].get("target") == "note" and h["result"].get("id") for h in checks)
    assert all("id" not in h["result"] for h in blocked)
    assert len([h for h in checks if h["check"]["target"] == "action" and h["result"].get("id")]) == 1
    assert all(h["callId"] not in j["callIds"] for h in blocked for j in result["judgments"])
    assert result["investigationNotices"]
    assert any("question" in n["message"] and n["blocked"] == (mode == "enforce") for n in result["investigationNotices"])


def test_report_waits_for_other_calls_in_batch(tmp_path, model, monkeypatch):
    original = model_fixture.decide
    mixed = False

    def decide(payload):
        nonlocal mixed
        actions = original(payload)
        if not mixed and isinstance(actions, list) and any(tool == "submit_report" for tool, _ in actions):
            mixed = True
            extra = ("mcp__trace__read", {"target": "note", "question": "复核有无伴随告警？"})
            targets = [actions[-1], extra]
            return [("declare_investigation", model_fixture.declare(payload["messages"])), *targets]
        return actions

    monkeypatch.setattr(model_fixture, "decide", decide)
    result = investigate(tmp_path, model, 2)
    assert result["status"] == "submitted"
    assert any(n["blocked"] and "先处理其他调用" in n["message"] for n in result["investigationNotices"])
    extra = result["history"][-1]
    assert extra["check"]["target"] == "note" and extra["result"]["id"]
    assert any(extra["callId"] in note["callIds"] for note in result["judgments"])


def test_strict_schema_preferred_in_both_modes(tmp_path, model):
    settings = Settings()
    provider = deepcopy(settings.cfg["provider"])
    provider.update(baseURL=f"http://127.0.0.1:{model.server_port}/v1", compat={"supportsStrictMode": False})
    for mode in ("enforce", "observe"):
        result = investigate(tmp_path, model, 2, provider=provider, investigationDeclarations=mode)
        assert result["status"] == "submitted" and result["judgments"]
        declaration = next(t["function"] for t in model.record[-1]["tools"] if t["function"]["name"] == "declare_investigation")
        assert declaration.get("strict") is not True
    allowed = investigate(tmp_path, model, 2, provider=provider, investigationDeclarations="off")
    assert allowed["status"] == "submitted"
    assert "declare_investigation" not in {t["function"]["name"] for t in model.record[-1]["tools"]}
    assert not allowed.get("judgments")


def test_report_with_two_roots_and_legacy_v2(chain):
    report = deepcopy(chain["report"])
    report.pop("categoryCatalogVersion")
    report.update(links=[], roots=["intent", "action"])
    for item in report["findingCategories"]:
        item.pop("name")
    status, accepted = accept(report, chain["history"], chain["snapshot"], Settings().category_catalog())
    assert status == "submitted" and accepted["roots"] == ["intent", "action"]
    v2 = dict(report, version=2, rootCategories=[
        dict(rootId="intent", categoryId="routing"), dict(rootId="action", categoryId="execution"),
    ])
    v2.pop("findingCategories")
    assert validate(v2, chain["history"], chain["snapshot"]) == "submitted"


def test_batch_connections_and_catalog_pinning(tmp_path, model, monkeypatch):
    settings = Settings()
    cfg = deepcopy(settings.cfg)
    provider = cfg.pop("provider")
    cfg.pop("model")
    cfg.update(providers={}, preparation=str(ROOT/"examples/prepare.py"), skills=[str(ROOT/"examples/skills")])
    cfg["servers"][0]["args"] = [str(ROOT/"examples/mcp.py")]
    cfg["defaultModel"] = {"provider":"first", "model":"first-model"}
    for name, extra in (("first", {"enable_thinking":False}), ("second", {"extra_body":{"enable_thinking":False}})):
        cfg["providers"][name] = dict(provider, baseURL=f"http://127.0.0.1:{model.server_port}/v1",
                                      models=[dict(provider["models"][0],id=f"{name}-model")], requestBodyExtras=extra)
    monkeypatch.setenv("EXAMPLE_KEY", "synthetic-secret")
    config = tmp_path/"config.json"
    config.write_text(json.dumps(cfg), encoding="utf8")
    catalog = tmp_path/"categories.json"
    catalog.write_text((ROOT/"examples/categories.json").read_text("utf8"), encoding="utf8")
    app = create(tmp_path/"data", config)
    headers = {"X-Diagnose":"1"}
    original = model_fixture.decide
    allow_submit = False

    def controlled_submit(payload):
        result = original(payload)
        if not allow_submit and isinstance(result, list) and any(tool == "submit_report" for tool, _ in result):
            return "模拟未提交"
        return result

    def completed(client, path):
        for _ in range(300):
            batch = client.get(path).json()
            if batch["done"]==batch["total"]:
                return batch
            time.sleep(.1)
        pytest.fail("batch did not finish")

    monkeypatch.setattr(model_fixture, "decide", controlled_submit)
    with TestClient(app) as client:
        info = client.get("/api/config")
        assert [p["id"] for p in info.json()["providers"]]==["first","second"]
        assert "synthetic-secret" not in info.text and "baseURL" not in info.text
        payload = json.dumps(case(1)).encode()
        assert client.post("/api/batches?provider=second&model=first-model", headers=headers, content=payload).status_code==422
        bid = client.post("/api/batches?provider=second&model=second-model", headers=headers, content=payload).json()["id"]
        path = "/api/batches/" + bid
        assert completed(client,path)["items"][0]["result"]["status"]=="invalid_report"
        first_revision = settings.category_catalog()["version"]
        changed = json.loads(catalog.read_text("utf8"))
        changed["categories"][0]["name"] = "更新后的分发类别"
        catalog.write_text(json.dumps(changed), encoding="utf8")
        allow_submit = True
        client.post(path+"/retry", headers=headers).raise_for_status()
        b = completed(client,path)
        assert (b["provider"], b["model"])==("second","second-model")
        report = b["items"][0]["result"]["report"]
        assert report["categoryCatalogVersion"] == first_revision
        assert next(c["name"] for c in report["findingCategories"] if c["findingId"] == "intent") == "分发错误"
        rows = client.get(path+"/export").text
        assert json.loads(rows)["model"]=="second-model"
        assert "synthetic-secret" not in rows and "baseURL" not in rows
        bid = client.post("/api/batches", headers=headers, content=payload).json()["id"]
        b = completed(client,"/api/batches/"+bid)
        assert next(c["name"] for c in b["items"][0]["result"]["report"]["findingCategories"]
                    if c["findingId"] == "intent") == "更新后的分发类别"
    assert any(record.get("extra_body")=={"enable_thinking":False} for record in model.record if record["model"]=="second-model")
    assert any(record.get("enable_thinking") is False for record in model.record if record["model"]=="first-model")


def test_builtin_responses_connection_roundtrips_native_tools(tmp_path, monkeypatch):
    class ResponsesHandler(model_fixture.Handler):
        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.server.record.append((self.path, request))
            messages = []
            for item in request["input"]:
                if item.get("type") == "function_call_output":
                    messages.append(dict(role="tool", content=item["output"]))
                elif "role" in item:
                    messages.append(dict(role=item["role"], content=item["content"]))
            if request.get("instructions"):
                messages.insert(0, dict(role="system", content=request["instructions"]))
            actions = model_fixture.decide(dict(messages=messages, tools=[dict(function=tool) for tool in request["tools"]]))
            assert isinstance(actions, list)
            rid = "resp_"+uuid4().hex
            items = [dict(type="function_call",id="fc_"+uuid4().hex,call_id="call_"+uuid4().hex,
                          name=name,arguments=json.dumps(args,ensure_ascii=False),status="completed")
                     for name,args in actions]
            events = [dict(type="response.created",response=dict(id=rid))]
            for index, item in enumerate(items):
                events += [dict(type="response.output_item.added",output_index=index,item=dict(item,arguments="")),
                           dict(type="response.output_item.done",output_index=index,item=item)]
            events.append(dict(type="response.completed",response=dict(id=rid,status="completed",output=items,
                usage=dict(input_tokens=320,output_tokens=80,total_tokens=400))))
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for event in events:
                self.wfile.write((f"event: {event['type']}\ndata: "+json.dumps(event)+"\n\n").encode())

    server = ThreadingHTTPServer(("127.0.0.1",0), ResponsesHandler)
    server.record = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        result = investigate(tmp_path, None, 1,
            providers={"openai":dict(apiKeyEnv="KEY", baseURL=f"http://127.0.0.1:{server.server_port}/v1",
                                     compat={"supportsStrictMode": True},
                                     models=[dict(id="gpt-4.1", contextWindow=64000)])},
            defaultModel=dict(provider="openai",model="gpt-4.1"))
        assert result["status"]=="submitted" and result["report"]["roots"]==["intent"]
        assert all(path=="/v1/responses" for path,_ in server.record)
        assert not any(t["name"] == "declare_investigation" for t in server.record[0][1]["tools"])
        assert next(t for _, req in server.record for t in req["tools"] if t["name"] == "declare_investigation")["strict"] is True
        assert any(item.get("type")=="function_call_output" for _, req in server.record for item in req["input"])
    finally:
        server.shutdown()
        server.server_close()


def test_legacy_database_migrates_without_inventing_historical_model(tmp_path):
    with sqlite3.connect(tmp_path/"diagnose.sqlite") as db:
        db.executescript("""
            CREATE TABLE batches (id TEXT PRIMARY KEY,name TEXT,file TEXT,level TEXT,time TEXT,stopped INTEGER DEFAULT 0);
            CREATE TABLE samples (batch TEXT,line INTEGER,raw TEXT,state TEXT,result TEXT,PRIMARY KEY(batch,line));
            INSERT INTO batches(id,name,file,level,time) VALUES('old','old','old.jsonl','basic','then');
        """)
        db.execute("INSERT INTO samples VALUES(?,?,?,?,?)", ("old", 1, json.dumps(case(1)), "submitted", '{"report":{"version":1}}'))
        db.execute("INSERT INTO samples VALUES(?,?,?,?,?)", ("old", 2, json.dumps(case(2)), "interrupted", None))
    store = Store(tmp_path)
    assert "provider" not in store.batches("old")
    assert store.batches("old")["items"][0]["result"]["report"] == {"version":1}
    with TestClient(create(tmp_path)) as client:
        path = "/api/batches/old"
        client.post(path + "/retry", headers={"X-Diagnose": "1"}).raise_for_status()
        for _ in range(300):
            batch = client.get(path).json()
            if batch["done"] == 2:
                break
            time.sleep(.1)
        assert batch["model"] == "demo"
        old, retried = map(json.loads, client.get(path + "/export").text.splitlines())
        assert old["result"]["report"] == {"version": 1}
        assert "model" not in old and "provider" not in old
        assert retried["result"]["status"] == "submitted"
        assert retried["model"] == retried["result"]["model"] == "demo"
        assert retried["provider"] == retried["result"]["provider"] == "internal"


def test_demo_port_changes_and_external_connection_pinning(tmp_path, monkeypatch):
    settings = Settings()
    profile = settings.cfg["provider"]
    profile["baseURL"] = "http://127.0.0.1:51001/v1"
    pinned = settings.plan()
    legacy = dict(pinned, revision=connection_revision(profile, "demo"))
    profile["baseURL"] = "http://127.0.0.1:51002/v1"
    assert settings.plan() == pinned
    for selection in (pinned, legacy):
        assert settings.connection(selection)[0]["baseURL"] == profile["baseURL"]
    profile["requestBodyExtras"] = {"enable_thinking": False}
    with pytest.raises(ModelUnavailable):
        settings.connection(pinned)

    config = tmp_path / "external.json"
    settings.cfg.pop("categoryCatalog")
    config.write_text(json.dumps(settings.cfg), encoding="utf8")
    monkeypatch.setenv("EXAMPLE_KEY", "synthetic")
    external = Settings(config)
    pinned = external.plan()
    external.cfg["provider"]["baseURL"] = "http://127.0.0.1:51003/v1"
    with pytest.raises(ModelUnavailable):
        external.connection(pinned)


def test_presentation_matches_content_and_keeps_original():
    samples = [json.loads(line) for line in (ROOT/"examples/samples.jsonl").read_text("utf8").splitlines()]
    assert [presentation(demo_prepare.present_verdict(row))["kind"] for row in samples]==["decision","scores","checks"]
    raw = '[标签/子类] 人工说明\n第二条（置信度 4）'
    sample = dict(case(1), verdict=raw)
    assert demo_prepare.present_verdict(sample) is None
    assert json.loads(parse(json.dumps(sample).encode())[0][1])["verdict"]==raw
    assert presentation({"kind":"scores","items":[{"label":"x","score":5,"maxScore":4}]}) is None


def test_category_unknown_and_skill_boundary(tmp_path, model, monkeypatch, chain):
    report = deepcopy(chain["report"])
    report.pop("categoryCatalogVersion")
    for item in report["findingCategories"]:
        item.pop("name")
    root = next(item for item in report["findingCategories"] if item["findingId"] == "intent")
    root["categoryId"] = None
    with pytest.raises(ValueError, match="类别待确认"):
        accept(report,chain["history"],chain["snapshot"],Settings().category_catalog())
    root["reason"] = "缺少可区分依据"
    assert accept(report,chain["history"],chain["snapshot"],Settings().category_catalog())[0]=="submitted"
    original = model_fixture.decide

    def invalid_path(payload):
        result = original(payload)
        if isinstance(result,list):
            result = [(tool, dict(args,path="../execution.md") if tool=="read_skill_resource" else args) for tool,args in result]
        return result

    monkeypatch.setattr(model_fixture,"decide",invalid_path)
    attempt = investigate(tmp_path,model,1)
    entry = next(h for h in attempt["history"] if h["tool"]=="read_skill_resource")
    assert attempt["status"]=="submitted" and entry["result"]["status"]=="error"


def test_large_batch_pagination_budget_and_streaming_export(tmp_path):
    app = create(tmp_path)
    client = TestClient(app)  # No lifespan scheduler is needed for the upload contract.
    headers = {"X-Diagnose": "1"}
    first = dict(case(1), verdict="x" * (10 * 1024 * 1024))
    rows = [first] + [case(i) for i in range(2, 502)] + [case(2)]
    raw = b"\xef\xbb\xbf" + b"\n".join(json.dumps(row, ensure_ascii=False).encode() for row in rows)
    # A late decoding failure must roll back even after valid rows were parsed.
    assert client.post("/api/batches", headers=headers, content=b'{"id":1,"query":"x","verdict":"x"}\n\xff').status_code == 422
    assert client.get("/api/batches").json() == []
    bid = client.post("/api/batches?steps=null&seconds=900", headers=headers, content=raw).json()["id"]
    path = "/api/batches/" + bid
    summary = client.get(path+"?summary=true").json()
    assert summary["total"] == 502 and "items" not in summary
    assert summary["budget"] == {"steps": None, "seconds": 900}
    page = client.get(path+"/samples?limit=30&anchor=501").json()
    assert page["total"] == 502 and page["offset"] == 480
    assert page["items"][-2]["line"] == 501 and "verdict" not in page["items"][0]
    assert client.get(path+"/samples?state=prep").json()["total"] == 1
    assert client.get(path+"/samples?query=501").json()["items"][0]["line"] == 501
    assert client.get(path+"/samples/1").json()["verdict"] == first["verdict"]
    assert len(client.get(path+"/export").text.splitlines()) == 502
    assert client.get("/api/batches?offset=0&limit=1").json()["items"][0]["id"] == bid
    stopped = client.post(path+"/stop?summary=true", headers=headers).json()
    assert stopped["done"] == 502 and "items" not in stopped
    retried = client.post(path+"/retry?summary=true", headers=headers).json()
    assert retried["done"] == 1 and retried["budget"] == summary["budget"]
    store = Store(tmp_path)
    assert json.loads(store.claim()["selection"])["budget"] == summary["budget"]


def test_configured_limits_and_custom_levels(tmp_path, monkeypatch):
    cfg = deepcopy(Settings().cfg)
    cfg.update(preparation=str(ROOT/"examples/prepare.py"), categoryCatalog=str(ROOT/"examples/categories.json"),
               maxUploadBytes=500, concurrency=64, defaultLevel="extended",
               levels={"extended":{"label":"Extended","budget":{"steps":None,"seconds":500}}})
    config = tmp_path/"config.json"
    config.write_text(json.dumps(cfg), encoding="utf8")
    monkeypatch.setenv("EXAMPLE_KEY", "synthetic")
    settings = Settings(config)
    assert settings.concurrency == 64
    assert settings.default_level == "extended" and [x["id"] for x in settings.level_choices()] == ["extended"]
    client = TestClient(create(tmp_path/"data", config))
    headers = {"X-Diagnose":"1"}
    assert client.post("/api/batches", headers=headers, content=b"x"*501).status_code == 413
    raw = json.dumps(case(1)).encode()
    assert client.post("/api/batches?level=basic",headers=headers,content=raw).status_code == 422
    bid=client.post("/api/batches?seconds=null",headers=headers,content=raw).json()["id"]
    result=client.get("/api/batches/"+bid+"?summary=true").json()
    assert result["level"] == "extended" and result["budget"] == {"steps":None,"seconds":None}
    job=Store(tmp_path/"data").claim()
    assert json.loads(job["selection"])["budget"] == result["budget"]


def test_default_full_context_and_pending_reminder(tmp_path, model):
    before = len(model.record)
    result = investigate(tmp_path, model, 7, steps=None)
    assert result["status"] == "submitted"
    assert not any(event["phase"].startswith("compaction/") or event["phase"]=="context_pruned"
                   for event in result["events"])
    proof = next(h["result"] for h in result["history"] if h["check"].get("target")=="action")
    assert len(proof["value"]["padding"]) == 270000
    requests = model.record[before:]
    assert any("z"*270000 in str(request["messages"]) for request in requests)
    assert any("待判断取证调用号" in str(request["messages"]) for request in requests)


def test_v4_without_content_caps_and_legacy_v3(chain):
    report = deepcopy(chain["report"])
    report.pop("categoryCatalogVersion")
    for category in report["findingCategories"]:
        category.pop("name")
    legacy = dict(report, version=3)
    assert validate(legacy,chain["history"],chain["snapshot"]) == "submitted"
    report["summary"] = "x" * 5000
    report["suggestions"] = [str(i) for i in range(120)]
    assert accept(report,chain["history"],chain["snapshot"],Settings().category_catalog())[0] == "submitted"
    with pytest.raises(ValueError):
        validate(dict(report, version=3),chain["history"],chain["snapshot"])
    long_item = {"label":"x"*300,"score":1,"maxScore":2,"reason":"x"*13000,"references":["x"*5000]*110}
    view = presentation({"kind":"scores","items":[long_item]*101})
    assert len(view["items"]) == 101 and view["items"][0] == long_item


def test_unbounded_declarations_cover_pending_checks(tmp_path, model, monkeypatch):
    phase = 0
    evidence = []

    def many_checks(payload):
        nonlocal phase, evidence
        phase += 1
        if phase == 1:
            return [("mcp__trace__read", {"target":"action","question":f"check {n}"}) for n in range(65)]
        text = str(payload["messages"])
        if phase == 2:
            for message in payload["messages"]:
                if message["role"] == "tool":
                    match = message["content"]
                    if isinstance(match,list):
                        match = match[0]["text"]
                    if '"locator"' in match:
                        evidence.append(json.JSONDecoder().raw_decode(match[match.index("{"):])[0]["id"])
            assert len(evidence) == 65 and "C65" in text and "待判断取证调用号" in text
            return [("declare_investigation", {"assessments":[{"callIds":["bad-ref"],"text":"bad"}]})]
        if phase == 3:
            assert "bad-ref" in text and "C01" in text and "C65" in text
            assertions = [{"callIds":[f"C{n:02}" for n in range(1,34)],"text":"x"*600}]
            assertions.extend({"callIds":[f"C{n:02}"],"text":"verified"} for n in range(34,66))
            return [("declare_investigation", {"assessments":assertions})]
        report = dict(version=4,phenomenon="x",summary="x",findings=[
            dict(id="action",label="x",expected="x",actual="y",impact="supported",evidence=evidence)],
            links=[],roots=["action"],gaps=[],suggestions=[],
            findingCategories=[dict(findingId="action",categoryId="execution")])
        return [("submit_report",{"report":report})]

    monkeypatch.setattr(model_fixture,"decide",many_checks)
    result = investigate(tmp_path,model,2)
    assert result["status"] == "submitted"
    assert len(result["judgments"]) == 33
    assert len(result["judgments"][0]["text"]) == 600
    assert len(result["judgments"][0]["callIds"]) == 33
    assert len({cid for j in result["judgments"] for cid in j["callIds"]}) == 65


def test_context_overflow_preserves_observations(tmp_path):
    class OverflowHandler(model_fixture.Handler):
        def do_POST(self):
            if len(self.server.record) < 2:
                return super().do_POST()
            self.rfile.read(int(self.headers["Content-Length"]))
            body = json.dumps({"error":{"message":"This model's maximum context length has been exceeded",
                "type":"invalid_request_error","code":"context_length_exceeded"}}).encode()
            self.send_response(400)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1",0),OverflowHandler)
    server.record = []
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        result = investigate(tmp_path,server,1)
        assert result["status"] == "context_overflow"
        assert any(h["result"].get("id") for h in result["history"])
        assert not result.get("report")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_skill_resource_paging_large_unicode_file(tmp_path, model, monkeypatch):
    skill = tmp_path/"skills"/"device-check"
    (skill/"references").mkdir(parents=True)
    (skill/"SKILL.md").write_text((ROOT/"examples/skills/device-check/SKILL.md").read_text("utf8"),encoding="utf8")
    document = "甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳" + "字"*400000
    (skill/"references/routing.md").write_text(document,encoding="utf8")
    phase = 0

    def read_pages(payload):
        nonlocal phase
        phase += 1
        if phase == 1:
            return [("skill", {"name":"device-check"})]
        args = {"skill":"device-check","path":"references/routing.md"}
        if phase == 2:
            return [("read_skill_resource",args)]
        if phase == 3:
            assert document[:8] in str(payload["messages"]) and "offset=8" in str(payload["messages"])
            return [("read_skill_resource",dict(args,offset=8))]
        assert document[8:16] in str(payload["messages"]) and "offset=16" in str(payload["messages"])
        return [("submit_report",{"report":dict(version=4,phenomenon="x",summary="x",findings=[],
            links=[],roots=[],gaps=["无执行证据"],suggestions=[],findingCategories=[])})]

    monkeypatch.setattr(model_fixture,"decide",read_pages)
    result = investigate(tmp_path,model,1,skills=[str(skill.parent)],
                         skillResources={"maxFileBytes":None,"pageChars":8})
    assert result["status"] == "insufficient"
    assert [h["result"]["status"] for h in result["history"] if h["tool"]=="read_skill_resource"] == ["loaded","loaded"]


def test_configurable_report_feedback_reaches_model(tmp_path, model, monkeypatch):
    original = model_fixture.decide
    submitted = False

    def decide(payload):
        nonlocal submitted
        actions = original(payload)
        if not isinstance(actions,list) or not any(tool=="submit_report" for tool,_ in actions):
            return actions
        if not submitted:
            submitted = True
            report = next(args["report"] for tool,args in actions if tool=="submit_report")
            report["findings"].extend(dict(id=f"bad-{i}",label="x",expected="x",actual="y",
                                          impact="uncertain",evidence=[f"invalid-proof-{i}"]) for i in range(60))
        else:
            feedback = "\n".join(str(message["content"]) for message in payload["messages"] if message["role"]=="tool")
            assert "invalid-proof-59" in feedback and len(feedback) > 2400
        return actions

    monkeypatch.setattr(model_fixture,"decide",decide)
    result = investigate(tmp_path,model,1,validationFeedback={"maxIssues":80,"maxFeedbackChars":20000})
    assert result["status"] == "submitted" and "invalid-proof-59" in result["corrections"][0]


def test_large_v4_report_crosses_old_subprocess_buffer(tmp_path, model, monkeypatch):
    original = model_fixture.decide
    # JSON ASCII encoding makes this validated result larger than the old
    # 8 MiB stdout buffer even though it is a single legitimate text field.
    long_summary = "据" * 1450000

    def decide(payload):
        actions = original(payload)
        if isinstance(actions, list):
            for tool,args in actions:
                if tool == "submit_report":
                    args["report"]["summary"] = long_summary
        return actions

    monkeypatch.setattr(model_fixture,"decide",decide)
    result = investigate(tmp_path,model,2)
    assert result["status"] == "submitted" and result["report"]["summary"] == long_summary
