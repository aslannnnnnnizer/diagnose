import re
from graphlib import TopologicalSorter
from jsonschema import Draft202012Validator
from .settings import ROOT, read

validators = {
    version: Draft202012Validator(read(ROOT/"diagnosis/schemas"/filename))
    for version, filename in enumerate(("report.json", "report-v2.json", "report-v3.json"), 1)
}


def observation(event, snapshot, history):
    """Accept only explicitly displayable, snapshot-bound observations."""
    entry = {k:event[k] for k in ("tool","callId","kind","step")}
    entry["check"] = event["args"]
    if event.get("intent"):
        entry["intent"] = event["intent"]
    if event.get("order") is not None:
        entry["order"] = event["order"]
    if event.get("phase") == "started":
        return dict(entry, result={"status": "running", "reason": "等待工具返回"})
    result = event.get("observation")
    if event.get("blocked"):
        return dict(entry, result={"status": "not_executed", "reason": event["blocked"]})
    if event.get("error"):
        result = {"status":"error", "reason":"工具调用失败"}
    elif not result:
        messages = {"skill":"技能已加载", "read_skill_resource":"技能资料已读取"}
        message = messages.get(entry["tool"])
        result = {"status":"loaded" if message else "unavailable",
                  "reason":message or "工具未提供可展示观测"}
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


def interrupt_observations(history):
    for entry in history:
        if entry.get("result", {}).get("status") == "running":
            entry["result"] = {"status": "interrupted", "reason": "调查已中断，未取得工具结果"}


def validate(report, history, snapshot):
    version = report.get("version") if isinstance(report, dict) else None
    schema = validators[version] if type(version) is int and version in validators else validators[3]
    invalid = next(schema.iter_errors(report), None)
    if invalid is not None:
        field = ".".join(map(str, invalid.absolute_path)) or "report"
        raise ValueError(f"{field} 不符合报告格式（{invalid.validator}）")
    refs = {h["result"]["id"] for h in history if h["kind"]=="execution"
            and h["result"].get("status")=="ok" and h["result"].get("snapshot")==snapshot
            and h["result"].get("id")}
    nodes = {f["id"]:f for f in report["findings"]}
    if len(nodes) != len(report["findings"]):
        raise ValueError("duplicate finding")
    for f in nodes.values():
        missing = set(f["evidence"]) - refs
        if missing:
            raise ValueError(f"发现 {f['id']} 引用了本轮不可用的证据 {min(missing)}")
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


def accept(report, history, snapshot, catalog):
    if not isinstance(report, dict) or report.get("version") != 3:
        raise ValueError("请按 version 3 提交报告")
    status = validate(report, history, snapshot)
    categories = report.get("findingCategories", [])
    if catalog is None:
        if categories:
            raise ValueError("本批次未配置错误类别目录")
        return status, report
    findings = {item["id"] for item in report["findings"]}
    assigned = {item["findingId"] for item in categories}
    if assigned != findings or len(categories) != len(assigned):
        raise ValueError("findingCategories 必须为每项发现提供且只提供一个类别条目")
    names = {entry["id"]: entry["name"] for entry in catalog["categories"]}
    for item in categories:
        key = item["categoryId"]
        if key is None:
            if not item.get("reason", "").strip():
                raise ValueError(f"请说明发现 {item['findingId']} 的类别待确认原因")
        elif key not in names:
            raise ValueError(f"类别 {key} 不在本批次的类别目录中")
    return status, dict(report, categoryCatalogVersion=catalog["version"], findingCategories=[
        dict(item, name=names.get(item["categoryId"])) for item in categories
    ])
