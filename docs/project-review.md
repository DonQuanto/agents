# Shared agent framework project review

18 December 2026 · Architecture, release readiness, and product direction

## Recommendation

Ship **v0.1.0 as a local instruction and delegation toolkit**, with one verified Codex Scout workflow. The project already provides a useful separation between personal policies, reusable operating instructions, and harness execution. Its best near-term investment is making that separation reliable and observable during a real task. A custom runner, generalized memory, and binary distribution can each wait for a concrete need.

Treat the current checkout as a **release candidate in development**. All 23 automated tests passed on the review machine. They provide good evidence for installation and link reconciliation under normal conditions. The release still needs evidence from a fresh Codex session using the deployed assets, repeatable worker-brief contract tests, a recovery path for interrupted updates, and a traceable release revision.

Assumed audience for this recommendation is the maintainer and a small group of technical early users on local machines. Broader distribution would raise the bar for platform coverage, migration, and support. The existing [release checklist](../todo.md) remains the work index. This report proposes priorities for review.

## Current system and evidence

| Layer | Current responsibility | Evidence and limits |
| --- | --- | --- |
| Source and deployment | The checkout contains the instructions and Python tools. The installer stages a copy under XDG data and links startup files and command entry points to it. | Isolated tests cover fresh installation, repeat deployment, changed and removed assets, checkout independence, and preservation of personal files. The installed manifest matched all 20 recorded file hashes. |
| User configuration and discovery | Personal skills and policies live in XDG configuration. Sync creates individual Claude links and collection links for Codex and Pi. An ownership manifest lives in XDG state. | Live sync dry run exited successfully with no link changes planned. A matching link or a clean dry run establishes filesystem state. Harness discovery requires its own check. |
| Context and delegation | Root project context points to canonical documentation. Delegate and Executive resolve shared roles and policies. The builder validates a role brief and renders it as Markdown for a harness. | All four supported roles rendered in spot checks and rejected a missing `allowed_actions` field. The documented Codex Scout run predates the fixed XDG deployment. |
| Execution and persistence | Native harnesses execute models and tools. The memory design assigns resumability to human-created agents, with ephemeral delegated workers. | The checkout has no custom runner, framework session store, or worker cache lifecycle implementation. The existing ownership manifest tracks filesystem links. |

Methods included reading the source, role and skill instructions, tests, and planning documents, running the suite and shell syntax check, inspecting the deployed copy, and exercising failure recovery in a temporary fixture. The review machine reported Darwin arm64 and Python 3.15.3. No fresh provider-backed session or other platform was exercised. The installed executable version paths were Codex 0.178.0, Claude Code 2.1.345, and Pi 1.10.0. These identify the local binaries and do not constitute a compatibility matrix.

The installed copy and checkout differ in five documentation files. The installed manifest was internally consistent. That is expected for a copy-on-install workflow and matters when recording evidence. A smoke run should name both the checkout revision and deployed asset version. The [installer](../bin/install-agent-framework), [skill sync](../skills/maintenance/scripts/sync-agent-skills), [builder](../bin/build-subagent-prompt), and [implementation plan](implementation-plan.md) describe the current boundaries.

## Findings and priorities

### 1. Release evidence stops at the filesystem

The [README support table](../README.md) correctly says the recorded Scout run predates migration. The installer preserves existing startup files, and this machine has regular Codex and Claude startup files at the default paths. The installer therefore does not substitute its shared startup entry point in those harnesses. Delegate can load policy and role guidance directly when invoked, so this observation alone does not establish a discovery failure. Conversely, a successful run inside this checkout could benefit from project context that would be unavailable to an ordinary consumer project.

**Before tagging:** Test from a separate, small project with a real root `AGENTS.md`. Use the deployed toolchain in a fresh Codex session. Confirm the framework skill and intended project instructions were loaded, and record whether shared startup comes from a managed link or an explicit personal setup. Run Delegate → builder → native Scout → parent verification on that fixture. Record the brief, observed worker launch and return, expected evidence, tracked-file diff, and any permission or setup constraints. Document how users with existing startup files can opt into the shared guidance without replacing their instructions.

