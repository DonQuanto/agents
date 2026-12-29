# Filesystem layout

This is the agreed directory contract. Implementation status and migration
work belong in the [implementation plan](implementation-plan.md).

Follow the [XDG Base Directory Specification](https://specifications.freedesktop.org/basedir/latest/)
for directory purposes and environment-variable handling.

| Location | Default | Contents |
| --- | --- | --- |
| `$XDG_CONFIG_HOME/agents` | `~/.config/agents` | Personal policies, skills, and preferences |
| `$XDG_DATA_HOME/agents` | `~/.local/share/agents` | Durable memory |
| `$XDG_STATE_HOME/agents` | `~/.local/state/agents` | Human-created agent sessions, resumable task state, and logs |
| `$XDG_CACHE_HOME/agents` | `~/.cache/agents` | Disposable sub-agent working memory and regenerable caches |

Use defaults for unset, empty, or relative XDG values. Use a real
configuration directory for personal policies and preferences.

Place Executive in a skill directory recognized by the harness. The skill
resolves its bundled roles, domains, and scripts from its own directory.
Keep user data in the XDG directories listed above.

## Skill preferences

A skill that supports personalization declares its optional preference file
in `SKILL.md`. Name the file after the skill's frontmatter `name` and put it
under `$XDG_CONFIG_HOME/agents/skill-preferences/`. For example,
`go-development` reads `~/.config/agents/skill-preferences/go-development.md`
when the default config root applies. Skills use their bundled defaults
when the file is absent.

Store cross-project choices here. Apply them where the current request
and the project's conventions leave room. Keep project conventions with
the project and one-off instructions in the current task.

When a user explicitly states a standing preference, save it within the
applicable write permissions. If repeated corrections suggest a preference,
propose the exact wording and wait for confirmation. When saving, preserve
unrelated entries and any conditions the user gave, and report the file
updated.

## Memory

Keep durable global and project knowledge in data and resumable
human-created agent context in state. Delegated sub-agents, including
child orchestrators, use cache for disposable notes and cannot resume.
Parents retain required handoffs outside the worker cache. The harness
cleans worker caches on termination and sweeps orphaned caches after
crashes. These are planned lifecycle rules, not implemented cleanup.
See the [memory principles](context-and-memory.md) for ownership and retention.

Local project notes live in `$XDG_DATA_HOME/agents/memory/projects.sqlite3`
(default `~/.local/share/agents/memory/projects.sqlite3`). From a Git
checkout, use `scripts/project-memory save NOTE --source REFERENCE` and
`scripts/project-memory recall QUERY`. Recall returns up to five matching
notes as JSON. Each resolved checkout path has its own notes, including
separate worktrees. Moving a checkout changes its lookup key.
