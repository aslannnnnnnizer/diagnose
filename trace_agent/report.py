"""Validate report structure and the identity of referenced evidence."""

from typing import Any


def _objects(parent: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = parent.get(key)
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"{key} must be a JSON array of objects")
    return value


def _strings(parent: dict[str, Any], key: str) -> list[str]:
    value = parent.get(key)
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError(f"{key} must be a JSON array of non-empty strings")
    return value


def _required_text(parent: dict[str, Any], key: str) -> str:
    value = parent.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")
    return value


def _check_references(
    item: dict[str, Any], evidence_ids: set[str], *, required: bool
) -> None:
    refs = _strings(item, "evidence_ids")
    if set(refs) - evidence_ids or (required and not refs):
        raise ValueError("Cite only evidence IDs returned in this investigation; evidence is required")


def validate_report(
    report: Any, evidence_ids: set[str], type_ids: set[str]
) -> dict[str, Any]:
    if not isinstance(report, dict):
        raise ValueError("report must be a JSON object")
    _required_text(report, "summary")
    gaps = _strings(report, "gaps")
    _strings(report, "recommendations")

    findings: dict[str, dict[str, Any]] = {}
    for item in _objects(report, "findings"):
        finding_id = _required_text(item, "id")
        _required_text(item, "description")
        if finding_id in findings:
            raise ValueError("Finding IDs must be unique")
        if set(_strings(item, "type_ids")) - type_ids:
            raise ValueError("Use IDs from the error type catalog, or leave type_ids empty")
        if _required_text(item, "role") not in {"cause", "consequence", "associated", "observation"}:
            raise ValueError("Unknown finding role")
        certainty = _required_text(item, "certainty")
        if certainty not in {"confirmed", "inferred", "pending"}:
            raise ValueError("Unknown finding certainty")
        if certainty == "pending" and not gaps:
            raise ValueError("Pending findings need an explicit evidence gap")
        _check_references(item, evidence_ids, required=certainty != "pending")
        findings[finding_id] = item

    effects = set()
    for link in _objects(report, "causal_links"):
        cause = _required_text(link, "cause_id")
        effect = _required_text(link, "effect_id")
        if cause == effect or cause not in findings or effect not in findings:
            raise ValueError("A causal link must connect two different existing findings")
        certainty = _required_text(link, "certainty")
        endpoint_certainties = {findings[cause]["certainty"], findings[effect]["certainty"]}
        if (
            certainty not in {"confirmed", "inferred"}
            or "pending" in endpoint_certainties
            or (certainty == "confirmed" and "inferred" in endpoint_certainties)
        ):
            raise ValueError("A causal link needs evidence and supported endpoints")
        _check_references(link, evidence_ids, required=True)
        effects.add(effect)

    for root_id in _strings(report, "root_cause_ids"):
        item = findings.get(root_id)
        if (
            item is None or item.get("role") != "cause"
            or item.get("certainty") == "pending" or root_id in effects
        ):
            raise ValueError("A root must be a supported cause with no reported upstream cause")
    return report
