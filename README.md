# Shared agent framework

A reusable context library for agent harnesses. It supplies shared skills,
roles, domain guidance, and local project memory. Software development is
the first domain, and we use this repository to exercise the workflows.
Personal policies and skills live in the user's XDG configuration directory.

The library ships standalone skills with the instructions and helpers
they need. The harness loads skills and project instructions, runs the
model, enforces permissions, and manages workers. Each project owns its
conventions and checks. This repository maintains the skills, their
benchmarks, and release tooling.

## Layout

- `AGENTS.md`: project context and contributor workflow for agents.
- `skills/executive/`: the standalone Executive skill, including its workflows,
  roles, domains, and scripts.
- `skills/terraform-iac/`: Terraform and OpenTofu changes and plan review.
- `skills/aws-architecture/`: AWS design, review, and troubleshooting.
- `skills/go-development/`: Go implementation, design decisions, and review.
- `skills/python-development/`: Python implementation, design decisions, and review.
- `skills/bash-development/`: Bash scripting, portability, and review.
- `scripts/package-release.sh`: build and checksum release archives.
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

## Use Executive

Copy the entire `skills/executive/` directory into a skill directory
your harness discovers. Keep the contents together. Invoke `$executive`
and describe the task. The builder uses Python 3.9 or later.

The skill reads its workflows, roles, domains, and scripts from its own
directory. User policies and optional personal roles and domains can
still live under `$XDG_CONFIG_HOME/agents`.

For cross-project preferences and how skills learn them, see the
[skill preference convention](docs/filesystem-layout.md#skill-preferences).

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
tar -xzf agents-0.1.0.tar.gz
```

Copy the extracted `skills/executive/` directory to your harness’s skill location.

To build a preview locally, run `./scripts/package-release.sh /path/to/output`
from the repository root after committing the changes to package.

Before a release, verify the preview checksum and try the bundled skill
in an isolated harness profile. Run the [Codex Scout smoke test](docs/codex-scout-smoke.md).
After publication, check the archive, checksum, and packaged version.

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
version. The tag still supplies the archive's `VERSION`.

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

## Workflows

Invoke `$executive` to frame a decision, coordinate workstreams, or
delegate an assignment. For an independent review, Executive can use the
bundled Reviewer role with the relevant domain guidance.

Ask Executive to delegate work, optionally with named domains such as
`software-design` or `aws-infrastructure`.

Ask Executive to frame an uncertain goal or coordinate domain leads.
Invoke it once for the objective. It stays active across related turns
and decides when to delegate each new assignment under the shared
orchestration and approval rules. See the
[Codex Executive smoke test](docs/codex-executive-smoke.md) for a
two-turn example.

The top-level agent owns the user conversation. Workers return findings
and requests for additional authority to their parent.

## Discover roles and domains

```sh
cd skills/executive
./scripts/build-subagent-prompt roles list
./scripts/build-subagent-prompt roles describe reviewer
./scripts/build-subagent-prompt domains list
./scripts/build-subagent-prompt domains describe software-design
```

Both catalogs read bundled definitions and personal definitions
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
skills/executive/scripts/build-subagent-prompt <<'JSON'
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

The automated builder tests run against a copied Executive directory.
The historical [Codex Scout smoke test](docs/codex-scout-smoke.md) records
a successful worker handoff with the previous installer layout. The
direct-copy layout still needs a live worker smoke test.

## License

MIT. See `LICENSE`.
