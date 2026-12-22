import re
from graphlib import CycleError, TopologicalSorter
from jsonschema import Draft202012Validator
from .settings import DEFAULT_VALIDATION_FEEDBACK, ROOT, read

validators = {
    version: Draft202012Validator(read(ROOT/"diagnosis/schemas"/filename))
    for version, filename in enumerate(("report.json", "report-v2.json", "report-v3.json", "report-v4.json"), 1)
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


def reject_issues(issues, feedback=None):
    if not issues:
        return
    feedback = {**DEFAULT_VALIDATION_FEEDBACK, **(feedback or {})}
    max_issues, max_chars = feedback["maxIssues"], feedback["maxFeedbackChars"]
    lines, size = [], 0
    for issue in issues:
        if ((max_issues is not None and len(lines) >= max_issues)
                or (max_chars is not None and size + len(issue) > max_chars)):
            break
        lines.append(issue)
        size += len(issue) + 1
    if len(lines) < len(issues):
        omitted = f"还有未列出的校验问题（{len(issues)-len(lines)} 项），请修复以上问题后重新提交。"
        if max_chars is None:
            lines.append(omitted)
        else:
            while lines and len("\n".join([*lines,omitted])) > max_chars:
                lines.pop()
                omitted = f"还有未列出的校验问题（{len(issues)-len(lines)} 项），请修复以上问题后重新提交。"
            if not lines:
                available = max(0, max_chars-len(omitted)-1)
                lines.append(issues[0][:available])
            lines.append(omitted)
    message = "\n".join(lines).strip()
    raise ValueError(message if max_chars is None else message[:max_chars])


def schema_issue(error):
    field = ".".join(map(str, error.absolute_path)) or "report"
    if error.validator == "required":
        missing = [key for key in error.validator_value if key not in error.instance]
        detail = "缺少必填字段 " + "、".join(missing)
    elif error.validator == "additionalProperties":
        detail = "只允许字段 " + "、".join(error.schema.get("properties", {}))
    else:
        detail = f"须满足 {error.validator}={error.validator_value}"
    return f"{field} {detail}"


def validate(report, history, snapshot, feedback=None):
    version = report.get("version") if isinstance(report, dict) else None
    schema = validators[version] if type(version) is int and version in validators else validators[4]
    reject_issues([schema_issue(error) for error in schema.iter_errors(report)], feedback)
    refs = {h["result"]["id"] for h in history if h["kind"]=="execution"
            and h["result"].get("status")=="ok" and h["result"].get("snapshot")==snapshot
            and h["result"].get("id")}
    nodes = {f["id"]:f for f in report["findings"]}
    if len(nodes) != len(report["findings"]):
        raise ValueError("findings.id 必须唯一，请为各发现使用独立编号并同步更新 links 和 roots")
    finding_issues = []
    for f in nodes.values():
        missing = set(f["evidence"]) - refs
        if missing:
            finding_issues.append(f"发现 {f['id']} 引用了本轮不可用的证据 {min(missing)}；请使用本快照已取得的执行证据，无法核实的内容写入 gaps")
    graph = {k:set() for k in nodes}
    link_issues = []
    for i, link in enumerate(report["links"]):
        a,b = link["from"],link["to"]
        proof = set(link["evidence"])
        name = f"links[{i}] {a} → {b}"
        if a not in nodes or b not in nodes:
            link_issues.append(f"{name} 引用了不存在的发现，请修正发现编号或移除不成立的边")
            continue
        if a in graph[b]:
            link_issues.append(f"{name} 重复声明了同一因果边，请合并重复关系")
            continue
        graph[b].add(a)
        missing = proof - refs
        uncovered = [k for k in (a,b) if not proof.intersection(nodes[k]["evidence"])]
        causes = []
        if missing:
            causes.append(f"引用了本轮不可用的证据 {min(missing)}")
        for k in uncovered:
            available = sorted(set(nodes[k]["evidence"]) & refs)
            example = f"（该发现的有效证据如 {available[0]}）" if available else "（该发现暂无可用证据）"
            causes.append(f"缺少发现 {k} 一端的证据{example}")
        if causes:
            link_issues.append(f"{name}：{'；'.join(causes)}。仅在有真实传播依据时补入相应证据，否则删除该边并保留已核实发现")
    try:
        TopologicalSorter(graph).prepare()
    except CycleError:
        link_issues.insert(0, "links 中存在因果环，请核对传播方向并移除无法证实的关系")
    root_issues = []
    for root in report["roots"]:
        if root not in nodes:
            root_issues.append(f"roots 中的 {root} 不是已列出的发现")
            continue
        if graph[root]:
            root_issues.append(f"roots 中的 {root} 存在声明的上游发现 {min(graph[root])}，请核对传播证据和根因位置")
        if nodes[root]["impact"]!="supported":
            root_issues.append(f"roots 中的 {root} 的 impact={nodes[root]['impact']}，只有影响已得到执行证据支持的发现才能作为确认根因；保留原有不确定性并从 roots 移除该发现")
    if not report["roots"] and not report["gaps"]:
        root_issues.append("roots 为空时 gaps 必须记录尚缺的证据或无法确认根因的具体原因")
    if root_issues:
        root_issues[0] += "。若没有可确认的根因，保留已核实发现，填写 roots=[] 及具体 gaps，insufficient 同样是有效完成状态"
    groups = (root_issues, link_issues, finding_issues)
    reject_issues([group[0] for group in groups if group] + [issue for group in groups for issue in group[1:]],feedback)
    return "submitted" if report["roots"] else "insufficient"


def accept(report, history, snapshot, catalog, feedback=None):
    if not isinstance(report, dict) or report.get("version") != 4:
        raise ValueError("请按 version 4 提交报告")
    status = validate(report, history, snapshot, feedback)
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
