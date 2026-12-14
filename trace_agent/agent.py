"""Drive a bounded, evidence-led investigation of one trace snapshot."""

from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
import json
from typing import Any, Literal

from .contracts import Case, ErrorType, Evidence, Model, TraceRead, TraceReader, View
from .prompts import SYSTEM_PROMPT, payload_message
from .report import validate_report


class TraceContractError(ValueError):
    """A trace adapter result violated the versioned contract."""


class ModelOutputError(ValueError):
    """The model repeated an invalid action after receiving validation feedback."""


@dataclass(frozen=True)
class Outcome:
    observation: str
    implication: str


@dataclass(frozen=True)
class Check:
    view_id: str
    question: str
    outcomes: tuple[Outcome, ...]


@dataclass(frozen=True)
class InvestigationStep:
    check: Check
    result: TraceRead
    cached: bool


@dataclass(frozen=True)
class Investigation:
    sample_id: str
    snapshot_id: str
    report: dict[str, Any]
    steps: tuple[InvestigationStep, ...]
    evidence: tuple[Evidence, ...]
    stop_reason: Literal["model_finished", "read_budget_exhausted"]
    model_calls: int


def _record_views(known: dict[str, View], incoming: Iterable[View]) -> None:
    for view in incoming:
        if not view.id.strip() or not view.description.strip():
            raise TraceContractError("A view needs an ID and description")
        if view.id in known and known[view.id] != view:
            raise TraceContractError(f"Conflicting metadata for view {view.id!r}")
        known[view.id] = view


def _validate_read(
    snapshot_id: str, view_id: str, result: TraceRead, known: dict[str, Evidence]
) -> None:
    if (result.snapshot_id, result.view_id) != (snapshot_id, view_id):
        raise TraceContractError("Read does not match the requested snapshot and view")
    if result.status not in {"available", "partial", "unavailable"}:
        raise TraceContractError("Unknown read status")
    if result.status != "available" and not result.note.strip():
        raise TraceContractError("Partial and unavailable views require a note")
    if result.status == "unavailable" and result.evidence:
        raise TraceContractError("Unavailable views cannot supply evidence")
    if result.status == "available" and not result.evidence:
        raise TraceContractError("Available views need a sourced observation, even when empty")
    for item in result.evidence:
        if not all(value.strip() for value in (item.id, item.source, item.content)):
            raise TraceContractError("Evidence needs an ID, source and content")
        if item.id in known and known[item.id] != item:
            raise TraceContractError(f"Conflicting evidence ID {item.id!r}")
        known[item.id] = item


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value


def _parse_action(
    raw: str | dict[str, Any], remaining: int, known: dict[str, Evidence], types: set[str]
) -> Check | dict[str, Any]:
    action = json.loads(raw) if isinstance(raw, str) else raw
    if not isinstance(action, dict):
        raise ValueError("Return one JSON action object")
    if action.get("action") == "finish":
        return validate_report(action.get("report"), set(known), types)
    if action.get("action") != "read_trace" or not remaining:
        raise ValueError("Return a finish action, or read_trace while reads remain")
    outcomes = action.get("outcomes")
    if not isinstance(outcomes, list) or len(outcomes) < 2:
        raise ValueError("A check needs at least two possible observations and implications")
    parsed = []
    for outcome in outcomes:
        if not isinstance(outcome, dict):
            raise ValueError("Each check outcome must be an object")
        parsed.append(Outcome(
            _text(outcome.get("observation"), "observation"),
            _text(outcome.get("implication"), "implication"),
        ))
    if len({item.observation.strip().casefold() for item in parsed}) < 2:
        raise ValueError("A check needs distinct possible observations")
    return Check(
        _text(action.get("view_id"), "view_id"),
        _text(action.get("question"), "question"),
        tuple(parsed),
    )


def _decide(
    model: Model, messages: list[dict[str, str]], remaining: int,
    evidence: dict[str, Evidence], type_ids: set[str],
) -> tuple[Check | dict[str, Any], int]:
    for call_count in (1, 2):
        raw = model(tuple(dict(message) for message in messages))
        try:
            return _parse_action(raw, remaining, evidence, type_ids), call_count
        except ValueError as error:
            if call_count == 2:
                raise ModelOutputError(str(error)) from error
            # Do not include malformed, potentially unbounded model output in history.
            messages.append(payload_message({
                "kind": "validation_error", "error": str(error), "remaining_reads": remaining,
            }))
    raise AssertionError("Expected a decision or a validation error")


def investigate(
    case: Case,
    trace: TraceReader,
    model: Model,
    *,
    error_types: Sequence[ErrorType] = (),
    max_reads: int = 6,
) -> Investigation:
    """Ask the model to choose checks, and feed it their actual observations."""
    if max_reads < 0:
        raise ValueError("max_reads must be non-negative")
    type_ids = {entry.id for entry in error_types}
    if len(type_ids) != len(error_types) or any(
        not entry.id.strip() or not entry.definition.strip() for entry in error_types
    ):
        raise ValueError("Error types need unique IDs and definitions")

    index = trace.index()
    if not case.sample_id.strip() or index.sample_id != case.sample_id or not index.snapshot_id.strip():
        raise TraceContractError("Index needs the current sample ID and a snapshot ID")
    views: dict[str, View] = {}
    _record_views(views, index.views)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        payload_message({
            "kind": "case", "case": asdict(case), "trace_index": asdict(index),
            "error_types": [asdict(entry) for entry in error_types], "remaining_reads": max_reads,
        }),
    ]
    reads: dict[str, TraceRead] = {}
    evidence: dict[str, Evidence] = {}
    steps: list[InvestigationStep] = []
    model_calls = 0

    for remaining in range(max_reads, -1, -1):
        decision, calls = _decide(model, messages, remaining, evidence, type_ids)
        model_calls += calls
        if isinstance(decision, dict):
            return Investigation(
                case.sample_id, index.snapshot_id, decision, tuple(steps), tuple(evidence.values()),
                "model_finished" if remaining else "read_budget_exhausted", model_calls,
            )

        view_id = decision.view_id
        cached = view_id in reads
        if cached:
            result = reads[view_id]
        elif view_id not in views:
            result = TraceRead(
                index.snapshot_id, view_id, "unavailable",
                note="此视图未出现在目录或已返回的关联视图中，请从已知视图里选择。",
            )
        else:
            result = trace.read(view_id)
            _validate_read(index.snapshot_id, view_id, result, evidence)
            _record_views(views, result.related_views)
            reads[view_id] = result

        step = InvestigationStep(decision, result, cached)
        steps.append(step)
        messages.append({
            "role": "assistant",
            "content": json.dumps({"action": "read_trace", **asdict(decision)}, ensure_ascii=False),
        })
        messages.append(payload_message({
            "kind": "trace_result", "result": asdict(result), "cached": cached,
            "remaining_reads": remaining - 1,
        }))
    raise AssertionError("The final model call must finish or reject its output")
