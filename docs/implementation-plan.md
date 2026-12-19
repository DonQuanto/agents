# Implementation plan

This document tracks implementation gaps and decisions still needed.
The [to-do list](../todo.md) indexes the work. Enduring design belongs in
[context and memory principles](context-and-memory.md) and the
[filesystem layout](filesystem-layout.md).

## Personal configuration and XDG migration

Status: personal configuration migrated on 2026-12-18. The real XDG
configuration directory holds policies and nine personal skills. Delegate
and Executive remain in the framework; the domain profiles are unchanged.
Framework assets are deployed to `$XDG_DATA_HOME/agents/framework`.
Startup guidance, the builder, and skill discovery use that fixed XDG
location. Framework-path configuration has been removed. Development uses
repeat installation. The installer replaces the owned framework directory
as a unit. Personal customizations belong outside it.
Existing personal startup files are preserved.

Isolated tests cover fresh installation, repeat runs, conflict handling,
XDG resolution, installed updates, checkout independence, and preservation
of personal files. The local
migration verified policy and skill file hashes. Harness path resolution
is verified. The [Codex Scout smoke](codex-scout-smoke.md) verifies live
discovery and one native read-only worker after migration.

Remaining work:

- Define personal role and domain customization and discovery.
- Verify live discovery and delegation in Claude Code and Pi as needed.

Skill synchronization is implemented in Python with the standard library.
The installer shares the code behind `agents sync-skills`. Tests
cover owned-link cleanup, target moves, conflicts, preservation, and dry
runs. Pre-existing links remain unowned and are not automatically cleaned
up. Migration to a compiled language and binary distribution are deferred
until the tooling is ready to ship.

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
