# Context and memory principles

These principles guide framework design. For implementation status and
remaining decisions, see the [implementation plan](implementation-plan.md).

## Framework context and user policies

Framework context defines the system's operating mechanics: context
assembly, role contracts, delegation, memory ownership, handoffs, and
harness integration. The framework maintains these instructions.
End users should not need to edit them for routine customization.

User policies define the user's working agreements, approval requirements,
preferences, and restrictions. Users own and maintain these policies.

Framework instructions must load and apply the relevant user policies
rather than embed the author's personal working agreements.

Provide explicit customization points for user skills, roles, and domains.
Keep user additions separate from framework-maintained content so framework
updates do not overwrite them.

Keep harness-specific loading and launch mechanics in separate references.

## Memory ownership

Memory has three ownership scopes:

| Scope | Owner | Lifecycle |
| --- | --- | --- |
| Global | The user's environment | Retained until explicitly removed |
| Project | An identified project | Retained for the project's lifetime |
| Agent (human-created) | One user-created agent/conversation | Retained while its context remains persisted and resumable |
| Agent (delegated) | One sub-agent assignment | Disposable working memory retained only for the assignment |

An agent is an execution context with its own assignment, conversation,
tools, and authority. Resumability depends on how it was created, not its
role. Only agents created directly by a human support resumability.
Their session memory belongs in state. Process exit, suspension, and
compaction do not end their lifetime while context remains persisted and
resumable. Permanently discarding that context releases its owned memory.

Delegated sub-agents, including child orchestrators, are ephemeral and
do not support resumability. Their disposable working memory belongs in
cache. Retrying or continuing delegated work creates a new worker with a
new brief. This restriction does not prevent compaction within a running
worker's assignment.

Retention follows ownership; separate expiration periods are unnecessary.
Entries can be corrected, consolidated, or removed when obsolete. A worker
can retain private notes during its assignment without sharing them globally.

## Worker handoff and cleanup

The parent retains required findings, results, and unfinished work before
normal worker cleanup. A retained handoff belongs to the parent or another
explicitly selected scope; it must not depend on the worker cache surviving.

The harness owns worker cache cleanup on completion, failure, or cancellation.
Cleanup must not rely on the worker executing a final action. A recovery
sweep removes orphaned worker caches after crashes while preserving active
workers. Loss of a worker cache can require a new assignment; it must not
prevent resuming the human-created parent.

## Sharing and promotion

A memory belongs to its owning scope. Saving it does not share it with
other scopes. Explicit promotion, such as a handoff or a finding recorded
in project memory, creates knowledge owned by the receiving scope that
can survive the originating agent.

Authority to write, promote, revise, or delete memory is determined by
applicable user policies and harness permissions.

## Recall

Retention does not require loading every memory into every prompt.
Context assembly should expose relevant indexes or retrieval mechanisms
and load details when useful.

Distinguish observations, inferences, preferences, and approved instructions.
Remembered information can be stale or incorrect. A memory does not itself
grant authority for a new action.

## Project identity

A project may span multiple folders or repositories and may have multiple
checkouts or worktrees. Its identity should not depend solely on a folder's
current path.

## Storage and integration

Keep private memory and agent runtime state outside the public framework
checkout. The framework supplies conventions and integration instructions,
not the user's memory contents.

Native harness memory can participate where its ownership, recall, and
retention behavior match this design. Do not assume native stores follow
the framework's lifecycle rules.

The [filesystem layout](filesystem-layout.md) defines where configuration,
data, execution state, and caches belong. Placement does not change memory
ownership or retention.
