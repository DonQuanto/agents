---
name: terraform-iac
description: Implement or review Terraform and OpenTofu configuration, modules, state-aware refactors, and plans. Use when the task changes or evaluates infrastructure as code.
---

# Terraform and OpenTofu

Find the root module and its callers. Read the repository's pinned CLI
and provider versions, lock file, variable inputs, and deployment
workflow. Use the CLI the repository expects. Identify the backend,
workspace, and target environment before running anything that accesses
state or cloud APIs.

- Preserve module inputs, outputs, and resource addresses that callers
  or state rely on. Treat renamed resources, module moves, and changed
  instance keys as migrations. Check supported migration mechanisms
  and inspect the plan for unintended replacement.
- Keep changes scoped to the requested behavior. Follow the project's
  module and provider conventions. Keep dependency upgrades separate
  unless the change needs one.
- Run formatting and the project's local checks first. Use the
  repository's plan workflow and intended inputs when authorized to
  access the backend and providers. Inspect creates, updates,
  replacements, and deletes by resource address. Report anything outside
  the intended change.
- Keep state, plan files, and sensitive values out of shared output.
  Running a plan can contact live providers. Applying changes or
  mutating state requires authority for that action and target.

Report the root module and environment, the expected infrastructure
change, what the checks established, and what remains unverified.
For CLI behavior, check the documentation for the project's selected
[Terraform](https://developer.hashicorp.com/terraform/cli/commands/plan)
or [OpenTofu](https://opentofu.org/docs/cli/commands/plan/) version.

## Personal preferences

When this skill applies, read `$XDG_CONFIG_HOME/agents/skill-preferences/terraform-iac.md`
if it exists. Use `~/.config` as the config root if `XDG_CONFIG_HOME` is
unset, empty, or relative. If the file is absent, use this skill's defaults.

Apply preferences to decisions the task and project leave open, such as
file grouping or root layout for new environments. Follow the user's request and the project's established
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
