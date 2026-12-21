# Shared agent context library

## Purpose and scope

This project supplies shared instructions and local tooling for Codex,
Claude Code, and Pi. Harnesses own model execution, tools, permissions,
and worker launching. The framework supplies roles, domain profiles,
orchestration skills, validated worker briefs, installation, and skill sync.

Build a reusable context library with verified harness integrations. A
standalone harness can consume the library. Software development is the
first domain, this repository is the first working project, and Codex is
the first integration with verified delegation. Use benchmarks to check
which context and workflows improve results on each harness.

v0.2.0 shipped the evaluation framework. v0.3.0 added local project notes.

## Canonical documentation

- [README](README.md): setup, commands, layout, and harness verification.
- [Context and memory principles](docs/context-and-memory.md): philosophy,
  ownership, and agent lifecycle.
- [Filesystem layout](docs/filesystem-layout.md): the XDG directory contract.
- [Implementation plan](docs/implementation-plan.md): implementation gaps,
  work details, and unresolved decisions.
- [Benchmarking](docs/benchmarking.md): evaluation boundaries, cases, and runs.
- [To-do list](todo.md): release checklist and future work index.

Keep enduring decisions in design documents and execution details in the
plan and to-do list. Update canonical documents rather than duplicating
their contents here. Read the documents relevant to the assigned change.

## Configuration and project boundaries

Read applicable user policies under `$XDG_CONFIG_HOME/agents/policies`,
defaulting to `~/.config/agents/policies`. Ignore relative XDG values and
use defaults. Personal policies and custom skills stay outside this checkout.

Executive is a standalone skill under `skills/executive/`. Its bundled
scripts resolve built-in context from that directory. Use scripting
languages and the Python standard library for current tools.

## Development workflow

Run the test suite from the checkout:

```sh
python3 -B -m unittest discover -s tests -v
```

For a live smoke test, copy the whole Executive directory to an isolated
harness profile. Keep repository guidance in this file.

Memory and cleanup are currently design commitments. Human-created agents
will resume from state; all delegated workers, including child orchestrators,
will be ephemeral and use cache. Do not claim these mechanisms are implemented.

## Project notes

When working on a recurring problem, use `skills/executive/scripts/project-memory recall QUERY`
from the checkout to look for earlier findings. Verify any recalled claim
against its source. Save reusable findings with
`skills/executive/scripts/project-memory save NOTE --source REFERENCE`. Keep notes free of
secrets. These local notes persist across sessions and are scoped to the
resolved Git checkout path.
