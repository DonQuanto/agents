# Shared agent framework

A reusable context library for agent harnesses. It supplies shared skills,
roles, domain guidance, and local project memory. Software development is
the first domain, and we use this repository to exercise the workflows.
Personal policies and skills live in the user's XDG configuration directory.

The framework provides reusable instructions and a validated worker
prompt format. Each harness remains responsible for model execution,
tools, permissions, and worker launching.

## Layout

- `AGENTS.md`: project context and contributor workflow for agents.
- `framework/AGENTS.md`: shared startup instructions.
- `skills/`: Delegate and Executive orchestration, plus installation maintenance.
- `roles/`: Orchestrator, Executive orchestrator, Scout, Coder, and Reviewer.
- `domains/`: software-design and AWS-infrastructure profiles.
- `bin/agents`: the public launcher for the installed commands.
- `skills/delegate/scripts/build-subagent-prompt`: JSON brief validation and
  Markdown rendering, also available through the `agents` CLI.
- `skills/maintenance/scripts/`: the `agents` dispatcher and harness skill sync.
- `install.sh`: framework deployment, command entry points, and discovery links.
- `version.txt`: the version tracked by Release Please.
- `todo.md`: future work.

## Design and planning

- [Project context](AGENTS.md): purpose, scope, and development workflow.
- [Context and memory principles](docs/context-and-memory.md): ownership,
  policies, retention, and recall.
- [Filesystem layout](docs/filesystem-layout.md): the agreed XDG directory contract.
- [Implementation plan](docs/implementation-plan.md): migration work,
  implementation gaps, and unresolved decisions.
- [Benchmarking](docs/benchmarking.md): run and compare framework evaluations.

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

Read `VERSION` inside the installed framework directory to see the version
of that copy. A checkout or preview uses the version in `version.txt`
with a `-dev` suffix. A release archive supplies the version from its Git tag.

During development, rerun `./install.sh` after changes. Installed tools
and harness links use the deployed copy and do not depend on the checkout.
The installer owns the entire installed framework directory. An upgrade
replaces it, discarding local edits and added files inside it.
`install.json` in the installed directory records `install_dir` (the
framework directory) and `bin_dir` (the directory containing the public
launcher). The installer checks those paths before replacing the
directory and refuses to replace a directory without a matching receipt.
Keep personal paths outside the installed tree.

Personal policies belong in `policies/` and personal skills in
`skills/<name>/SKILL.md` under that configuration directory. They are not
shipped by the framework. Run `agents sync-skills` after adding, moving,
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

The installer adds one executable link, `~/.local/bin/agents`. The launcher
dispatches to scripts under `$XDG_DATA_HOME/agents/framework/bin`.
Add `~/.local/bin` to your PATH or call the launcher by its full path.
Python 3 must be available on PATH.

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
personal Codex or Claude instructions. Keep custom startup files and
symlink targets outside the framework directory. The installer also refuses the old
configuration-directory symlink; migration must preserve personal files
and update discovery before removing that link.

## Release artifacts

Once the workflow is on GitHub's default branch, users with write access
can open **Actions → Package release → Run workflow** and choose a branch
to build a preview. Download the `agents-package-*` artifact from the run
to get the `.tar.gz` archive and its `SHA256SUMS` file.

Pushing a `vMAJOR.MINOR.PATCH` tag builds the release from the tagged
commit. For `v0.1.0`, the workflow writes `0.1.0` into the archive's
`VERSION`, tests the package, and publishes the archive and checksum
under **Releases**. From a directory containing both downloads, verify
and install the release:

```sh
shasum -a 256 -c SHA256SUMS &&
tar -xzf agents-0.1.0.tar.gz &&
cd agents-0.1.0 &&
./install.sh
```

To build a preview locally, run `./scripts/package-release.sh /path/to/output`
from the repository root after committing the changes to package.

Before a release, verify the preview checksum and install it in an isolated
environment. Run the [Codex Scout smoke test](docs/codex-scout-smoke.md)
from that installation. After publication, check the release archive,
checksum, and installed version.

