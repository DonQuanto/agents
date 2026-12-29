---
name: aws-architecture
description: Design, review, or troubleshoot AWS workloads when service selection, account boundaries, IAM, networking, or operational tradeoffs matter.
---

# AWS architecture

Start with the workload's requirements and the current design. Identify
the owning team, target account and region, data boundaries, expected
traffic, and recovery requirements that affect the decision. Use
repository configuration and deployment workflows to establish what the
project intends. Use authorized live evidence when current behavior
matters, and verify the account and region before querying.

- Compare options against the workload's constraints. Explain the
  tradeoffs that change the decision, such as who operates the service,
  where it can fail, and what drives cost at the expected scale.
- Trace the relevant access or traffic path. For IAM, identify the
  principal, action, resource, and applicable conditions and policy
  layers. For networking, identify source, destination, and the routing
  and access controls between them.
- For a migration or change, identify the affected environments and
  blast radius. Describe rollout order, the signals that demonstrate
  success, and the rollback or recovery path when it matters.
- Verify region support, quotas, and service-specific behavior against
  current AWS documentation when they affect the recommendation.
  Keep live inspection and cloud changes within the approved scope.

Return the recommendation or findings with evidence and unresolved
assumptions. Use the [AWS Well-Architected Framework](https://docs.aws.amazon.com/wellarchitected/latest/framework/framework.html)
to check the dimensions relevant to the workload.

## Personal preferences

When this skill applies, read `$XDG_CONFIG_HOME/agents/skill-preferences/aws-architecture.md`
if it exists. Use `~/.config` as the config root if `XDG_CONFIG_HOME` is
unset, empty, or relative. If the file is absent, use this skill's defaults.

Apply preferences to decisions the task and project leave open, such as
managed-service preferences when options meet the same requirements or the format of a design proposal. Follow the user's request and the project's established
requirements. Preferences grant no additional permissions.

### Learn preferences

- When the user explicitly states a new or revised standing preference
  for work with this skill across projects, save it to the preference
  file above. Follow the harness's write permissions and approvals.
- If repeated corrections suggest a preference, propose the exact
  wording and wait for confirmation before saving it.
- Keep task-specific directions and project conventions scoped to
  their task or project. Accepting a result alone does not establish
  a standing preference.

When saving, preserve any conditions or exceptions the user gave.
Read existing entries first. Update the matching entry if the user
revised it, avoid duplicates, and preserve unrelated preferences.
Tell the user what you saved and where.
