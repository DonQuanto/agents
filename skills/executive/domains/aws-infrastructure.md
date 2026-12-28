# AWS infrastructure

Use for designing, reviewing, or changing workloads on AWS. Establish the
target environment, ownership, trust boundaries, and operating constraints.

## Capabilities

- Check available skills for AWS guidance when the task involves service
  or topology decisions. Look for Terraform or OpenTofu guidance when
  the task changes or evaluates configuration, state, or plans. Load
  both kinds of guidance when the task spans both areas.
- Start with repository configuration, deployment workflows, and existing
  decision records. Use AWS tools for live facts when access is available
  and the assignment permits it. Identify the target account and region
  before querying. Verify consequential AWS claims against official docs.
- Ask Scout to map deployment, dependency, or state boundaries. Ask Coder
  to propose a scoped infrastructure change. Ask Reviewer to check blast
  radius, IAM, resource replacement, and rollout risks as applicable.

## Design artifacts

- Use a brief decision record when comparing services or topologies.
- Use a diagram when account, network, or dependency boundaries are hard
  to follow in prose.
- For a migration, capture the affected environments, sequence, expected
  plan changes, verification signals, and rollback points.

Follow project conventions and the assignment's allowed actions. Bring
cross-domain tradeoffs back to the orchestrator for a single decision.
