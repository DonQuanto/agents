# Agent tooling to-do

## v0.2.0 evaluation framework

Scope: repeatable tests for the framework, starting with software development
fixtures. See the [benchmark guide](docs/benchmarking.md) for the run contract
and evidence. Expand domain workflows using evidence from existing harnesses.

- [x] Add a case runner, report comparison, and repeatable replay inputs.
- [x] Grade generated Python against host-owned expectations in a disposable
  sandbox. Record a separate readability rubric score when requested.
- [x] Grade both citations and handoff events from a recorded native Codex
  Scout. Run direct context checks through the model adapter.
- [x] Verify a known passing and failing submission with the Docker oracle
  and grade a fresh native Scout recording.

## v0.1.0 release

Scope: shared instructions, local installation, validated worker
prompts, and one verified Codex delegation workflow.

- [x] Move personal policies and nine skills into a real XDG configuration
  directory. See [migration status and remaining work](docs/implementation-plan.md#personal-configuration-and-xdg-migration).
- [x] Verify isolated installation, repeat runs, and conflict handling.
- [x] Add repeatable prompt-builder validation.
- [x] Record the [verified Codex Scout workflow](docs/codex-scout-smoke.md)
  and harness limitations.
- [x] Verify interrupted [installation and skill sync recovery](README.md#synchronize-skills).
- [x] Establish the Git baseline and add the release packaging workflow.

For each release, review the source tree and run the GitHub preview from
the candidate commit. Verify the downloaded checksum and install the
archive in an isolated environment. Run the [Codex Scout smoke](docs/codex-scout-smoke.md)
from that installation. Tag the verified commit and check the published
archive, checksum, and installed version. See [Release artifacts](README.md#release-artifacts).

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