### Branches and tags

Use `MAJOR.MINOR.PATCH` versions and prefix Git release tags with `v`.

- **PATCH** is a backward-compatible fix for an existing release series.
- **MINOR** adds a feature. Before `1.0.0`, breaking changes also use a
  minor bump and include migration guidance in the release notes.
- **MAJOR** marks a breaking change to the stable public contract after
  `1.0.0`. The first stable release establishes that contract.

For example, after `0.2.0`, adding project memory calls for `0.3.0`.
A compatible bug fix for that series would be `0.3.1`.

Develop the next feature release on `main`. Release Please opens or updates
a release PR as release-worthy commits land. Test the PR branch with a
manual **Package release** preview and review the proposed version and
changelog before merging. After the merge, Release Please creates a tag
and draft release. The same Actions run packages and tests the tagged
source, uploads the archive and checksum, and publishes the draft.

Enable GitHub Actions to create pull requests in the repository settings.
Release Please uses the built-in token, so its PR creation does not start
other workflows automatically. For a failed package or upload, rerun the
failed job or dispatch **Package release** with the existing draft tag.
The existing signed-tag path is also available for manual releases.

The Release Please manifest and `version.txt` track the proposed release
version. The tag still supplies the installed archive's `VERSION`.

Create a maintenance branch when a released series needs a patch while
`main` is preparing the next version. For example, start `release/0.1`
from `v0.1.0` to maintain the `0.1.x` series. Keep the branch focused on
fixes. When a fix also applies to `main`, land it there first and backport
it. Review maintenance PRs for fixes only. Release Please uses a patch-only
version strategy on `release/*`, so merging that branch's release PR
produces a patch such as `v0.1.1`. Maintenance releases leave GitHub's
Latest designation with the main release line.

Include any required fixes to release tooling on the maintenance branch
before cutting a patch. The tagged commit supplies both the package source
and the release workflow.

## Synchronize skills

Preview changes, then apply them:

```sh
agents sync-skills --dry-run
agents sync-skills
```

The installer uses the same skill sync code. It discovers framework and personal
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
After an error, run `agents sync-skills --dry-run`, then rerun sync to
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
Invoke it once for the objective. It stays active across related turns
and decides when to delegate each new assignment under the shared
orchestration and approval rules. See the
[Codex Executive smoke test](docs/codex-executive-smoke.md) for a
two-turn example.

The top-level agent owns the user conversation. Workers return findings
and requests for additional authority to their parent.

The shared startup instructions load user-owned policies from the personal
configuration directory. Framework updates must preserve those policies.

## Discover roles and domains

```sh
agents roles list
agents roles describe reviewer
agents domains list
agents domains describe software-design
```

Both catalogs read installed framework definitions and personal definitions
from `$XDG_CONFIG_HOME/agents/{roles,domains}` (default `~/.config/agents`).
Use a lowercase filename stem as the ID and put a short description in
the first paragraph after the Markdown title. Duplicate IDs within a
catalog produce an error.

A domain is a Markdown file. A worker role pairs Markdown instructions
with a JSON file of the same name. The JSON contains `required` and
`optional` objects mapping brief field IDs to their display labels.
For example, `release-reviewer.json` could contain:

```json
{
  "required": {"artifact": "Artifact to review", "scope": "Review scope"},
  "optional": {"known_risks": "Known risks"}
}
```

The builder always requires `allowed_actions`. Role and domain documents
provide instructions within the authority granted to the worker.

## Build a worker assignment

The builder reads one JSON object from stdin and writes Markdown to stdout:

```sh
~/.local/bin/agents build-subagent-prompt <<'JSON'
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

Shipped builder roles are `orchestrator`, `scout`, `coder`, and `reviewer`.
Each role defines its brief fields. All supplied brief values must be
nonempty strings, and every brief requires `allowed_actions`.

Add a top-level `"domains": ["software-design"]` to include domain guidance
in the rendered assignment. The builder resolves each selected profile
and includes it once, in the order requested.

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
