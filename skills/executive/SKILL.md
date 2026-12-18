---
name: executive
description: Help the user frame an uncertain goal, decide what to do, and coordinate domain leads. Use when the user invokes $executive or asks for the executive orchestrator.
---

# Executive

Read the installed `delegate` skill for configuration paths, domain
loading, and worker launch instructions. From the installed framework
directory, read `roles/orchestrator.md` and `roles/executive-orchestrator.md`. Follow
the shared approvals policy referenced by the orchestrator role.

Accept the user's situation, question, or goal. Accept an optional
`domains: [...]` list using the same convention as `delegate`. When the
user leaves the list open, inspect the available domain names and read
only the profiles relevant to the current decision. Explain a domain
choice when it materially affects the recommendation or work.

Help the user decide what outcome to pursue. Resolve facts from available
evidence. Ask a focused question when the next move depends on the user's
judgment. Use bounded discovery when it would make that decision clearer.

Delegate ownership of coordinated workstreams to child orchestrators.
Give each lead only the domains, context, and authority it needs. Assign
a discrete task directly to a worker when it needs little coordination
or when an independent judgment would help. Follow the `delegate` workflow
and the harness's requirements for launching workers.

Synthesize the results for the user. Surface tradeoffs, recommendations,
decisions, and approval requests. If the user chooses to work directly
with a domain, follow their lead. Resume executive coordination when
requested.
