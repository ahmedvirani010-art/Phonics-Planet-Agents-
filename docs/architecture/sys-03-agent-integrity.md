# SYS-03: Agent Registry and Cross-Agent Integrity

> **Historical record.** Change record for SYS-03. Not current instructions. See the [system design](./system-overview.md).

Issue: [#27](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/27). Change class: **Material** (agent authority and permissions). Owner approved the plan.

## 1. Problem

The registry checked required files, frontmatter keys, `agent_id` match and that referenced agents existed. It did not check types, statuses, cycles, delegation, tool authority or workflow content, and it ignored the Chief of Staff's `owned_workflows`.

## 2. Change and affected files

- [`governance/agent-registry-policy.yaml`](../../governance/agent-registry-policy.yaml): statuses, external actors, and per-level tools, permissions, restrictions, Drive layers, prohibitions and owner approvals. Written from the existing definitions; grants nothing new.
- `core/agent_integrity.py`: the checks.
- `core/agent_registry.py`: runs them and reports every problem at once. `WorkflowEngine`, `HandoffService` and the repo validator therefore enforce them.
- `scripts/validation/validate_repo.py`: reads the policy under the validated root.
- `tests/unit/test_agent_integrity.py`: one broken-definition case per rule.

No agent definition changed.

## 3. Benefit and dependencies

A definition cannot gain authority, delegate or drop a prohibition without a reviewed policy change. Runs in the existing CI validator step.

## 4. Risks and limitations

- Adding a tool, permission or status now needs a policy edit and owner approval.
- Contradictions in free prose are not detected.
- Agent names in prose are checked only when backticked.
- Drive scopes are checked by top-level layer. Agent permission verbs do not map one to one onto `permission-contract.yaml`, so verbs are not compared with it.
- The policy restricts what definitions declare. It does not enforce tool use at runtime.
- Repeated boilerplate across agent files (SYS-01 duplicate-prose findings) is accepted as intentional.
- Execution of skills, pipeline gates and workflow steps is [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28).

## 5. Compatibility and rollback

`AgentRegistry.from_directory()` is stricter: it gains a `policy_path` argument and can reject definitions it accepted before. All six current definitions pass. No schema change, no Drive writes. Roll back with `git revert`.
