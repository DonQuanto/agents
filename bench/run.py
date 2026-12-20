"""Run one versioned benchmark case or compare two recorded runs."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import sys
import time

from .evidence import codex_trial, decode_json, digest, read_context, read_json, read_record
from .model import ModelError, ModelRefusal, OpenAIModel
from .sandbox import DockerSandbox, SandboxError
from .scoring import answer_schema, check, grade


ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "bench/cases.json"
REPORT_VERSION = 1
RUNNER_FILES = ("evidence.py", "model.py", "run.py", "sandbox.py", "scoring.py")


def json_text(value):
    return value if isinstance(value, str) else json.dumps(value, allow_nan=False)


def case_fingerprint(case):
    return digest(json.dumps(case, sort_keys=True).encode("utf-8"))


def runner_fingerprint():
    checksums = {name: digest((ROOT / "bench" / name).read_bytes()) for name in RUNNER_FILES}
    return digest(json.dumps(checksums, sort_keys=True).encode("utf-8"))


def live_answer(model, case, context):
    instructions = "Complete the benchmark task and produce the requested structured result."
    if context:
        instructions += "\n\nFramework context for this run:\n\n" + context
    task = case["task"]
    if "fixture" in case:
        task += "\n\nFixture files:\n" + json.dumps(case["fixture"])
    response = model.respond(instructions, task, schema=answer_schema(case))
    return {"answer": response.text, "model": response.model, "usage": response.usage}


def replay_trials(data):
    records = decode_json(data.decode("utf-8"))
    if isinstance(records, dict):
        records = [records]
    if not isinstance(records, list) or not records:
        raise ValueError("Replay needs one trial object or a nonempty list of trials")
    for record in records:
        if not isinstance(record, dict) or "answer" not in record or not set(record) <= {"answer", "judge"}:
            raise ValueError("Each replay trial needs answer and may include judge")
    return records


def trial_status(checks):
    if any(check["status"] == "error" for check in checks):
        return "error"
    if any(check["status"] == "fail" for check in checks):
        return "fail"
    return "pass"


def run_trial(case, context, *, model=None, record=None, sandbox=None, judge=None, native=False):
    start = time.monotonic()
    try:
        if model is not None:
            record = live_answer(model, case, context)
        answer = json_text(record["answer"])
        checks, readability = grade(
            case, answer, sandbox=sandbox, judge=judge, recorded_judge=record.get("judge"),
            trace=record if native else None,
        )
    except ModelRefusal as error:
        return {
            "status": "fail", "checks": [check("model-refusal", "fail", str(error))],
            "elapsed_ms": round((time.monotonic() - start) * 1000),
        }
    except ModelError as error:
        return {
            "status": "error", "checks": [], "detail": str(error),
            "elapsed_ms": round((time.monotonic() - start) * 1000),
        }

    result = {
        "status": trial_status(checks),
        "checks": checks,
        "readability": readability,
        "elapsed_ms": round((time.monotonic() - start) * 1000),
        "answer_sha256": digest(answer.encode("utf-8", errors="surrogatepass")),
    }
    for field in ("model", "usage", "trace_digest", "spawn_calls", "worker_count", "workers_waited",
                  "command_calls", "memory_recall_attempts"):
        if field in record:
            result[field] = record[field]
    return result


def run_case(args, case):
    if args.trials < 1:
        raise ValueError("--trials must be positive")
    is_python = case["kind"] == "python"
    if args.judge_model and (not args.model or not is_python):
        raise ValueError("--judge-model requires a live Python generation case")
    if args.trials != 1 and not args.model:
        raise ValueError("Use --trials for live runs or pass multiple replay records")
    card_path = getattr(args, "harness_card", None)
    declared = read_json(card_path) if card_path else {}
    if not isinstance(declared, dict):
        raise ValueError("Harness card must be a JSON object")

    source_digest = None
    model = None
    context = ""
    fingerprints = {}
    if args.model:
        mode = "model"
        model = OpenAIModel(args.model)
        context, fingerprints = read_context(args.context_root, case["context"])
        records = [None] * args.trials
    elif args.replay:
        mode = "replay"
        data = read_record(args.replay)
        records = replay_trials(data)
        source_digest = digest(data)
    else:
        mode = "codex-events"
        if "native_task" not in case:
            raise ValueError("This case does not accept native Codex evidence")
        records = [codex_trial(args.codex_events)]
        source_digest = records[0]["trace_digest"]

    sandbox = DockerSandbox(image=args.image) if is_python else None
    judge = OpenAIModel(args.judge_model) if args.judge_model else None
    image_id = None
    try:
        if sandbox is not None:
            image_id = sandbox.image_id()
    except SandboxError as error:
        trials = [{"status": "error", "checks": [], "detail": str(error)} for record in records]
    else:
        trials = [
            run_trial(case, context, model=model, record=record, sandbox=sandbox, judge=judge,
                      native=mode == "codex-events")
            for record in records
        ]
    settings = {
        "model": args.model,
        "judge_model": args.judge_model,
        "image": args.image if is_python else None,
        "image_id": image_id,
        "native_version": args.native_version if mode == "codex-events" else None,
        "reported_models": sorted({trial["model"] for trial in trials if trial.get("model")}),
        "reported_judge_models": sorted({trial["readability"]["model"] for trial in trials
                                         if trial.get("readability", {}).get("model")}),
    }
    return {
        "schema": REPORT_VERSION,
        "case": args.case,
        "case_sha256": case_fingerprint(case),
        "runner_sha256": runner_fingerprint(),
        "label": args.label,
        "mode": mode,
        "settings": settings,
        "harness_card": {"declared": declared, "observed": {
            "mode": mode, "settings": settings, "context_sha256": fingerprints,
        }},
        "context_sha256": fingerprints,
        "evidence_sha256": source_digest,
        "trials": trials,
        "counts": count_trials(trials),
        "judge_errors": count_judge_errors(trials),
    }


def count_trials(trials):
    counts = Counter(trial["status"] for trial in trials)
    return {outcome: counts[outcome] for outcome in ("pass", "fail", "error")}


def count_judge_errors(trials):
    return sum(trial.get("readability", {}).get("status") == "error" for trial in trials)


def compare_reports(baseline, candidate):
    for report in (baseline, candidate):
        if not isinstance(report, dict) or report.get("schema") != REPORT_VERSION:
            raise ValueError("Expected benchmark reports of the current schema")
    for field in ("case", "case_sha256", "runner_sha256", "mode"):
        if baseline[field] != candidate[field]:
            raise ValueError(f"Reports must agree on {field}")

    def summarize(report):
        return {
            "label": report["label"],
            "counts": count_trials(report["trials"]),
            "judge_errors": count_judge_errors(report["trials"]),
            "settings": report["settings"],
            "harness_card": report.get("harness_card"),
            "context_sha256": report["context_sha256"],
            "trials": [{field: trial[field] for field in (
                "status", "checks", "detail", "elapsed_ms", "model", "readability", "usage",
                "command_calls", "memory_recall_attempts"
            )
                        if field in trial} for trial in report["trials"]],
        }

    return {
        "case": baseline["case"],
        "mode": baseline["mode"],
        "settings_match": baseline["settings"] == candidate["settings"],
        "declared_conditions_match": (
            baseline["harness_card"]["declared"] == candidate["harness_card"]["declared"]
            if baseline.get("harness_card") and candidate.get("harness_card") else None
        ),
        "baseline": summarize(baseline),
        "candidate": summarize(candidate),
    }


def prepare_native(case, destination):
    if "native_task" not in case:
        raise ValueError("This case does not have a native Codex fixture")
    for name in case["fixture"]:
        if name != Path(name).name or name in {"", ".", "..", "TASK.md"}:
            raise ValueError(f"Invalid native fixture filename: {name}")
    destination.mkdir()
    for name, content in case["fixture"].items():
        (destination / name).write_text(content, encoding="utf-8")
    (destination / "TASK.md").write_text(case["native_task"] + "\n", encoding="utf-8")


def write_report(report, output=None):
    payload = json.dumps(report, indent=2, allow_nan=False) + "\n"
    if output is None:
        print(payload, end="")
    else:
        with output.open("x", encoding="utf-8") as stream:
            stream.write(payload)


def build_parser(case_names):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="List available benchmark cases")

    run = commands.add_parser("run", help="Grade a live or recorded trial")
    run.add_argument("case", choices=case_names)
    source = run.add_mutually_exclusive_group(required=True)
    source.add_argument("--model", help="Run the case using the OpenAI Responses API")
    source.add_argument("--replay", type=Path, help="Grade one or more recorded answers from JSON")
    source.add_argument("--codex-events", type=Path, help="Grade a native `codex exec --json` recording")
    run.add_argument("--judge-model", help="Use a separate rubric call for Python readability")
    run.add_argument("--context-root", type=Path, default=ROOT, help="Read context files from this checkout")
    run.add_argument("--native-version", help="Version of the harness that recorded native events")
    run.add_argument("--harness-card", type=Path, help="JSON file describing declared run conditions")
    run.add_argument("--image", default="python:3.12-slim", help="Local Python Docker image for code execution")
    run.add_argument("--trials", type=int, default=1, help="Number of independent live trials")
    run.add_argument("--label", default="unlabeled", help="Name for the revision or experiment")
    run.add_argument("--output", type=Path, help="Write the JSON report to a new file")

    prepare = commands.add_parser("prepare-native", help="Create a clean Codex task fixture")
    prepare.add_argument("case", choices=case_names)
    prepare.add_argument("directory", type=Path)

    compare = commands.add_parser("compare", help="Compare reports for the same case and evidence mode")
    compare.add_argument("baseline", type=Path)
    compare.add_argument("candidate", type=Path)
    return parser


def main():
    try:
        cases = read_json(CASES)
        args = build_parser(cases).parse_args()
        if args.command == "list":
            for name, case in cases.items():
                print(f"{name}\t{case['description']}")
        elif args.command == "prepare-native":
            prepare_native(cases[args.case], args.directory)
        elif args.command == "compare":
            write_report(compare_reports(read_json(args.baseline), read_json(args.candidate)))
        else:
            if args.output is not None and os.path.lexists(args.output):
                raise ValueError(f"Report already exists: {args.output}")
            report = run_case(args, cases[args.case])
            write_report(report, args.output)
            if report["counts"]["error"] or report["judge_errors"]:
                return 2
            if report["counts"]["fail"]:
                return 1
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Benchmark: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
