"""Minimal *fixture server* for native DSH MCP. All snapshots are synthetic."""
import os
import json
import sys

snapshot = os.environ["DIAGNOSE_SNAPSHOT"]
variant = int(snapshot.split("-")[-1])
kind = os.environ.get("DEMO_KIND", "trace")
tool = {"name": "read", "description": "读取当前执行快照，或查阅该来源的参考资料。",
        "inputSchema": {"type": "object", "properties": {
            "target": {"type": "string", "enum": ["action", "service", "intent", "note"]},
            "question": {"type": "string", "description": "简述要核实的区别"},
            "if_yes": {"type": "string"}, "if_no": {"type": "string"}},
            "required": ["target", "question"]}}


def observe(target, seq):
    route = variant in (1, 3, 6, 7)
    actual = "brightness" if variant == 5 else "volume"
    data = {
        "action": {"called": actual, "by": "sound" if route else "display"},
        "service": {"selected": "sound" if route else "display",
                    "from": "sound" if route else "display"},
        "intent": {"classified": "sound" if route else "display"},
        "note": {"battery": "low" if variant == 4 else "normal"}
    }
    if variant == 6:
        data["note"]["ambient"] = "quiet"
    if variant == 7:
        data["action"]["padding"] = "z" * 270000
    if kind != "trace":
        data = {"note": "历史参考，不能作为本次证据"}
    if target not in data or (variant == 3 and target == "intent"):
        return {"status": "missing", "reason": "该字段未记录", "snapshot": snapshot}
    return dict(status="ok", id=f"{os.environ['DIAGNOSE_RUN'][:10]}-{kind}-{seq}",
                snapshot=snapshot, locator="$.device." + target, value=data[target],
                truncated=False, redacted=False)


def serve(req, seq):
    method = req["method"]
    if method == "initialize":
        return {"protocolVersion": req["params"]["protocolVersion"],
                "capabilities": {"tools": {}}, "serverInfo": {"name": kind, "version": "1.0"}}
    if method == "tools/list":
        return {"tools": [tool]}
    if method == "tools/call":
        target = req["params"]["arguments"]["target"]
        if variant == 8 and target == "note":
            return {"isError": True, "content": [{"type": "text", "text": "fixture lookup failed"}]}
        result = observe(target, seq)
        return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}
    return {}


for i, line in enumerate(sys.stdin.buffer):
    msg = json.loads(line)
    if "id" in msg:
        response = {"jsonrpc": "2.0", "id": msg["id"], "result": serve(msg, i)}
        print(json.dumps(response), flush=True)
