# SYS-04: Reference and Contract Integrity

Issue: [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28). Change class: **Material** (stricter validation). Owner approved the plan.

## 1. Problem

Skills, pipeline artifacts, gates and schema versions were unchecked free text.

## 2. Change and affected files

- `core/component_integrity.py`: skill, pipeline-contract and exception checks.
- `workflows/end-to-end-product-pipeline.yaml`: stage `inputs`, an `artifacts` map and a `gates` map. Only two gates are `enforced`; the rest are `manual`.
- `core/workflow_engine.py`: pipelines loaded from a file must satisfy those contracts. Retired or deprecated agents cannot own a stage.
- `services/handoff_service.py`: the same agents cannot send or receive handoffs.
- `services/validation_service.py`: rejects a record whose `schema_version` major differs from the registry.
- [`governance/integrity-exceptions.yaml`](../../governance/integrity-exceptions.yaml): accepted warnings, each with owner and review date.
- `scripts/validation/validate_repo.py`: runs the checks and fails on unresolved references outside historical files.
- Learning Commons plugin files: declare an owner.

Skills and schema registry entries accept `status: deprecated`. Nothing is deprecated today.

## 3. Benefit and dependencies

A missing or retired component fails CI. Depends on SYS-03 and the SYS-01 inventory, which the validator now runs.

## 4. Risks and limitations

- CI fails when an exception reaches its review date (2027-03-31).
- A new broken link or path now fails CI.
- Live Drive records were not inspected. One with a different major version would be rejected.
- Manual gates and agent workflow steps are not executed.
- Contradictions in prose and overlapping capabilities are not detected. A missing skill is caught only as "Invoke `name`" or "`name` skill".

## 5. Compatibility and rollback

Existing definitions pass. A file-loaded pipeline without `artifacts`, `gates` and `inputs` is now rejected; `validate_definition()` still checks structure only. No Drive writes. Roll back with `git revert`.
