# Software design

Use for designing or changing software interfaces, behavior, and system
boundaries. Establish the intended behavior, affected consumers, and
compatibility requirements before choosing an implementation.

## Capabilities

- Use architecture-review for decisions about boundaries, dependencies,
  or migration.
- Check the available skills for language guidance relevant to the code
  involved in the task. Load a skill when its description matches both
  the language and the work.
- Consult the repository's existing contracts, tests, and design decisions.
  Use its documented tools to inspect or validate the relevant artifacts.
- Ask Scout to trace current behavior and consumers. Ask Coder to produce
  a scoped change against an agreed contract. Ask Reviewer to check
  compatibility, failure behavior, and verification gaps.

## Design artifacts

- Capture a small behavior decision as acceptance criteria in the brief.
- Draft or update an OpenAPI document when HTTP consumers need a shared,
  machine-readable contract. Follow the project's existing contract format.
- Draft a design note when a structural choice needs alternatives and
  rationale. Add a migration plan when rollout, compatibility, or rollback
  needs explicit sequencing.

Use the project's canonical templates and locations. Bring unresolved
product or compatibility decisions to the user through the orchestrator.
