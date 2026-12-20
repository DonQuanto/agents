# Filesystem layout

This is the agreed directory contract. Implementation status and migration
work belong in the [implementation plan](implementation-plan.md).

Follow the [XDG Base Directory Specification](https://specifications.freedesktop.org/basedir/latest/)
for directory purposes and environment-variable handling.

| Location | Default | Contents |
| --- | --- | --- |
| `$XDG_CONFIG_HOME/agents` | `~/.config/agents` | Personal policies, skills, and preferences |
| `$XDG_DATA_HOME/agents` | `~/.local/share/agents` | Installed framework assets and durable memory, stored separately |
| `$XDG_STATE_HOME/agents` | `~/.local/state/agents` | Human-created agent sessions, resumable task state, and logs |
| `$XDG_CACHE_HOME/agents` | `~/.cache/agents` | Disposable sub-agent working memory and regenerable caches |
| `$HOME/.local/bin` | `~/.local/bin` | The `agents` launcher |

Use defaults for unset, empty, or invalid relative XDG paths. This contract
defines no XDG variable for the executable directory.

The configuration directory is a real directory. Do not link it to the
checkout or add a `framework` symlink inside it. These are project design
decisions.

Framework assets always live under `$XDG_DATA_HOME/agents/framework`.
There is no separate path configuration. Personal policies live under
`policies/`; personal skills live under `skills/<name>/SKILL.md`.
Delegate and Executive ship with the framework. Harness discovery links
expose both skill collections; duplicate names are errors. Claude needs
individual links, while Codex and Pi use separate collection links.

The `agents` launcher dispatches subcommands from the installed
`framework/bin` directory. The installed framework's `install.json`
records its directory and the public launcher's directory.
`agents sync-skills` and the installer share the same discovery code.
It records only links it creates in
`$XDG_STATE_HOME/agents/skill-links.json`. Existing matching links remain
unowned. Cleanup removes a recorded link only while its target still
matches the ownership record. User replacements and unrelated paths are
preserved. `--dry-run` previews changes without writing files.

A development checkout can stay outside these directories. Rerun
`install.sh` to deploy changes into the data directory. Tools and discovery
links use the installed assets. The installer replaces the managed
framework directory on upgrade, including local edits and added files.
Keep personal configuration, customizations, memory, and execution
state outside that directory so they survive upgrades.

Keep durable global and project knowledge in data and resumable
human-created agent context in state. Delegated sub-agents, including
child orchestrators, use cache for disposable notes and cannot resume.
Parents retain required handoffs outside the worker cache. The harness
cleans worker caches on termination and sweeps orphaned caches after
crashes. These are planned lifecycle rules, not implemented cleanup.
See the [memory principles](context-and-memory.md) for ownership and retention.

Local project notes live in `$XDG_DATA_HOME/agents/memory/projects.sqlite3`
(default `~/.local/share/agents/memory/projects.sqlite3`). From a Git
checkout, use `agents project-memory save NOTE --source REFERENCE` and
`agents project-memory recall QUERY`. Recall returns up to five matching
notes as JSON. Each resolved checkout path has its own notes, including
separate worktrees. Moving a checkout changes its lookup key.
