# Shared agent framework

At the start of each session, locate the personal configuration directory.
Use `$XDG_CONFIG_HOME/agents` when `XDG_CONFIG_HOME` is an absolute
path. Otherwise use `~/.config/agents`.

Before responding or working on a task, read and follow the user-owned
policy files in `policies/` under that directory. Policies belong to the
user and are not shipped with the framework.

The framework lives at `$XDG_DATA_HOME/agents/framework`, defaulting to
`~/.local/share/agents/framework`. Ignore relative XDG values and use the
defaults. There is no separate framework-path configuration.

Load skills, roles, domain profiles, and harness references when
the assignment requires them. Their instructions do not grant
additional authority beyond applicable policies and approvals.

Framework skills live under `skills/` in the framework directory. Personal
skills live under `skills/` in the configuration directory. Harness
discovery links expose both collections. Report name conflicts rather
than silently overriding a skill.
