---
name: delegate
description: Coordinate work through the shared orchestrator role, optionally with named domain profiles. Use when invoked as $delegate or when the user requests this delegation workflow.
---

# Delegate

## Load the orchestrator and domains

Locate personal configuration at `$XDG_CONFIG_HOME/agents`, defaulting to
`~/.config/agents`. Ignore relative XDG values and use the default. Read
the user's policies under `policies/` there.

Locate the framework at `$XDG_DATA_HOME/agents/framework`, defaulting to
`~/.local/share/agents/framework`. Ignore relative XDG values and use the
default. There is no separate framework-path configuration.
Read `roles/orchestrator.md` from the framework directory.

Accept the task and an optional list of domain names. For example:

```text
$delegate
domains: [software-design, aws-infrastructure]

Help me design an export API and decide how it should run on AWS.
```

When the list is omitted or empty, use the general orchestrator workflow.
Domain names must start with a lowercase letter and contain only lowercase
letters, digits, and hyphens. Use `~/.local/bin/agents domains list` to
discover profiles and `~/.local/bin/agents domains describe NAME` to read
each selected profile.
If a requested profile is unavailable,
tell the user and ask for clarification if the missing guidance materially
affects the task.

Use the requested profiles together. Consult existing project guidance
and canonical artifacts before choosing a new design document, contract,
or template. Resolve missing facts from available sources. Ask the user
when a decision materially affects the work and needs their judgment.

## Load skills as needed

Treat each domain profile as a guide to relevant skills, tools, and
artifacts. Resolve referenced skills from the skills available in
the current harness. Read a guidance skill when it informs the current decision
or worker assignment. Load an action workflow, such as `open-pr` or
`linux-commit`, when that action is part of the user's request. Follow
the workflow's approval steps. A profile or skill reference grants no
additional tool permissions or approval.

## Delegate work

Apply the orchestrator role's delegation criteria. For work you choose
to delegate, use `~/.local/bin/agents roles list` to discover worker roles
and `~/.local/bin/agents roles describe ROLE` for the brief fields. Include the relevant
project context in a self-contained brief. Pass selected profiles in
the builder request's optional top-level `domains` array when the worker
needs their guidance. Set
`allowed_actions` to the actions you can delegate under the shared
approvals policy and the user's specific approvals.

Send a JSON object with `role` and `brief` to
[`scripts/build-subagent-prompt`](scripts/build-subagent-prompt) on standard
input. Resolve that path relative to this skill's directory when running
it from a project checkout. The same builder is available through
`~/.local/bin/agents build-subagent-prompt`. Resolve validation errors
before launching. Use the rendered Markdown as the initial worker
assignment. Start with a self-contained brief and pass parent history
only when the assignment needs it.

For a child orchestrator, set `role` to `orchestrator` and encode its
assigned domain names as a JSON array string in `brief.domains`. Pass
the relevant domain-loading and launch guidance with the assignment.

Use the current harness's documented launch mechanism. In Codex, see
[Codex launch instructions](references/codex.md). In another harness,
use its available worker tools when you can preserve the brief and its
action boundaries. If you cannot verify that, handle the work directly
within the authorized scope or report the limitation.

Collect the worker's result and verify material findings against the
underlying evidence. Handle requests for additional authority through
the orchestrator. If spawning is unavailable or prohibited, handle what
you can directly within the authorized scope.
