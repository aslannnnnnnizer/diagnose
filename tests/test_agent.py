import json
import unittest
from dataclasses import replace
from functools import partial

from trace_agent import Evidence, ModelOutputError, TraceContractError, TraceRead, investigate
from trace_agent.demo import INTENT, SELECTOR, SKILL, TIMING, TOOL, TYPES, make_scenario, scripted_model


def check(view_id):
    return {
        "action": "read_trace", "view_id": view_id, "question": "哪一步执行了实际动作？",
        "outcomes": [
            {"observation": "有动作记录", "implication": "可以定位执行"},
            {"observation": "视图未提供动作记录", "implication": "继续核查证据覆盖范围"},
        ],
    }


def finish(*, evidence_ids=(), gaps=("执行证据不足。",)):
    findings = []
    if evidence_ids:
        findings.append({
            "id": "tool", "description": "工具执行异常", "type_ids": [],
            "role": "cause", "certainty": "confirmed", "evidence_ids": list(evidence_ids),
        })
    return {"action": "finish", "report": {
        "summary": "完成调查", "findings": findings, "causal_links": [],
        "root_cause_ids": [], "gaps": list(gaps), "recommendations": [],
    }}


class InvestigationTests(unittest.TestCase):
    def test_paired_cases_follow_different_evidence_paths(self):
        for scenario, next_view, root in (
            ("wrong-intent", INTENT, "intent"),
            ("wrong-selector", SELECTOR, "selector"),
        ):
            with self.subTest(scenario=scenario):
                case, trace = make_scenario(scenario)
                result = investigate(case, trace, scripted_model, error_types=TYPES)
                self.assertEqual([s.check.view_id for s in result.steps], [TOOL.id, SKILL.id, next_view.id])
                self.assertEqual(result.report["root_cause_ids"], [root])
                self.assertEqual(result.model_calls, 4)
                self.assertTrue(result.report["causal_links"])
                self.assertFalse(any(
                    link["effect_id"] == "arguments" for link in result.report["causal_links"]
                ))

    def test_unavailable_intent_preserves_confirmed_boundary(self):
        case, trace = make_scenario("missing-intent")
        result = investigate(case, trace, scripted_model, error_types=TYPES)
        self.assertEqual(result.steps[-1].result.status, "unavailable")
        self.assertIn("分发", result.report["gaps"][0])
        self.assertEqual(result.report["root_cause_ids"], [])
        self.assertIn("skill", {item["id"] for item in result.report["findings"]})

    def test_neutral_evidence_leaves_root_and_causal_links_unchanged(self):
        case, trace = make_scenario("wrong-intent")
        baseline = investigate(case, trace, scripted_model, error_types=TYPES)
        neutral = investigate(case, trace, partial(scripted_model, read_neutral_view=True), error_types=TYPES)
        self.assertEqual(neutral.steps[0].check.view_id, TIMING.id)
        self.assertEqual(neutral.steps[1:], baseline.steps)
        self.assertEqual(neutral.report, baseline.report)

    def test_budget_forces_final_action_and_reads_cached_view_once(self):
        case, trace = make_scenario("wrong-intent")

        class CountingTrace:
            def __init__(self):
                self.reads = []

            def index(self):
                return trace.index()

            def read(self, view_id):
                self.reads.append(view_id)
                return trace.read(view_id)

        counted = CountingTrace()

        def model(messages):
            payload = json.loads(messages[-1]["content"])
            return check(TOOL.id) if payload["remaining_reads"] else json.dumps(finish())

        result = investigate(case, counted, model, max_reads=2)
        self.assertEqual(counted.reads, [TOOL.id])
        self.assertEqual([step.cached for step in result.steps], [False, True])
        self.assertEqual(result.stop_reason, "read_budget_exhausted")
        self.assertEqual(result.model_calls, 3)

    def test_zero_budget_never_reads(self):
        case, trace = make_scenario("wrong-intent")
        result = investigate(case, trace, lambda _: finish(), max_reads=0)
        self.assertEqual(result.steps, ())
        self.assertEqual(result.stop_reason, "read_budget_exhausted")

    def test_unknown_view_returns_feedback_without_calling_adapter(self):
        case, trace = make_scenario("wrong-intent")

        def model(messages):
            last = json.loads(messages[-1]["content"])
            if last["kind"] == "case":
                return check("not-advertised")
            self.assertEqual(last["result"]["status"], "unavailable")
            return finish()

        result = investigate(case, trace, model)
        self.assertEqual(result.evidence, ())
        self.assertIn("未出现在", result.steps[0].result.note)

    def test_rejects_unseen_evidence_after_one_repair(self):
        case, trace = make_scenario("wrong-intent")
        events = []

        def model(messages):
            events.append(json.loads(messages[-1]["content"])["kind"])
            return finish(evidence_ids=("fabricated",))

        with self.assertRaisesRegex(ModelOutputError, "only evidence IDs"):
            investigate(case, trace, model)
        self.assertEqual(events, ["case", "validation_error"])

    def test_corrected_response_after_invalid_check(self):
        case, trace = make_scenario("wrong-intent")

        def model(messages):
            last = json.loads(messages[-1]["content"])
            if last["kind"] == "case":
                return {**check(TOOL.id), "outcomes": []}
            self.assertIn("at least two", last["error"])
            return finish()

        result = investigate(case, trace, model)
        self.assertEqual(result.model_calls, 2)
        self.assertFalse(result.steps)

    def test_rejects_mixed_snapshot_and_conflicting_evidence(self):
        case, trace = make_scenario("wrong-intent")
        wrong_snapshot = replace(trace, results={
            TOOL.id: replace(trace.results[TOOL.id], snapshot_id="another-snapshot"),
        })
        with self.assertRaisesRegex(TraceContractError, "requested snapshot"):
            investigate(case, wrong_snapshot, lambda _: check(TOOL.id))

        conflict = replace(trace, results={
            **trace.results,
            SKILL.id: replace(trace.results[SKILL.id], evidence=(
                Evidence("E-tool", "synthetic://conflict", "Other observation"),
            )),
        })

        def model(messages):
            last = json.loads(messages[-1]["content"])
            return check(TOOL.id if last["kind"] == "case" else SKILL.id)

        with self.assertRaisesRegex(TraceContractError, "Conflicting evidence"):
            investigate(case, conflict, model)

    def test_rejects_unsourced_available_view(self):
        case, trace = make_scenario("wrong-intent")
        incomplete = replace(trace, results={
            TOOL.id: TraceRead(trace.snapshot_id, TOOL.id, "available")
        })
        with self.assertRaisesRegex(TraceContractError, "sourced observation"):
            investigate(case, incomplete, lambda _: check(TOOL.id))

    def test_rejects_unsupported_causal_link(self):
        case, trace = make_scenario("wrong-intent")
        report = finish(evidence_ids=("E-tool",))
        report["report"]["causal_links"] = [{
            "cause_id": "tool", "effect_id": "missing", "certainty": "confirmed",
            "evidence_ids": ["E-tool"],
        }]

        def model(messages):
            last = json.loads(messages[-1]["content"])
            return check(TOOL.id) if last["kind"] == "case" else report

        with self.assertRaisesRegex(ModelOutputError, "different existing findings"):
            investigate(case, trace, model)
