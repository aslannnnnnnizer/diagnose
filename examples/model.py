"""Deterministic OpenAI streaming fixture. Never used by the internal profile."""
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4


def restored(messages):
    for m in reversed(messages):
        text = m.get("content")
        if isinstance(text,list):
            text = "\n".join(x.get("text","") for x in text)
        if text and "DEMO_STATE=" in text:
            return json.JSONDecoder().raw_decode(text.split("DEMO_STATE=")[-1])[0]
    return {}


def summary(messages):
    state = restored(messages)
    for m in messages:
        if m["role"] == "tool":
            text = m["content"]
            if isinstance(text,list):
                text = text[0]["text"]
            if '"locator"' in text:
                d = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
                d["value"].pop("padding",None)
                state[d["locator"].split(".")[-1]] = d
    return "DEMO_STATE="+json.dumps(state)


def choose_actions(payload):
    messages = payload["messages"]
    compact = "CONTEXT CHECKPOINT COMPACTION" in str(messages[-1])
    previous = [m for m in messages if m["role"] == "tool"]
    tools = [t["function"]["name"] for t in payload.get("tools",[])]
    if compact:
        return "本次压缩后按证据编号继续。"+summary(messages)
    checkpoint = restored(messages)
    assert "skill" in tools and "mcp__trace__read" in tools, tools
    assert set(tools) <= {"skill", "read_skill_resource", "declare_investigation", "submit_report", "mcp__trace__read", "mcp__kb__read",
                          "list_mcp_resource_templates","list_mcp_resources","read_mcp_resource"}, tools
    if not previous and not checkpoint:
        return [("skill", {"name": "device-check"})]
    evidence = checkpoint
    for m in previous:
        text = m["content"]
        if isinstance(text, list):
            text = text[0]["text"]
        if '"locator"' in text:
            # The long fixture may have a pruned body. References are at the front.
            text = text.split('"padding"')[0].rstrip(", ")
            data = json.JSONDecoder().raw_decode(text[text.index("{"):]+ "}}")[0]
            evidence[data["locator"].split(".")[-1]] = data

    def read(target, question, yes, no):
        return ("mcp__trace__read", dict(target=target, question=question, if_yes=yes, if_no=no))

    if not evidence:
        return [read("action", "实际指令是否调节音量？", "核对服务选择", "复核判词与执行差异"),
                read("note", "是否同时出现低电量告警？", "单独记录", "排除告警"),
                ("read_skill_resource", dict(skill="device-check", path="references/routing.md"))]
    called = evidence["action"]["value"]["called"]
    wrong = called == "volume"
    if wrong and "service" not in evidence:
        return [read("service", "是否选中声音服务？", "追溯上游意图", "核对工具映射")]
    routed = wrong and evidence["service"]["value"]["selected"] == "sound"
    if routed and "intent" not in evidence and not any('"missing"' in str(x) for x in previous):
        return [read("intent", "上游是否下发声音意图？", "核对传播关系", "保留来源缺口")]
    findings, links, roots, gaps = [], [], [], []
    def finding(key, label, expected, actual, impact="supported"):
        findings.append(dict(id=key, label=label, expected=expected, actual=actual,
                             impact=impact, evidence=[evidence[key]["id"]]))
    def link(a, b, mechanism):
        links.append({"from": a, "to": b, "mechanism": mechanism,
                      "evidence": [evidence[k]["id"] for k in (a,b)]})
    if wrong:
        finding("action", "工具调用错误", "调节屏幕亮度", "调节了音量")
        if routed:
            finding("service", "服务选择错误", "display", "sound")
            link("service","action","工具调用方为所选声音服务")
            if evidence.get("intent",{}).get("value",{}).get("classified") == "sound":
                finding("intent", "意图识别错误", "display", "sound")
                link("intent","service","声音意图直接决定了本次服务分发")
                roots.append("intent")
            else:
                gaps.append("意图来源缺失，不能确认服务选择的上游原因")
        else:
            roots.append("action")
    else:
        gaps.append("日志记录为亮度操作，与判词冲突，缺少端侧反馈")
    if evidence.get("note",{}).get("value",{}).get("battery") == "low":
        finding("note", "低电量告警", "正常", "低电量，与问题的关系未知", "uncertain")
    report = dict(version=3, phenomenon="请求调亮屏幕，反馈音量增加",
                summary="已回查调用方和实际指令" if wrong else "判词与执行记录冲突",
                findings=findings, links=links, roots=roots, gaps=gaps,
                suggestions=["复核意图分类"] if routed and roots else ["补查端侧反馈或工具映射"])
    if any("本批次错误类别目录" in str(message.get("content")) for message in messages if message["role"] in ("system", "developer")):
        categories = {"intent": "routing", "service": "routing", "action": "execution"}
        report["findingCategories"] = []
        for item in findings:
            category = dict(findingId=item["id"], categoryId=categories.get(item["id"]))
            if category["categoryId"] is None:
                category["reason"] = "此发现尚未确认与该问题的关系"
            report["findingCategories"].append(category)
    return [("submit_report", dict(report=report))]


