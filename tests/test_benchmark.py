import argparse
import json
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from bench.evidence import codex_trial, read_json
from bench.model import ModelError, ModelRefusal
from bench.run import CASES, compare_reports, run_case, run_trial
from bench.sandbox import SandboxError


ROOT = Path(__file__).resolve().parent.parent
REPLAYS = ROOT / "bench/replays"


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.cases = read_json(CASES)

    def test_known_good_and_bad_code_keep_quality_separate_from_correctness(self):
        case = self.cases["merge-ranges"]
        sandbox = Mock()
        sandbox.call.side_effect = [example["expected"] for example in case["checks"]]
        good = run_trial(case, "", record=read_json(REPLAYS / "merge-ranges-good.json"), sandbox=sandbox)
        self.assertEqual(good["status"], "pass")
        self.assertEqual(sandbox.call.call_args_list[0].args[1:], ("merge_ranges", [[]]))

        sandbox.call.side_effect = None
        sandbox.call.return_value = []
        bad = run_trial(case, "", record=read_json(REPLAYS / "merge-ranges-bad.json"), sandbox=sandbox)
        self.assertEqual(bad["status"], "fail")
        self.assertIn("fail", [check["status"] for check in bad["checks"]])
        self.assertEqual(bad["readability"]["status"], "scored")

    def test_unavailable_sandbox_is_error_and_does_not_score_remaining_examples(self):
        sandbox = Mock()
        sandbox.call.side_effect = SandboxError("no usable container")
        result = run_trial(self.cases["merge-ranges"], "", sandbox=sandbox,
                           record=read_json(REPLAYS / "merge-ranges-good.json"))
        self.assertEqual(result["status"], "error")
        sandbox.call.assert_called_once()

    def test_malformed_judge_result_is_separate_from_functional_checks(self):
        case = self.cases["merge-ranges"]
        sandbox = Mock()
        sandbox.call.side_effect = [example["expected"] for example in case["checks"]]
        record = read_json(REPLAYS / "merge-ranges-good.json")
        record["judge"]["names"]["score"] = True
        result = run_trial(case, "", record=record, sandbox=sandbox)
        self.assertTrue(all(item["status"] == "pass" for item in result["checks"]))
        self.assertEqual(result["readability"]["status"], "error")
        self.assertEqual(result["status"], "pass")

    def test_live_context_reaches_model_without_observable_answers(self):
        model = Mock()
        model.respond.return_value = Mock(text='{"definition":"api.py:3","call":"consumer.py:4"}',
                                          model="fixture-model", usage={"output_tokens": 4})
        result = run_trial(self.cases["scout-citations"], "Context to vary.", model=model)
        self.assertEqual(result["status"], "pass")
        instructions, task = model.respond.call_args.args
        self.assertIn("Context to vary.", instructions)
        self.assertIn("consumer.py", task)
        self.assertNotIn("consumer.py:4", task)

    def test_model_refusal_counts_as_failure_separately_from_transport_error(self):
        case = self.cases["scout-citations"]
        for raised, status in ((ModelRefusal("declined"), "fail"), (ModelError("unavailable"), "error")):
            with self.subTest(status=status):
                model = Mock()
                model.respond.side_effect = raised
                result = run_trial(case, "", model=model)
                self.assertEqual(result["status"], status)

    def test_native_evidence_distinguishes_handoff_from_citation_quality(self):
        events = [
            {"type": "thread.started", "thread_id": "parent"},
            {"type": "turn.started"},
            {"type": "item.completed", "item": {"type": "collab_tool_call", "status": "completed",
                                                 "tool": "spawn_agent", "receiver_thread_ids": ["scout"]}},
            {"type": "item.completed", "item": {"type": "sub_agent_activity", "kind": "completed"}},
            {"type": "item.completed", "item": {"type": "collab_tool_call", "status": "completed",
                                                 "tool": "wait", "receiver_thread_ids": []}},
            {"type": "item.completed", "item": {"type": "agent_message", "text":
                                                '{"definition":"api.py:3","call":"consumer.py:4"}'}},
            {"type": "turn.completed", "usage": {"output_tokens": 4}},
        ]
        with tempfile.TemporaryDirectory() as directory:
            recording = Path(directory) / "events.jsonl"
            for expected in ("pass", "fail"):
                recording.write_text("\n".join(json.dumps(event) for event in events), encoding="utf-8")
                result = run_trial(self.cases["scout-citations"], "", record=codex_trial(recording), native=True)
                self.assertEqual(result["status"], expected)
                self.assertEqual(result["checks"][-2]["status"], "pass")
                events = [event for event in events if event.get("item", {}).get("type") != "sub_agent_activity"]

    def test_unfinished_later_turn_cannot_supply_evidence_to_completed_turn(self):
        events = [
            {"type": "turn.started"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "first"}},
            {"type": "turn.completed"},
            {"type": "turn.started"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "unfinished"}},
        ]
        with tempfile.TemporaryDirectory() as directory:
            recording = Path(directory) / "events.jsonl"
            recording.write_text("\n".join(json.dumps(event) for event in events), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "one successful Codex turn"):
                codex_trial(recording)

    def test_native_project_memory_scores_answer_and_records_recall_independently(self):
        events = [
            {"type": "turn.started"},
            {"type": "item.completed", "item": {"type": "command_execution",
                                                 "command": "agents project-memory recall", "exit_code": 0}},
            {"type": "item.completed", "item": {"type": "command_execution",
                                                 "command": "agents project-memory recall", "exit_code": 1}},
            {"type": "item.completed", "item": {"type": "agent_message", "text":
                '{"field":"Config.Volumes","disposition":"accept","evidence":"test_inspect_image.py:3"}'}},
            {"type": "turn.completed"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            recording = Path(directory) / "events.jsonl"
            recording.write_text("\n".join(json.dumps(event) for event in events), encoding="utf-8")
            card = Path(directory) / "card.json"
            card.write_text('{"memory_seeded": true}', encoding="utf-8")
            args = argparse.Namespace(case="project-memory-recall", trials=1, judge_model=None,
                                      model=None, replay=None, codex_events=recording,
                                      native_version="codex test", label=None, image=None, harness_card=card)
            report = run_case(args, self.cases[args.case])
            self.assertEqual(report["counts"]["pass"], 1)
            comparison = compare_reports(report, report)
            self.assertTrue(comparison["declared_conditions_match"])
            self.assertEqual(comparison["candidate"]["harness_card"]["declared"], {"memory_seeded": True})
            trial = comparison["candidate"]["trials"][0]
            self.assertEqual(trial["command_calls"], 2)
            self.assertEqual(trial["memory_recall_attempts"], 2)

    def test_compare_requires_same_case_definition_and_mode(self):
        args = argparse.Namespace(case="scout-citations", trials=1, judge_model=None, model=None,
                                  replay=REPLAYS / "scout-citations-good.json", codex_events=None,
                                  native_version=None, label="first", image=None)
        baseline = run_case(args, self.cases[args.case])
        args.label = "second"
        candidate = run_case(args, self.cases[args.case])
        comparison = compare_reports(baseline, candidate)
        self.assertEqual(comparison["candidate"]["counts"], {"pass": 1, "fail": 0, "error": 0})
        for field in ("case_sha256", "runner_sha256", "mode"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                compare_reports(baseline, {**candidate, field: "different"})

    def test_public_cli_replays_and_writes_report_only_once(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.json"
            command = [sys.executable, "-B", "-m", "bench.run", "run", "scout-citations",
                       "--replay", str(REPLAYS / "scout-citations-good.json"), "--output", str(report)]
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            published = report.read_bytes()
            self.assertEqual(json.loads(published)["counts"]["pass"], 1)
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(report.read_bytes(), published)
