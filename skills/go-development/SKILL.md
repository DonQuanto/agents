---
name: go-development
description: Implement, refactor, or review Go code when package boundaries, APIs, errors, concurrency, or tests affect the change.
---

# Go development

Identify the affected package and its callers. Check `go.mod`, any
`go.work` in use, and the project's CI commands for toolchain and test
requirements. Follow established package and API conventions and use
compatible language and library features.

Read [design decisions](references/design-decisions.md) when choosing
package boundaries, interfaces, error contracts, or goroutine lifetimes.
For a localized fix, trace the behavior through its callers and keep
the change within that path.

Format changed Go files and run the affected package tests. Use the
project's broader checks when shared APIs, generated code, build tags,
or concurrency are involved. For a regression test, exercise the
behavior a caller depends on. For a review, cite the affected path,
describe when it fails, and report what the available checks verified.

## Personal preferences

When this skill applies, read `$XDG_CONFIG_HOME/agents/skill-preferences/go-development.md`
if it exists. Use `~/.config` as the config root if `XDG_CONFIG_HOME` is
unset, empty, or relative. If the file is absent, use this skill's defaults.

Apply preferences to decisions the task and project leave open, such as
test library choices for new packages or how to group files. Follow the user's request and the project's established
requirements. Preferences grant no additional permissions.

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
