# Shared agent framework

One canonical checkout for framework skills, roles, and domains used
across Codex, Claude Code, and Pi. Personal policies and skills live in
the user's XDG configuration directory, outside this checkout.

The framework provides reusable instructions and a validated worker
prompt format. Each harness remains responsible for model execution,
tools, permissions, and worker launching.

## Layout

- `AGENTS.md`: project context and contributor workflow for agents.
- `framework/AGENTS.md`: shared startup instructions.
- `skills/`: Delegate and Executive orchestration workflows.
- `roles/`: Orchestrator, Executive orchestrator, Scout, Coder, and Reviewer.
- `domains/`: software-design and AWS-infrastructure profiles.
- `bin/build-subagent-prompt`: JSON brief validation and Markdown rendering.
- `bin/sync-agent-skills`: harness discovery link synchronization.
- `install.sh`: framework deployment, command entry points, and discovery links.
- `todo.md`: future work.

## Design and planning

- [Project context](AGENTS.md): purpose, scope, and development workflow.
- [Context and memory principles](docs/context-and-memory.md): ownership,
  policies, retention, and recall.
- [Filesystem layout](docs/filesystem-layout.md): the agreed XDG directory contract.
- [Implementation plan](docs/implementation-plan.md): migration work,
  implementation gaps, and unresolved decisions.

Keep harness-specific launch mechanics in skill references rather than
shared role or domain instructions.

## Install

Requires Bash and Python 3.9 or later.
The current setup has been checked on macOS.

From the development checkout, run:

```sh
./install.sh
```

The installer copies framework assets into `$XDG_DATA_HOME/agents/framework`,
defaulting to `~/.local/share/agents/framework`. Tools always use this XDG
location; there is no `config.json` or separate framework-path setting.
Relative XDG values use the defaults.

During development, rerun `./install.sh` after changes. Installed tools
and harness links use the deployed copy and do not depend on the checkout.
The installer updates framework files and removes obsolete assets. Its
`.install-manifest.json` records installed file hashes; modified or
untracked files in the installed framework stop updates and are preserved.

Personal policies belong in `policies/` and personal skills in
`skills/<name>/SKILL.md` under that configuration directory. They are not
shipped by the framework. Run `sync-agent-skills` after adding, moving,
or removing skills. Skill name conflicts stop synchronization.

The personal configuration directory is a real directory at
`$XDG_CONFIG_HOME/agents`, defaulting to `~/.config/agents`. Installation
preserves personal configuration, memory, and execution state.

The installer creates these discovery links:

| Location | Target |
| --- | --- |
| `~/.codex/AGENTS.md` | Installed `framework/AGENTS.md` |
| `~/.claude/CLAUDE.md` | Installed `framework/AGENTS.md` |
| `~/.pi/agent/AGENTS.md` | Installed `framework/AGENTS.md` |
| `~/.codex/skills/framework` | Framework `skills/` |
| `~/.pi/agent/skills/framework` | Framework `skills/` |
| `~/.codex/skills/personal` | Personal configuration `skills/` |
| `~/.pi/agent/skills/personal` | Personal configuration `skills/` |
| `~/.claude/skills/<skill-name>` | Each framework or personal skill directory |

It also links `build-subagent-prompt` and `sync-agent-skills` from
`~/.local/bin` to the installed commands. Python 3 must be available on PATH. These tools currently
target macOS and Linux; binary distribution is deferred until the tooling
is ready to ship.

Claude Code requires individual links in the tested setup. A discovery
test with Claude Code 2.1.345 on 2026-12-17 found none of the 11 shared
skills through a `skills/personal` collection link. Claude's `synced/`
directory remains application-managed.

Matching links are accepted on repeat runs. Conflicting command entry
points or skill discovery paths stop installation before deployment.
Framework files are staged before replacement. The full installation,
including discovery updates, is not transactional.

After an interrupted install, rerun `./install.sh` from the intended
checkout. If interruption left `framework` missing, a rerun installs
a fresh copy. Inspect any leftover `.framework-old-*` or
`.framework-stage-*` siblings before manually clearing them.

