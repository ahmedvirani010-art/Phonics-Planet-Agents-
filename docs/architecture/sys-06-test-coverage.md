# SYS-06: Integrated Test Coverage

Issue: [#30](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/30). Tests use in-memory or temporary-folder transports and synthetic records. [`tests/conftest.py`](../../tests/conftest.py) refuses network connections in the test process.

## Run

```bash
pytest -q
```

CI uploads the JUnit results and the integrity report per operating system, kept 90 days.

## Boundary to test

| Boundary | Test |
|---|---|
| Pipeline stages, agents, governance, handoff, memory, approval | [`test_pipeline_end_to_end.py`](../../tests/integration/test_pipeline_end_to_end.py) |
| Each schema that production code names | [`test_boundaries.py`](../../tests/contract/test_boundaries.py) |
| Agent IDs, approval scopes, artifact prefixes | [`test_boundaries.py`](../../tests/contract/test_boundaries.py) |
| Delegation, owner-gated actions, restricted data | [`test_boundary_bypass.py`](../../tests/security/test_boundary_bypass.py), [`test_governance_security.py`](../../tests/security/test_governance_security.py), [`test_memory_security.py`](../../tests/security/test_memory_security.py) |
| Who may write which folder; owner approval signature | [`test_write_authority.py`](../../tests/security/test_write_authority.py) |
| Superseded records, Drive read failures | [`test_history_and_read_failures.py`](../../tests/integration/test_history_and_read_failures.py) |
| Drive write failures and timeouts | [`test_final_remediation.py`](../../tests/unit/test_final_remediation.py) |
| Locking, concurrency, compensation | [`test_coordinator_concurrency.py`](../../tests/integration/test_coordinator_concurrency.py) |
| Rollout and rollback | [`test_rollout_and_rollback.py`](../../tests/integration/test_rollout_and_rollback.py) |

## Gaps

| Not tested | Reason |
|---|---|
| A failed QA verdict stopping the pipeline | Nothing enforces it at runtime ([#58](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/58)) |
| Running the pipeline through an executor | None exists. The end-to-end test walks the stages itself |
| Lifecycle of workflows, tools and plugins | Not defined ([#59](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/59)) |
| Live Google Drive and Learning Commons | Tests use no live service |
| Whether an agent follows its written instructions | Instructions are read by a model, not executed here |
| "Assigned" area, draft or initiative | The contract limits some writes to assigned records; no assignment data exists to check |
| An approval naming no target, used for any target | `GovernanceService.authorize()` binds a target only when the caller passes one |
| Network use by subprocesses that tests start | The block applies to the test process only |

No line-coverage figure is claimed.
