# SYS-08: System Integrity Report

**Status: Provisional, not accepted.** The owner has not signed. This report was written by the agent that wrote the code it describes. The [independent check](./sys-08-independent-audit.md) was run by a second agent with none of that history.

Issue: [#32](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/32). Code state: branch `claude/sys-09-approval-authority`, commit `a044fc4`, not merged.

## 1. Verdict per issue

Verdicts follow the independent check, updated where its last passes changed them. Criteria are numbered in the order of each issue's checkboxes.

| Issue | Verdict | What is short |
|---|---|---|
| [#25](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/25) inventory | Partial | .2 tools and dynamic loaders only partly graphed; .3 orphans classified for the first baseline only |
| [#26](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/26) legacy removal | Partial | .7 **fail**: rollback is only `git revert`, untested; `retrieve_context()` remains ([#52](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/52)) |
| [#27](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/27) agent integrity | Partial | .4 tools have no definitions; .5 conflicting prose authority is not detected ([#66](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/66)) |
| [#28](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/28) references | Partial | .1 to .5: free-text references, agent workflows and field contracts are unchecked; lifecycle [#59](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/59) |
| [#29](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/29) integrity gate | Pass | Detection misses some secrets and permission changes ([#66](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/66)) |
| [#30](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/30) integration tests | Partial | .1 to .3 and .6: no executor, a failed QA verdict stops nothing ([#58](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/58)) |
| [#31](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/31) system design | Partial | .2 documents still trail code in places; .4 diagram nodes are unchecked |
| [#32](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/32) final gate | **Fail** | .2 failed checks do not block merge; .4 open risks in section 4; .5 legacy path remains |

## 2. Evidence

### Automated

| Check | Result at `a044fc4` |
|---|---|
| `pytest -q tests/unit` | 223 passed |
| All other tests | 297 passed |
| `ruff check .` | Passed |
| `validate_repo.py` | 0 critical, 0 high, 0 medium, 17 low, 6 info, 5 waived |
| Memory evaluation | 22 of 22; the dataset is synthetic and not owner-reviewed |
| GitHub CI | See the checks on the branch; earlier commit `9e3f121` passed `integrity-gate`, Ubuntu and Windows |

### Manual

- Four passes of the independent check, with reproduction probes and mutation tests.
- Its last pass ran at `9e3f121`. **The fix in `a044fc4` has not been independently rechecked.** The author reran that pass's probe: every write it listed was denied.
- Comparison of this line with `main` ([#62](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/62)).

### Not testable here

- Branch protection: it is not enabled, and the session cannot enable it.
- Live Google Drive and Learning Commons.
- Whether an agent follows its written instructions.
- Case variants of paths on Windows and macOS.

## 3. What the check found and what was done

| Finding | Severity | Outcome |
|---|---|---|
| A specialist could write an approval "by the owner" that authorised publishing | Critical | Fixed: owner approvals are signed |
| Folder limits could be bypassed by picking an allowed action name | Critical | Fixed: the permission contract is applied to every write |
| F1 forged promotion, F2 overturned QA verdict, F3 production rollout without the owner | Critical | Fixed |
| F4 caller chose the schema, F6 path variants | High | Fixed |
| F5 specialist content treated as settled, including initiative approval | High | Fixed in `a044fc4` (not rechecked) |
| Other record types ranked as decisions | High | Fixed for the decisions folder; the rest is [#68](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/68) |
| F9 protections with no failing test | Medium | Fixed |
| F10 documents against code | Medium | Corrected |
| F7 one approval used for any target | Medium | Open: [#64](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/64) |
| F8 validator misses | Medium | Open: [#66](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/66) |
| F11 handoffs unauthenticated | Low | Open: [#65](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/65) |

**Missed earlier.** The first two rows and F1 to F6 were present while issues 27 to 30 were reported done. Those reports said owner approval and write boundaries were enforced and tested. They were not. The end-to-end test wrote every record as the Chief of Staff, so it could not show what specialists may do.

## 4. Open risks

All are owned by the repository owner and need acceptance or a fix.

| Risk | Issue |
|---|---|
| No runtime code reads a QA verdict or owner approval at a pipeline gate | [#58](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/58) |
| `main` holds controls this line lacks, including single-use approvals and task assignment | [#62](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/62) |
| Whoever holds the approval key can sign approvals | [#63](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/63) |
| One approval can authorise any target, repeatedly | [#64](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/64) |
| Handoffs have no authenticated sender | [#65](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/65) |
| Validator misses some secrets and permission escalations | [#66](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/66) |
| Chief of Staff is exempt from folder verbs | [#67](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/67) |
| Record types are not limited per folder | [#68](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/68) |
| Legacy retrieval path, classification backfill, anonymous reads | [#52](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/52), [#53](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/53), [#54](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/54) |
| Workflow, tool and plugin lifecycle undefined | [#59](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/59) |
| Hierarchy work that [#32](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/32) depends on is open | [#47](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/47), [#48](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/48) |
| Accepted warnings expire 2027-03-31 | [`integrity-exceptions.yaml`](../../governance/integrity-exceptions.yaml) |
| Nothing is merged; `main` and the default branch have diverged | [#62](https://github.com/ahmedvirani010-art/Phonics-Planet-Agents-/issues/62) |

## 5. Effects of the SYS-09 fix

- Unsigned owner approvals no longer work. Sign them again. The signing tool and shared key of that release were later replaced by a key pair: see the [runbook](./mem-06-08-design-and-runbook.md#5-owner-approval-key).
- Specialists cannot correct their own observations, and cannot append evidence already marked validated.
- After an approved initiative is blocked or deferred, only the Chief of Staff or owner can restart it.

## 6. Owner actions

1. Require the `integrity-gate` check in branch protection.
2. Accept or reject each risk in section 4.
3. Decide which of `main` and the current line is authoritative.
4. Merge bottom-up: PRs 51, 55, 56, 57, 60, 61, then branches `sys-06`, `sys-08`, `sys-09`.
5. Sign below.

| Owner decision | Date | Signature |
|---|---|---|
| | | |
