import json
import time
import sys
from pathlib import Path
from uuid import uuid4
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient
from backend.app import create
from backend.settings import ROOT,Settings
from backend.worker import run,process_lines,End
from backend.storage import Store,parse
from backend.report import validate,observation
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
    assert [e["step"] for e in chain["history"]]==[1,2,2,3,4]
    assert "问题样本归因调查员" in str(model.record[0])
    assert "device-check" in str(model.record[0])
    assert all("kb__" not in str(r["tools"]) for r in model.record[:5])


@pytest.mark.parametrize("defect",["unknown","snapshot","history","cycle","root","impact","edge","missing"])
def test_reject_unsupported(chain,defect):
    r = deepcopy(chain)
    p=r["report"]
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
    extra = {} if phase.endswith("prune") else dict(compaction={"retainTokens":0},
        pruner={"thresholdChars":500000,"headChars":4096,"tailChars":1024})
    result=investigate(tmp_path,model,7,**extra)
    assert result["status"]=="submitted"
    assert phase in [e["phase"] for e in result["events"]]
    proof=result["history"][1]["result"]
    assert len(proof["value"]["padding"])==270000 and not proof["truncated"]
    assert proof["id"] in result["report"]["findings"][0]["evidence"]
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
    store.claim()
    store=Store(tmp_path)
    assert store.batches(bid)["items"][0]["result"]["status"]=="interrupted"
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
