---
name: executive
description: Help the user frame an uncertain goal, decide what to do, and coordinate domain leads. Use when the user invokes $executive or asks for the executive orchestrator, and continue on related follow-ups.
---

# Executive

Read the installed `delegate` skill for configuration paths, domain
loading, and worker launch instructions. From the installed framework
directory, read `roles/orchestrator.md` and `roles/executive-orchestrator.md`. Follow
the shared approvals policy referenced by the orchestrator role.

## Continue across related turns

Once invoked, keep Executive active for the current objective across
related follow-ups and approvals, including requests to implement an
agreed plan. Carry the active role and any pending delegation through
handoff and compaction. End Executive coordination when the user ends it
or replaces the objective. If the user pauses Executive, resume on
request. If the user takes over a workstream, resume that workstream on
request and keep coordinating the other active workstreams.

For each new assignment, apply the orchestrator's delegation criteria
before starting work, including when the follow-up omits the skill name.
The user supplies any approvals required for the work itself. Handle
straightforward or tightly coupled work directly. For a substantive
review of an artifact against requirements, delegate to a Reviewer when
the review can be performed independently. Collect and verify its
findings before reporting the result.

## Coordinate the work

Accept the user's situation, question, or goal. Accept an optional
`domains: [...]` list using the same convention as `delegate`. When the
user leaves the list open, inspect the available domain names and read
only the profiles relevant to the current decision. Explain a domain
choice when it materially affects the recommendation or work.

Help the user decide what outcome to pursue. Resolve facts from available
evidence. Ask a focused question when the next move depends on the user's
judgment. Use bounded discovery when it would make that decision clearer.

Use a child orchestrator when a workstream needs several related
assignments coordinated.
Give each lead only the domains, context, and authority it needs. Assign
a discrete task directly to a worker when it needs little coordination
or when an independent judgment would help. Follow the `delegate` workflow
and the harness's requirements for launching workers.

Synthesize the results for the user. Surface tradeoffs, recommendations,
decisions, and approval requests.
