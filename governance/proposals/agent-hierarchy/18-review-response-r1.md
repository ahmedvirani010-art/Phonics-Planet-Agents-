# 18 — Response to review R1

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.5 |
| Revision date | 2026-12-24 |
| Status | Draft. Author's response. The review is not the #45 review |
| Sources | review R1 of commit `46590b1`, supplied by the owner on 2026-12-24; repository at `46590b1` |
| Depends on | [04](./04-consistency-and-conflict-register.md), [08](./08-source-and-evidence-index.md) |
| Unresolved | Q-15, Q-17, Q-18, Q-29, Q-30 |

Index: [00](./00-master-index.md).

## 1. The review

An AI review (Gemini) with twenty items: ten called blocking, nine major, one minor. Its verdict was **fail**. That verdict was right for version 0.3.

| Limit | Effect |
|---|---|
| It says it contributed to none of the sources. The owner states that Gemini designed the first agent structure | its view of the roster is not independent |
| It did not receive the package, the customization document or the QA report | those comparisons are not reviewed |
| It is not a person | it cannot close #45 |

## 2. Disposition

"Confirmed" means checked against the repository or these documents, not just agreed with. Every fix is in the documents only.

| Item | Result of the check | Finding | Fix |
|---|---|---|---|
| R1-01 | Confirmed. Major rather than blocking: a second listing version was allowed, but had no stage | AH-050 | stage 5d |
| R1-02 | Confirmed by test: eight shared IDs; the registry refused to load | AH-051 | new IDs; tool policy in C1 |
| R1-03 | Confirmed for the schema. The gate code still compares hashes | AH-052 | S-3, S-5, G-3 |
| R1-04 | Confirmed. The most serious item | AH-053 | G-1, G-2; Phase 2 failure route added |
| R1-05 | Confirmed: seven stages | AH-054 | one actor per stage; producer steps 2b, 5b-M, 8b-P |
| R1-06 | **Half refuted.** Specialists and QA can record observations through the memory service (test). The QA handoff conflict is real | AH-055 | QA sends no `HOF`; no code exception needed |
| R1-07 | Confirmed | AH-056 | P-2 widened |
| R1-08 | Confirmed. The CoS can correct old evidence and tasks. **Corrected in 0.5:** it cannot change another agent's handoff (AH-067) | AH-057 | 05 section 7 |
| R1-09 | Confirmed. Major: it limits automation, not the design | AH-058 | manual steps named; G-6 |
| R1-10 | Partly. The current QA skill already covers English variety, letter-sound accuracy and connected text. Heart-word order, pictures and file proof were missing | AH-059 | 11 sections 5.3 and 5.4; Q-15 still open |
| R1-11 | Confirmed. The CoS write is also refused by code | AH-055 | 14 section 6; 12 section 1 |
| R1-12 | Confirmed, except the new decision field: `rationale` can name the disqualifier | AH-060 | 11 section 3; two scenarios |
| R1-13 | Confirmed | AH-061 | WF-08 |
| R1-14 | Confirmed | AH-062 | rule moved to 09 |
| R1-15 | Accepted. The review quoted only the weekly slot; the file also sets midweek, daily and monthly time | AH-064 | 12 section 11; Q-30 |
| R1-16 | Accepted as a stronger recommendation. The older files stay unchanged until the owner decides | AH-038, AH-049 | Q-17, Q-29 |
| R1-17 | Confirmed | AH-063 | 05 section 5; S-8; launch `HOF` |
| R1-18 | Wording accepted. The write path cannot pass a gate, because the gate requires the CoS as reviewer; it could block one | AH-066 | PC-03; G-5 |
| R1-19 | Confirmed | AH-065 | SIM-F25, SIM-F26 |
| R1-20 | Mostly accepted. Not accepted: changing the "Corrected in design" status, which is defined in 04 and does not claim approval; its definition is now clearer. The check script stays outside the repository; 16 says what it tests | AH-066 | 01, 04, 09, 11, 16 |

## 3. Its three points for the owner

| Point | State |
|---|---|
| Is the full structure worth its overhead? | open: Q-26, Q-30 |
| UFLI edition, naming, and how files are really checked | edition and naming open: Q-15. File proof designed |
| Public repository | open: Q-17, Q-29 |

## 4. Found while checking

| Item | Finding |
|---|---|
| The CoS cannot store the sales export | AH-055 |
| The runner never reads its checkpoints, so 05 was wrong about restarts | AH-057 |
| Screening can sit in front of the 13 current stages without moving any of them | AH-066 |

The second review is answered in [19](./19-review-response-r2.md).

## Change history

| Version | Date | Change |
|---|---|---|
| 0.4 | 2026-12-24 | first version |
| 0.5 | 2026-12-24 | wrong statement on handoffs corrected |
