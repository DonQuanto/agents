# Implementation plan

This document tracks implementation gaps and decisions still needed.
The [to-do list](../todo.md) indexes the work. Enduring design belongs in
[context and memory principles](context-and-memory.md) and the
[filesystem layout](filesystem-layout.md).

## Personal configuration and XDG migration

Personal policies and optional roles and domains are user configuration.
Executive is distributed as a complete skill directory. See the
[filesystem layout](filesystem-layout.md) for private data locations and
the [README](../README.md#use-executive) for the skill setup.

## Memory integration

Use these criteria to evaluate a harness's native memory and lifecycle
behavior. The skill library can document supported behavior, pass context
in worker briefs, and verify handoffs.

The agreed lifecycle supports resumability only for human-created agents.
All delegated sub-agents, including child orchestrators, are ephemeral.
Their working notes use cache; human-created session memory uses state.

Evaluate whether the harness provides:

- Persistent session identity, memory storage, and recall for human-created
  agents under the XDG state directory.
- An isolated cache workspace for each sub-agent assignment. Retries and
  continuations launch new workers with new briefs.
- Parent-owned handoffs that retain required findings and unfinished work
  before normal worker cleanup, subject to user policies.
- Harness-owned cleanup on completion, failure, and cancellation, plus
  recovery sweeps for orphaned caches after crashes. Sweeps must preserve
  active workers and must not depend on a worker's final action.
- Verification of parent resume, fresh-worker retries, retained handoffs,
  cache loss, termination cleanup, and orphan detection.

Record how each harness identifies sessions, workers, and projects,
including separate worktrees. Check which state survives a restart or
termination. Use those results to document which workflows a skill can
rely on and where a handoff needs explicit context.
