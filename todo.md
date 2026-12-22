# Agent tooling roadmap

See [CHANGELOG.md](CHANGELOG.md) for published releases.

## Future work

- [ ] Add opt-in lifecycle hooks through harness adapters. Start with a
  read-only project-memory hook. Compare empty memory, agent-initiated
  recall with a seeded note, and hook-assisted recall with the same note.
  Record retrieval, answer quality, and token cost.

- [ ] Verify the same read-only Scout workflow in Codex and Claude Code.
  Reuse the shared role, domain context, and prompt builder. Compare the
  handoff and findings with the same benchmark. Keep any adapter thin
  enough for a standalone harness to consume the library independently.

- [ ] Implement shared memory handling for global, project, and agent scopes.
  Follow the [memory principles](docs/context-and-memory.md) and resolve the
  remaining decisions in the [implementation plan](docs/implementation-plan.md#memory-integration).
- [ ] Add state-backed session memory and resumability for human-created agents.
- [ ] Add isolated cache workspaces for ephemeral sub-agents, including child
  orchestrators. Retries create new workers; sub-agent resumability is excluded.
- [ ] Retain required worker handoffs in the parent before normal cleanup.
- [ ] Implement harness-owned worker cache cleanup on completion, failure,
  and cancellation, with crash recovery that removes orphans and preserves
  active workers.
- [ ] Verify parent resume, fresh-worker retries, handoff retention, cache
  loss, termination cleanup, and orphan recovery.