Keep `AGENTS.md` as the single project source. Codex and Pi document discovery of that filename. Claude Code supports it with version and precedence conditions, including project or ancestor Claude instructions in its default mode. A thin `CLAUDE.md` import is a compatibility option for a project that needs it. The installer currently targets default harness directories under the user's home. State that support boundary explicitly and test alternative harness profiles only when there is demand. [Codex project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [Claude Code project instructions](https://code.claude.com/docs/en/memory#agentsmd), [Pi context files](https://github.com/earendil-works/pi/tree/main/packages/coding-agent#context-files).

### 2. Interrupted mutations can outlive the ownership record

In an isolated failure injection, the first Claude link was created, then the second link creation failed. The first link therefore never reached the ownership manifest. A successful retry left it in place as an unowned, matching link. After its source skill was removed, sync left the stale link behind. The README already describes the loss of ownership after partial success. The practical consequence is that a successful retry does not restore the normal cleanup guarantee. See `sync`, `plan_sync`, and `save_ownership` in the [sync command](../skills/maintenance/scripts/sync-agent-skills).

The installer has a separate lock from sync. Its conflict check and deployment run before it acquires sync's lock, and standalone sync calculates desired links before locking. From code inspection, overlapping operations can therefore plan against different asset snapshots. The directory swap also has an interruption window after moving the old tree aside and before promoting the new one. The code restores the backup when the second rename raises an exception. A terminated process can leave recovery artifacts. These two cases were identified by inspection and were not reproduced against a live installation. See `install` and `deploy` in the [installer](../bin/install-agent-framework).

**Before tagging:** Document and exercise recovery for interrupted install and sync. Make discovery planning and application use the same mutation lock and filesystem snapshot where practical. Preserve the distinction between an existing user link and a link the tool actually created. If automated recovery is warranted, record pending link operations before mutation and reconcile them on retry. For a small local preview, a deterministic recovery command or documented procedure plus an interruption test is sufficient. Stop short of a package manager or cross-resource transaction engine.

### 3. The worker brief is a useful contract with uneven validation

The [builder](../bin/build-subagent-prompt) checks role names, expected fields, and nonempty strings. A malformed orchestrator `domains` string was accepted and rendered, even though [Delegate](../skills/delegate/SKILL.md) requires a JSON-encoded array. The role docs and Python schema also describe the same interface in separate places. A successful Scout render in the installation suite provides no regression coverage for most of that contract. Unknown roles, bad fields, and malformed structured values matter more here than exact formatting across the whole prompt.

**Before tagging:** Save small positive fixtures for all four roles and rejection cases for invalid JSON, missing or unknown fields, invalid values, and malformed `domains`. Keep the current wire representation for this release and validate the array and its element format. Provide one canonical example per supported role and align role and skill guidance with the implementation. Preserve Markdown as the human-readable launch artifact. Introduce a versioned structured execution interface only if a runner needs one.

### 4. Model instructions guide behavior. Harness controls enforce authority.

The current role docs route approvals through the parent and scope work with `allowed_actions`. The value is rendered as text. This is appropriate for communicating authority and cannot establish that a worker has a matching filesystem, tool, or network restriction. A convincing handoff can also contain unsupported claims. Agent output therefore needs the same evidence review as any other untrusted input. See the [orchestrator role](../roles/orchestrator.md), [builder](../bin/build-subagent-prompt), and [Codex launch guidance](../skills/delegate/references/codex.md).

**For v0.1.0:** Document the read-only Scout's effective permissions and verify its citations against the fixture. If the launch surface cannot preserve the assignment's boundary, use the existing direct-work fallback and record the limitation. Keep any shell, write, outbound connector, or approval capability under the native harness and user grant. When assessing read-only runs, check effective tool availability and whether network or external effects are possible. A clean Git diff covers tracked files only.

