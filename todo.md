# Agent tooling to-do

## v0.2.0 evaluation framework

Scope: repeatable tests for the framework, starting with software development
fixtures. See the [benchmark guide](docs/benchmarking.md) for the run contract
and evidence. Keep the domain workflow and native product harness as later work.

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

- [ ] Prototype a custom harness that runs Codex CLI and Claude Code
  through a common `run_agent(backend, brief, context)` interface.
  Reuse the shared roles, domain profiles, and prompt builder. Keep
  task state, approvals, and scratch notes in the outer harness, and
  let each CLI manage its own agent loop during a run. Start with a
  read-only Scout brief and compare the results from both backends.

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