def declare(actions, messages):
    intents = []
    purposes = {
        "action": "区分下发指令偏差和设备端执行偏差",
        "note": "核实是否存在需要单独记录的伴随告警",
        "service": "确认实际调用方，以判断偏差位于分发还是工具映射",
        "intent": "核实偏差是否已经出现在上游意图",
    }
    for index, (tool, args) in enumerate(actions, 1):
        if tool == "mcp__trace__read":
            intents.append(dict(calls=[index], text=purposes[args["target"]]))
    assessments = []
    for message in reversed(messages):
        text = message.get("content")
        if isinstance(text, list):
            text = "\n".join(item.get("text", "") for item in text)
        if message["role"] == "user" and isinstance(text, str) and "待判断取证调用号" in text:
            assessments.extend(dict(callIds=[call], evidenceIds=[], text="依据已有观测保留可确认内容，缺失结果仍待核实")
                               for call in text.split("待判断取证调用号 ")[-1].split())
            break
        if message["role"] != "tool" or not isinstance(text, str):
            continue
        if "调查声明已保存" in text or "有效条目已保存" in text:
            break
        marker = re.search(r"DIAGNOSE_CHECK_ID=(\S+)", text)
        if marker:
            detail = "未取得这项观测，暂时无法用它区分候选原因" if '"missing"' in text or "Error:" in text else "已阅读本次结果，结合其他执行观测判断偏差位置"
            assessments.append(dict(callIds=[marker[1]], evidenceIds=[], text=detail))
    return dict(intents=intents, assessments=assessments)


def decide(payload):
    actions = choose_actions(payload)
    tools = {tool["function"]["name"] for tool in payload.get("tools", [])}
    if isinstance(actions, list) and "declare_investigation" in tools and any(
            tool in ("mcp__trace__read", "submit_report") for tool, _ in actions):
        return [("declare_investigation", declare(actions, payload["messages"])), *actions]
    return actions


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if hasattr(self.server, "record"):
            self.server.record.append(payload)
        result = decide(payload)
        delta = {"role":"assistant"}
        is_call = isinstance(result, list)
        if is_call:
            delta["tool_calls"] = [dict(index=i, id=f"call_{uuid4().hex}",
                type="function", function=dict(name=name, arguments=json.dumps(args, ensure_ascii=False)))
                for i,(name,args) in enumerate(result)]
        else:
            delta["content"] = result if isinstance(result,str) else json.dumps(result, ensure_ascii=False)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for d, finish in [(delta,None), ({}, "tool_calls" if is_call else "stop")]:
            chunk = dict(id="chatcmpl-demo", object="chat.completion.chunk", created=int(time.time()),
                         model=payload["model"], choices=[dict(index=0, delta=d, finish_reason=finish)])
            if finish:
                chunk["usage"] = dict(prompt_tokens=320,completion_tokens=80,total_tokens=400)
            self.wfile.write(("data: "+json.dumps(chunk)+"\n\n").encode())
        self.wfile.write(b"data: [DONE]\n\n")


def start():
    server = ThreadingHTTPServer(("127.0.0.1",0), Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server
