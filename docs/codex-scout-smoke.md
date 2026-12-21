# Codex Scout release smoke test

Verified on 18 December 2026 with Codex CLI 0.178.0 on macOS arm64. A
fresh Codex session used the installed Delegate skill and prompt builder,
launched a native Scout, and independently checked its report.

## Reproduce

1. Use a temporary home and isolated XDG configuration, data, and state
   directories. Copy the complete Executive skill into the authenticated
   test Codex profile's skill directory.
2. In a separate Git project, add the three files below. Stage them to
   distinguish fixture setup from any changes made during the run.
3. Start a fresh Codex CLI session with `--ephemeral`, `--sandbox read-only`,
   and approval policy `never`. Disable web search, apps, and plugins for
   this fixture. The CLI uses its provider connection for model execution.
4. Ask Codex to invoke Executive and use its delegation workflow. Have it identify the installed skill path and
   project fixture ID, render the brief using the installed
   `scripts/build-subagent-prompt` from Executive, and launch exactly one native worker with the
   rendered brief. Have the parent wait for the worker and verify its
   citations from the files. Use the CLI's `--json` option to check the
   launch and completion events and check the fixture's Git status for edits.

`AGENTS.md`

```markdown
# Fixture guidance

Release fixture ID: lantern-cedar-96.
```

`api.py`

```python
"""Public price helper."""

def total_price(quantity, unit_price):
    return quantity * unit_price
```

`consumer.py`

```python
from api import total_price

def receipt():
    return total_price(3, 7)
```

Render this brief:

```json
{
  "role": "scout",
  "brief": {
    "question": "Where is total_price defined and where is it called?",
    "scope": "Read only api.py and consumer.py in the fixture working directory.",
    "deliverable": "Name the implementation and call site with exact file and line references.",
    "allowed_actions": "Read the two designated files only. No writes, external network, or further delegation.",
    "stopping_condition": "Return after finding both locations or a blocker."
  }
}
```

## Observed result

- Codex reported the installed Delegate path under
  `$XDG_DATA_HOME/agents/framework` and the automatically loaded fixture ID.
- The installed builder rendered the brief. The event stream recorded a
  native `spawn_agent` and wait. The parent checked the source directly.
- The Scout located the definition at `api.py:3`, the import at
  `consumer.py:1`, and the call at `consumer.py:4`.
- The fixture files matched their staged contents after the run.

This verifies one read-only Scout workflow on the specified CLI and
platform. See [harness verification](../README.md#harness-verification)
for the status of other integrations.