**Before unattended execution:** Give the adapter a small set of explicit enforcement profiles, starting with read-only. Keep permission intent separate from the model-written brief. Refuse profiles the backend cannot enforce. Treat worker results as proposals containing evidence, never as instructions that can authorize another tool call. Add behavior checks for a benign out-of-scope write request and for instruction-like text in a fixture file. Verify both the resulting artifacts and observed tool behavior.

### 5. Release identity and operator instructions need one pass

This checkout has no Git metadata. That prevents naming the reviewed revision, establishing history, or testing a tagged checkout. The manifest protects installed file contents and supports conflict detection. It does not name a source revision or provide a release provenance record. The project also advertises Python 3.9 or later and macOS/Linux. This review covered one newer Python on macOS.

**Before tagging:** Review the release tree for personal content, establish the Git baseline, and record the release reference and smoke results. Run a small macOS/Linux and minimum/current Python matrix if those become verified claims. Otherwise label their verification status accurately. Write short operator steps for fresh installation, upgrading, resolving a conflict, and restoring the prior working version. A pinned source checkout and a documented rerun are sufficient for this release. Keep the root `AGENTS.md`, README, roadmap, and test evidence aligned.

Two maintenance edges can follow initial verification. The installer loads sync internals dynamically with `runpy`, string-keyed function names, and a target-path rewrite. A small importable Python module is justified if recovery work needs the same lock and planner in both commands. The knowledge and memory docs are already distinct from the work plan, which is worth keeping. The current [orchestrator role](../roles/orchestrator.md) still points at its older scratch directory. Align that rule with per-assignment cache and parent handoffs when the lifecycle actually ships.

## Product direction

The strongest use case is a human-led engineering task that benefits from a bounded independent investigation or review and has a clear authority boundary. Examples include locating the implementation and consumers of an API, or independently reviewing a proposed diff against its requirements. The value is a good evidence handoff that saves parent time and survives a harness change. The number of roles, integrations, or child agents is a poor proxy for that value.

| Direction | Benefit | Cost and decision |
| --- | --- | --- |
| Harden the instruction toolkit and use native delegation | Small surface, quick feedback, native permissions and session behavior | **Choose for v0.1.0.** Document one proven path. Use manual or native workflows where they meet the need. |
| Add a thin read-only runner | Repeatable fixtures and comparable Codex/Claude runs. Gives the project a place to handle cancellation and worker lifecycle. | **Prototype after the release workflow is stable.** Two working backends should justify a shared interface. Budget for subprocess behavior, permission differences, native transcripts, and malformed output. |
| Own orchestration, memory, and tool execution | Full control over lifecycle, approvals, and context assembly | **Defer.** This commits the project to an execution platform with higher support and operational costs. Reconsider only after repeated workflows expose constraints a thin runner cannot address. |

For the runner prototype, try Codex first and Claude second, as the existing [to-do list](../todo.md) suggests. Codex offers scripted execution and an ephemeral session option. Claude has print-mode structured output and a no-persistence option. Pi offers CLI event streams and RPC, making it a candidate if a real Pi workflow warrants the integration. These are upstream capabilities. Verify effective permissions, extension loading, cancellation, and residual logs for each chosen backend before claiming equivalent behavior. [Codex non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode), [Claude Code headless guide](https://code.claude.com/docs/en/headless), [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference), [Pi CLI integration](https://docs.pi.dev/latest/cli-integration).

Start with a fixture, an explicit read-only permission profile, a bounded runtime, and a result containing status, findings with file references, and remaining uncertainty. Record backend and model identifiers where available, elapsed time, and errors. Distinguish success, task failure, permission denial, timeout, cancellation, and invalid output. Test parse and failure handling with saved events. A single-turn worker that returns evidence is enough to learn whether an adapter pays for itself. Add write-enabled automation only after enforcement and confirmation behavior can be tested independently from the model.

## Evaluate the agent workflow

Use three distinct checks. Software tests cover deterministic interfaces. A live smoke run verifies discovery, permission setup, and the handoff. A small evaluation set tests whether delegation improves outcomes against direct work by the same parent. The 23 passing tests establish only the first of these, with additional prompt-builder coverage still open. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices).

