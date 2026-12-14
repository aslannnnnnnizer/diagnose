"""Offline demonstration using invented traces and deterministic model responses."""

from argparse import ArgumentParser
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
import json
from typing import Any

from .agent import investigate
from .contracts import Case, ErrorType, Evidence, TraceIndex, TraceRead, View

TYPES = (
    ErrorType("intent", "意图判断偏离用户请求"),
    ErrorType("skill", "选中的能力与当前请求不匹配"),
    ErrorType("tool", "实际工具功能与当前请求不匹配"),
    ErrorType("arguments", "工具参数不符合实际工具的契约"),
)
TOOL = View("tool/call", "最终执行分支的工具调用")
SKILL = View("route/skill", "选中的 skill 和它实际发出的工具调用")
INTENT = View("route/intent", "意图判断及分发实际使用的值")
SELECTOR = View("skill/tool-selection", "skill 内部工具选择的输入和输出")
TIMING = View("run/timing", "本次运行耗时摘要")


@dataclass(frozen=True)
class SyntheticTrace:
    sample_id: str
    snapshot_id: str
    results: Mapping[str, TraceRead]

    def index(self) -> TraceIndex:
        return TraceIndex(self.sample_id, self.snapshot_id, (TOOL, SKILL, TIMING))

    def read(self, view_id: str) -> TraceRead:
        return self.results[view_id]


def make_scenario(name: str) -> tuple[Case, SyntheticTrace]:
    if name not in {"wrong-intent", "wrong-selector", "missing-intent"}:
        raise ValueError("Unknown synthetic scenario")
    case = Case("sample-" + name, "调高屏幕亮度", "设备亮度没有提高", "设备设置调整失败。")
    snapshot_id = "snapshot-" + name

    def observation(view: View, evidence_id: str, values: dict[str, Any], *related: View) -> TraceRead:
        evidence = Evidence(evidence_id, f"synthetic://{snapshot_id}/{view.id}",
                            json.dumps(values, ensure_ascii=False))
        return TraceRead(snapshot_id, view.id, "available", (evidence,), related_views=related)

    results = {
        TOOL.id: observation(TOOL, "E-tool", {
            "function": "audio_volume", "operation_id": "op-7", "argument": "high",
            "return": "invalid_argument: expected integer level",
        }),
        SKILL.id: observation(SKILL, "E-skill", {
            "selected_skill": "brightness" if name == "wrong-selector" else "audio",
            "issued_operation_id": "op-7",
        }, INTENT, SELECTOR),
        TIMING.id: observation(TIMING, "E-timing", {"duration_ms": 420}),
        INTENT.id: observation(INTENT, "E-intent", {
            "classified": "audio", "used_by_dispatch": "audio", "selected_skill": "audio",
        }),
        SELECTOR.id: observation(SELECTOR, "E-selector", {
            "selected_skill": "brightness", "request": "raise_brightness",
            "chosen_tool": "audio_volume", "issued_operation_id": "op-7",
        }),
    }
    if name == "missing-intent":
        results[INTENT.id] = TraceRead(
            snapshot_id, INTENT.id, "unavailable", note="分发使用的意图值未采集。",
        )
    return case, SyntheticTrace(case.sample_id, snapshot_id, results)


def _check(view: View, question: str, *outcomes: tuple[str, str]) -> dict[str, Any]:
    return {
        "action": "read_trace", "view_id": view.id, "question": question,
        "outcomes": [{"observation": obs, "implication": meaning} for obs, meaning in outcomes],
    }


def _finding(finding_id: str, description: str, error_type: str, role: str, *refs: str) -> dict[str, Any]:
    return {
        "id": finding_id, "description": description, "type_ids": [error_type],
        "role": role, "certainty": "confirmed", "evidence_ids": list(refs),
    }


def _link(cause: str, effect: str, *refs: str) -> dict[str, Any]:
    return {"cause_id": cause, "effect_id": effect, "certainty": "confirmed",
            "evidence_ids": list(refs)}


