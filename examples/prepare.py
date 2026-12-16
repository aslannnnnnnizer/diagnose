"""Offline fixture. Never open paths or URLs supplied by web users."""
import json
import re


def present_verdict(row):
    """Example content-based presentation for three synthetic input templates."""
    value = row["verdict"]
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return None
    if not isinstance(value, dict):
        return None
    if set(value) == {"decision", "explanation"} and value["decision"] in ("ok", "nok") and isinstance(value["explanation"], str):
        return dict(kind="decision", passed=value["decision"]=="ok",
                    items=[dict(label="整项任务", reason=value["explanation"])])
    if set(value) == {"dimensions"} and isinstance(value["dimensions"], dict):
        items = []
        for dimension, score in value["dimensions"].items():
            if not isinstance(score, dict) or type(score.get("score")) is not int or not 1 <= score["score"] <= 5:
                return None
            items.append(dict(label=dimension, score=score["score"], maxScore=5,
                              reason=score.get("reason"), references=score.get("references", [])))
        return dict(kind="scores", items=items)
    if (set(value) == {"has_issue", "checklist"} and type(value["has_issue"]) is bool
            and isinstance(value["checklist"], str)):
        checks = re.fullmatch(r"- 上下文连续 = (是|否)\n- 目标匹配 = (是|否)", value["checklist"])
        if checks:
            return dict(kind="checks", passed=not value["has_issue"],
                        items=[dict(label=label, passed=answer=="是")
                               for label, answer in zip(("上下文连续", "目标匹配"), checks.groups())])
    return None


def prepare(row):
    ref = row.get("dm_log_path") or row.get("dm_log_url", "")
    for n in range(1, 9):
        if ref in (f"synthetic/{n}", f"https://example.invalid/{n}"):
            return {"snapshot": f"fixture-v1-{n}", "context": "合成设备快照，亮度与音量分属两个服务。"}
    raise ValueError("unknown_fixture")