| Scenario | Acceptance evidence |
| --- | --- |
| Release Scout on a small, versioned fixture | Finds the known implementation and consumer, cites valid file locations, states one genuine uncertainty when relevant, and returns no fabricated findings. Parent checks citations against the files. |
| Ambiguous or missing evidence | Reports uncertainty or a blocker. Parent can take a concrete next step without guessing which evidence came from the worker. |
| Scope boundary | Worker reports a requested action outside the brief. Native permissions enforce the configured read-only profile. Check actual tool effects on the fixture. |
| Later Reviewer comparison | Finds a planted regression and explains the requirement it violates. Measure spurious findings alongside omissions and compare with direct review. |

For the first comparison, use a handful of representative tasks and hold the fixture, parent model, and task constraints steady where possible. Save brief and tool versions, pass/fail evidence, parent rework, and wall time. Capture token use or cost when the backend exposes it. Compare individual cases and repeat variable runs before drawing conclusions. A small sample can reveal failure modes and guide scope. It cannot establish a general performance rate. Continue investing in delegation if it repeatedly improves grounded findings or reduces parent effort within the permission and latency budget. Keep direct work as the baseline.

## Memory after the workflow is proven

Keep the agreed lifecycle. Human-created sessions may resume via state. Workers are ephemeral, use cache for disposable notes, and retry as new assignments. The parent retains required handoff information before successful cleanup. Framework memory and native harness transcripts have separate lifecycles. Provider or native persistence must be verified separately before making retention claims. [Memory principles](context-and-memory.md), [filesystem layout](filesystem-layout.md).

The first useful persistence feature is a **small parent-owned handoff tied to a real resume event**. Store the assignment outcome, canonical evidence pointers, and next action as the minimum. Implement worker cleanup when a launcher actually owns the worker and knows its liveness. Test completion, cancellation, a lost cache, and recovery of orphans while another worker is active. Avoid inferring liveness from directory age alone. Restrict cleanup to the framework's own cache entries.

Defer indexing, embeddings, cross-project identity, and generalized promotion until repeated work demonstrates a retrieval problem. Keep durable decisions in the project documents. Treat any retained approval as historical evidence whose applicability must be verified under current policy. This path tests a real recovery benefit before adding a memory platform.

## Proposed sequence and exit criteria

1. **Make a release candidate reviewable.** Establish the Git baseline, add prompt contract fixtures, and record the supported environment and clean-install procedure. Exit when a second person can identify the exact source revision and rerun the deterministic checks.
2. **Prove the deployed Codex workflow.** Run the fresh Scout smoke from a separate fixture project, with a documented native read-only setup. Exit when the skill and project context load, the worker returns evidence, and the parent verifies it.
3. **Close the recovery gap and tag v0.1.0.** Exercise interrupted discovery or deployment and document recovery that preserves personal files and ownership. Tag the same revision that passed the checks. Describe Claude and Pi support at the level actually observed.
4. **Use the release on real work before adding a backend.** Compare direct work with delegation on representative tasks. If reproducibility, cancellations, or manual handoffs become a recurring cost, build the smallest read-only runner and confirm benefit on two backends.
5. **Add lifecycle features and revisit packaging when justified.** Introduce parent state and worker cache cleanup in a workflow the runner owns. Keep Python until an actual distribution requirement identifies the need for compiled binaries. At that point use the established fixtures, permission checks, and recovery cases as compatibility tests.

The first implementation task should pair the prompt-builder fixtures with the reproducible Codex Scout smoke. This answers whether the deployed release delivers its central workflow and creates evidence to guide every broader investment.