def scripted_model(
    messages: Sequence[Mapping[str, str]], *, read_neutral_view: bool = False,
) -> dict[str, Any]:
    """Choose scripted actions from returned observations, rather than the scenario name."""
    payloads = [json.loads(message["content"]) for message in messages if message["role"] == "user"]
    reads = [item["result"] for item in payloads if item["kind"] == "trace_result"]
    observations = {result["view_id"]: result for result in reads}
    if not reads and read_neutral_view:
        return _check(TIMING, "有没有能解释设备未变化的超时证据？",
                      ("出现明确超时", "核查操作是否在截止前执行"),
                      ("只有常规耗时", "继续核查实际工具功能"))
    if TOOL.id not in observations:
        return _check(TOOL, "执行工具的功能与用户请求是否一致？",
                      ("执行音量操作", "检查是谁选中了工具"),
                      ("执行亮度操作", "检查执行结果和失败返回"))
    if SKILL.id not in observations:
        return _check(SKILL, "错工具是被错选的 skill 发起，还是目标 skill 内部选错？",
                      ("返回音量 skill", "追分发消费的意图值"),
                      ("返回亮度 skill", "追 skill 内部工具选择"))

    skill = json.loads(observations[SKILL.id]["evidence"][0]["content"])["selected_skill"]
    if skill == "brightness" and SELECTOR.id not in observations:
        return _check(SELECTOR, "亮度 skill 使用什么输入选择了实际工具？",
                      ("收到亮度请求却选了音量工具", "定位到 skill 内部工具选择"),
                      ("收到的请求已变成音量", "追 skill 输入来源"))
    if skill == "audio" and INTENT.id not in observations:
        return _check(INTENT, "分发实际使用了什么意图？",
                      ("使用音量意图", "核实名义意图判断是上游原因"),
                      ("使用亮度意图", "核查意图到 skill 的分发映射"))

    findings = [
        _finding("tool", "实际调用音量工具，未执行亮度调整。", "tool", "consequence", "E-tool"),
        _finding("arguments", "音量工具拒绝非整数参数，参数问题单独记载。", "arguments",
                 "associated", "E-tool"),
    ]
    links, roots, gaps = [], [], []
    if skill == "brightness":
        findings.append(_finding("selector", "亮度 skill 的选择器发出音量操作。", "tool",
                                 "cause", "E-selector"))
        links.append(_link("selector", "tool", "E-selector", "E-tool"))
        roots.append("selector")
        summary = "已定位到亮度 skill 内部的工具选择。"
    elif observations[INTENT.id]["status"] == "available":
        findings.extend((
            _finding("skill", "本次选择音量 skill，并由它发出音量操作。", "skill",
                     "consequence", "E-skill"),
            _finding("intent", "亮度请求被判为音量意图，且实际用于分发。", "intent",
                     "cause", "E-intent"),
        ))
        links.extend((_link("intent", "skill", "E-intent", "E-skill"),
                      _link("skill", "tool", "E-skill", "E-tool")))
        roots.append("intent")
        summary = "已追到错误意图被用于分发。"
    else:
        findings.append(_finding("skill", "本次选择了音量 skill。", "skill", "observation", "E-skill"))
        links.append(_link("skill", "tool", "E-skill", "E-tool"))
        gaps.append("缺少分发实际采用的意图，无法区分意图误判和分发映射错误。")
        summary = "已定位到 skill 选择和工具调用，根因无法继续确定。"

    return {"action": "finish", "report": {
        "summary": summary, "findings": findings, "causal_links": links,
        "root_cause_ids": roots, "gaps": gaps, "recommendations": [],
    }}


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", default="wrong-intent",
                        choices=("wrong-intent", "wrong-selector", "missing-intent"))
    args = parser.parse_args()
    case, trace = make_scenario(args.scenario)
    result = investigate(case, trace, scripted_model, error_types=TYPES)
    print(json.dumps(asdict(result), ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