Existing startup files and links are preserved and reported, including
personal Codex or Claude instructions. The installer also refuses the old
configuration-directory symlink; migration must preserve personal files
and update discovery before removing that link.

## Synchronize skills

Preview changes, then apply them:

```sh
sync-agent-skills --dry-run
sync-agent-skills
```

The installer calls the same command. It discovers framework and personal
skills from the XDG locations, creates individual Claude links,
and checks the Codex and Pi collection links. It runs on demand; there is
no background watcher.

Only links created by this tool are recorded in
`$XDG_STATE_HOME/agents/skill-links.json`, defaulting to
`~/.local/state/agents/skill-links.json`. Matching pre-existing links are
left unowned, including links from the earlier installer. They require
manual migration if their targets change or disappear.

Owned links are updated when targets move and removed when skills vanish.
User replacements, unrelated paths, and Claude's `synced/` directory are
preserved. Duplicate skill names and occupied discovery paths stop the
sync before any discovery links change. A dry run writes nothing.

Installation and skill sync share a mutation lock in the state directory.
Sync records each successful link change before attempting the next.
After an error, run `sync-agent-skills --dry-run`, then rerun sync to
finish. An abrupt stop or manifest write failure between creating a
link and recording it can still leave that link unowned. If you can
confirm the interrupted run created that exact symlink, check its target
with `readlink`, unlink it, and rerun sync so the tool can record it.
Leave links of uncertain origin in place. Matching pre-existing links
remain unowned.

Run isolated installation, prompt-builder, and skill sync checks with:

```sh
python3 -B -m unittest discover -s tests -v
```

## Workflows

Use **Delegate** for direct work, optionally with named domains such as
`software-design` or `aws-infrastructure`.

Use **Executive** to frame an uncertain goal and coordinate domain leads.
Executive uses the same shared orchestration and approval rules.

The top-level agent owns the user conversation. Workers return findings
and requests for additional authority to their parent.

The shared startup instructions load user-owned policies from the personal
configuration directory. Framework updates must preserve those policies.

## Build a worker assignment

The builder reads one JSON object from stdin and writes Markdown to stdout:

```sh
~/.local/bin/build-subagent-prompt <<'JSON'
{
  "role": "scout",
  "brief": {
    "question": "Where is the project's public API defined?",
    "scope": "Inspect only the designated project checkout.",
    "deliverable": "Return relevant file locations and material uncertainty.",
    "allowed_actions": "Read files only. No writes, network access, or nested delegation.",
    "stopping_condition": "Stop after identifying the API definitions or a blocker."
  }
}
JSON
```

Supported builder roles are `orchestrator`, `scout`, `coder`, and `reviewer`.
Each role defines its brief fields. All supplied brief values must be
nonempty strings, and every brief requires `allowed_actions`.

For a child orchestrator, supply `domains` as a JSON array encoded in a
string, for example `"domains": "[\"software-design\"]"`. Use `"[]"`
for no named domains. Each name starts with a lowercase letter and
contains only lowercase letters, digits, and hyphens.
The Executive role adds guidance to the shared orchestrator; it is not
a separate builder role.

The builder renders instructions; it does not launch workers or enforce
a sandbox. Harness permissions and user approvals still apply.

## Harness verification

File-path resolution, live skill discovery, and worker launching are
separate checks.

| Harness | Evidence so far | Remaining verification |
| --- | --- | --- |
| Codex | [Fresh read-only Scout smoke passed](docs/codex-scout-smoke.md) using the deployed framework on Codex CLI 0.178.0 on macOS arm64 | Other execution modes and platforms |
| Claude Code | Framework and personal skill paths resolve through individual links; grouped discovery failed | Live discovery through individual links and worker launch |
| Pi | Framework and personal skill paths resolve | Live discovery and worker integration |

Codex launch guidance is in
`skills/delegate/references/codex.md`. Claude Code launch guidance has
not yet been added. Pi worker integration is not installed or documented
in this framework. An earlier Pi startup check encountered a sandbox
restriction while creating a lock file.

v0.1.0 is an initial framework release, not verified worker-launch
support across all three harnesses.

## License

MIT. See `LICENSE`.
