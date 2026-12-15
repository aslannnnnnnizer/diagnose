import re
from graphlib import TopologicalSorter
from jsonschema import Draft202012Validator
from .settings import ROOT, read

validator = Draft202012Validator(read(ROOT/"diagnosis/schemas/report.json"))


def observation(event, snapshot, history):
    """Accept only explicitly displayable, snapshot-bound observations."""
    entry = {k:event[k] for k in ("tool","callId","kind","step")}
    entry["check"] = event["args"]
    result = event.get("observation")
    if not result or event.get("error"):
        skill = entry["tool"] == "skill" and not event.get("error")
        result = {"status":"loaded" if skill else "unavailable",
                  "reason":"技能已加载" if skill else "工具失败或未提供可展示观测"}
    elif result.get("snapshot") != snapshot:
        result = {"status":"unavailable","reason":"快照不一致或缺少来源"}
    elif result.get("status") != "ok":
        result = {"status":"missing","reason":str(result.get("reason") or "未记录")}
    elif entry["kind"] == "execution":
        key = result.get("id")
        if not (isinstance(key,str) and re.fullmatch("[A-Za-z0-9_.-]{1,128}",key)
                and isinstance(result.get("locator"),str) and result["locator"].strip()
                and result.get("value") not in (None,"",[],{})
                and all(isinstance(result.get(k),bool) for k in ("redacted","truncated"))):
            result = {"status":"unavailable","reason":"证据缺少编号、观测、定位或展示标记"}
        elif any(h["result"].get("id")==key for h in history):
            raise ValueError("duplicate evidence")
    else:
        result.pop("id",None)
    return dict(entry,result=result)


def validate(report, history, snapshot):
    if not validator.is_valid(report):
        raise ValueError("schema")
    refs = {h["result"]["id"] for h in history if h["kind"]=="execution"
            and h["result"].get("status")=="ok" and h["result"].get("snapshot")==snapshot
            and h["result"].get("id")}
    nodes = {f["id"]:f for f in report["findings"]}
    if len(nodes) != len(report["findings"]):
        raise ValueError("duplicate finding")
    if any(not set(f["evidence"]) <= refs for f in nodes.values()):
        raise ValueError("invalid reference")
    graph = {k:set() for k in nodes}
    for link in report["links"]:
        a,b = link["from"],link["to"]
        proof = set(link["evidence"])
        if a not in nodes or b not in nodes or a in graph[b]:
            raise ValueError("bad edge")
        if not proof <= refs or any(not proof.intersection(nodes[k]["evidence"]) for k in (a,b)):
            raise ValueError("unsupported link")
        graph[b].add(a)
    TopologicalSorter(graph).prepare()
    for root in report["roots"]:
        if root not in nodes or graph[root] or nodes[root]["impact"]!="supported":
            raise ValueError("unsupported root")
    if not report["roots"] and not report["gaps"]:
        raise ValueError("missing gap")
    return "submitted" if report["roots"] else "insufficient"
