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

Status: principles agreed; storage, context assembly, and lifecycle cleanup
are not implemented. This remains future work beyond v0.1.0.

The agreed lifecycle supports resumability only for human-created agents.
All delegated sub-agents, including child orchestrators, are ephemeral.
Their working notes use cache; human-created session memory uses state.

Implementation must provide:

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

Resolve session and worker identifiers, liveness tracking, paths within
state and cache, storage formats, and concurrent access. Project identity
across repositories and worktrees and project termination remain open.
Sub-agent resumability is excluded from this implementation scope.

Evaluate native harness memory against these rules, including the
backed-up Claude memory instructions. Native persistence must not silently
introduce worker resumability or change framework retention rules. Align
role and launch guidance with the lifecycle when implementing integration.
