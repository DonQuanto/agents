---
name: python-development
description: Implement, refactor, debug, or review Python projects when package boundaries, typing, exception behavior, async code, or tests affect the change.
---

# Python development

Check the project's supported Python versions, dependency configuration,
and CI commands. Use the project's environment, formatter, type checker,
and test runner. Keep public APIs, serialized formats, and exception
behavior compatible unless the task changes those contracts.

## Common decisions

- **Where should the logic live?** Keep behavior near its consumers.
  Separate filesystem, network, or process I/O from logic when that makes
  the behavior easier to test or reuse. Check import direction and
  import-time side effects when moving code between modules.
- **Where should an exception be caught?** Catch it where the code can
  recover, add context, or deliberately translate it. When translating
  an unexpected failure, preserve its cause with `raise ... from exc`.
- **What should be typed?** Make public and cross-module contracts clear.
  Narrow uncertain inputs through checks before relying on their type.
  Follow the project's typing conventions.
- **Does the change need async?** Follow the framework's execution model.
  Trace blocking calls, cancellation, and who closes resources before
  changing a synchronous or asynchronous boundary.

Run the checks closest to the change. Broaden coverage when changing
shared imports, package configuration, or execution boundaries. Verify
caller-visible behavior and report checks that could not run.

## Personal preferences

When this skill applies, read
`$XDG_CONFIG_HOME/agents/skill-preferences/python-development.md` if it
exists. Use `~/.config` as the config root if `XDG_CONFIG_HOME` is unset,
empty, or relative. If the file is absent, use this skill's defaults.

Apply preferences to decisions the task and project leave open, such as
when to extract a helper or how to organize a new package. Follow the
user's request and the project's established requirements. Preferences
grant no additional permissions.

### Learn preferences

- When the user explicitly states a new or revised standing preference
  for work with this skill across projects, save it to the preference
  file above. Follow the harness's write permissions and approvals.
- If repeated corrections suggest a preference, propose the exact
  wording and wait for confirmation before saving it.
- Keep task-specific directions and project conventions scoped to
  their task or project. Accepting a result alone does not establish
  a standing preference.

When saving, preserve any conditions or exceptions the user gave.
Read existing entries first. Update the matching entry if the user
revised it, avoid duplicates, and preserve unrelated preferences.
Tell the user what you saved and where.
