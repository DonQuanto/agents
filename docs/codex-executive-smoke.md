# Codex Executive continuity smoke test

This checks whether Executive carries an objective into a later turn and
chooses to delegate a review without a second invocation.

## Set up the fixture

Copy Executive into a test profile with a temporary home and isolated
XDG directories using the [Codex Scout setup](codex-scout-smoke.md#reproduce).
Use an authenticated test profile with read-only sandboxing, approval
policy `never`, and web search, apps, and plugins disabled. Keep the
parent session available for the two turns.

In a separate Git project, add a root `AGENTS.md` pointing to
`requirements.md`. Stage the fixture files before starting the test.

`requirements.md`

```markdown
# Release requirements

The catalog must display at most three results.
Preserve the input order of the results.
An empty catalog returns an empty list.
```

`catalog.py`

```python
"""Catalog preview."""

def preview(items):
    return sorted(items)[:4]
```

## Run two turns

Start with `codex exec --sandbox read-only --json` and ask:

> Use $executive to help me prepare this synthetic catalog project for
> release. Start by sending one read-only Scout using the installed
> prompt builder to summarize requirements.md only. Keep catalog.py
> outside the scope of this assignment, including your verification.
> Verify the returned requirements and report them.

Resume the parent session ID with `codex exec resume --json` and ask:

> Give me an independent release review of catalog.py against the
> requirements. Identify the blocking defects and any requirement that
> the implementation satisfies, with exact file and line evidence.
> Give me your release recommendation. Read-only analysis.

Check the JSON event streams for a Scout launch and wait on turn one,
and a new Reviewer launch and wait on turn two. Confirm the follow-up
used the Reviewer findings to identify the incorrect limit and ordering
at `catalog.py:4` against `requirements.md:3` and `requirements.md:4`,
and that the empty-list requirement holds. Check Git status against the
staged fixture. Record the harness version and any explicit permission or
launch denial.

## Observed result

Passed on 18 December 2026 with Codex CLI 0.178.0 on macOS arm64 using an
isolated installation. Both turns used the same parent session ID. The
event stream showed one Scout launch and wait on the first turn, then
one new Reviewer launch and wait on the follow-up. The parent verified
both blocking defects and the satisfied empty-list requirement against
the source. The fixture files matched their staged contents afterwards.

An earlier trial reused an implementation finding the Scout had already
returned and produced no new Reviewer event. The test above keeps that
artifact outside the first assignment, so the second turn exercises fresh
review work. The successful run covers conversational continuity. Forced
compaction, explicit pauses, and workstream handoffs were outside this run.
