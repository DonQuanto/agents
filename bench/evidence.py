"""Read recorded benchmark inputs and public Codex event evidence."""

import hashlib
import json
from pathlib import Path


MAX_RECORD_BYTES = 4 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate JSON object key")
    return fields


def invalid_constant(value):
    raise ValueError(f"Unsupported JSON constant: {value}")


def decode_json(text):
    return json.loads(text, object_pairs_hook=unique_fields, parse_constant=invalid_constant)


def read_record(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_RECORD_BYTES + 1)
    if len(data) > MAX_RECORD_BYTES:
        raise ValueError(f"Record exceeds {MAX_RECORD_BYTES} bytes: {path}")
    return data


def read_json(path):
    return decode_json(read_record(path).decode("utf-8"))


def codex_trial(path):
    data = read_record(path)
    events = [decode_json(line) for line in data.decode("utf-8").splitlines() if line.strip()]
    if any(not isinstance(event, dict) for event in events):
        raise ValueError("Codex events must be JSON objects")
    starts = [index for index, event in enumerate(events) if event.get("type") == "turn.started"]
    ends = [index for index, event in enumerate(events) if event.get("type") == "turn.completed"]
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0] or any(
        event.get("type") in {"turn.failed", "error"} for event in events
    ):
        raise ValueError("Expected one successful Codex turn")

    items = [event.get("item") for event in events[starts[0] + 1:ends[0]]
             if event.get("type") == "item.completed"]
    if any(not isinstance(item, dict) for item in items):
        raise ValueError("Codex completed items must be JSON objects")
    messages = [item.get("text") for item in items if item.get("type") == "agent_message"]
    if not messages or not isinstance(messages[-1], str):
        raise ValueError("Missing final Codex agent message")

    workers = set()
    waited = set()
    spawn_calls = 0
    saw_worker_completion = False
    for item in items:
        if item.get("type") == "sub_agent_activity" and item.get("kind") == "completed" and workers:
            saw_worker_completion = True
        if item.get("type") != "collab_tool_call" or item.get("status") != "completed":
            continue
        receivers = item.get("receiver_thread_ids")
        if not isinstance(receivers, list) or any(not isinstance(value, str) for value in receivers):
            raise ValueError("Invalid Codex worker identifiers")
        if item.get("tool") == "spawn_agent":
            spawn_calls += 1
            workers.update(receivers)
        if item.get("tool") == "wait":
            states = item.get("agents_states", {})
            if not isinstance(states, dict):
                raise ValueError("Invalid Codex worker states")
            eligible = workers.intersection(receivers) if receivers else workers
            for worker in eligible:
                state = states.get(worker)
                if isinstance(state, dict) and ("completed" in state or state.get("status") == "completed"):
                    waited.add(worker)
            # Codex 0.178 can emit a separate completion event without a worker identifier.
            if saw_worker_completion and spawn_calls == len(workers) == 1:
                waited.update(eligible)

    return {
        "answer": messages[-1],
        "usage": events[ends[0]].get("usage"),
        "command_calls": sum(item.get("type") == "command_execution" for item in items),
        "memory_recall_attempts": sum(
            item.get("type") == "command_execution"
            and "project-memory recall" in str(item.get("command", "")) for item in items
        ),
        "trace_digest": digest(data),
        "spawn_calls": spawn_calls,
        "worker_count": len(workers),
        "workers_waited": len(waited),
    }


def read_context(root, paths):
    root = root.resolve()
    content = []
    fingerprints = {}
    for relative in paths:
        path = (root / relative).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f"Missing context file inside {root}: {relative}")
        data = read_record(path)
        content.append(f"## {Path(relative).as_posix()}\n\n{data.decode('utf-8')}")
        fingerprints[relative] = digest(data)
    return "\n\n".join(content), fingerprints
