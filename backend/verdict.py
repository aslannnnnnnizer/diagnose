"""Display-only contract shared by internal preparation and the workbench."""
import math


def text(value, limit=4000):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= limit


def presentation(data):
    if not isinstance(data, dict) or data.get("kind") not in ("decision", "scores", "checks"):
        return None
    kind = data["kind"]
    items = data.get("items", [])
    if not isinstance(items, list) or len(items) > 100:
        return None
    result = {"kind": kind, "items": []}
    if kind != "scores":
        if type(data.get("passed")) is not bool:
            return None
        result["passed"] = data["passed"]
    if kind != "decision" and not items:
        return None
    for item in items:
        if not isinstance(item, dict) or not text(item.get("label"), 256):
            return None
        entry = {"label": item["label"]}
        if "reason" in item:
            if not text(item["reason"], 12000):
                return None
            entry["reason"] = item["reason"]
        if kind == "scores":
            score, maximum = item.get("score"), item.get("maxScore")
            if type(score) not in (int, float) or type(maximum) not in (int, float) or not (0 <= score <= maximum < math.inf and maximum > 0):
                return None
            refs = item.get("references", [])
            if not isinstance(refs, list) or len(refs) > 100 or not all(text(ref) for ref in refs):
                return None
            entry.update(score=score, maxScore=maximum, references=refs)
        elif kind == "checks":
            if type(item.get("passed")) is not bool:
                return None
            entry["passed"] = item["passed"]
        result["items"].append(entry)
    return result
