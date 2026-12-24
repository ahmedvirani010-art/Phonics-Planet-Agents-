# 20 — Owner test guide

**Owner:** business owner.

| Field | Value |
|---|---|
| Version | 0.5 |
| Revision date | 2026-12-24 |
| Status | Draft. Blank form. Nothing here has been tested or approved |
| Sources | documents 05, 07, 09, 11 and 13 of this set |
| Depends on | [07](./07-owner-decisions-and-open-questions.md) |
| Unresolved | the results, which only you can give |

Index: [00](./00-master-index.md).

## 1. What you are testing

The design on paper. Nothing is built, so nothing can be run. You check two things: is each rule **clear**, and do you **agree** with it.

This is your owner review. It is not the independent review in #45: you helped shape the package. That still needs an outside person or your written exception (Q-18).

## 2. How to do it

1. Read the executive summary in [00](./00-master-index.md).
2. Do the six tests in section 3. Open only the part named in each.
3. Answer section 4.
4. Fill in section 5 and paste it into the chat.

If you must guess what a rule means, mark "no" under "Clear?". That is a defect in the document, not in your reading.

## 3. Six tests

### Test 1. A good idea goes all the way

**Situation.** You suggest a new phonics printable. It has no known problem.

**Look in:** [11](./11-workflow-operating-model.md) section 4, stage headings only

| # | What should happen | Clear? | Do you agree? |
|---|---|---|---|
| 1.1 | Opportunity Intelligence screens it. The Director moves it on. | ☐ yes ☐ no | ☐ yes ☐ no |
| 1.2 | Customer research comes before the full commercial case. | ☐ yes ☐ no | ☐ yes ☐ no |
| 1.3 | The Chief of Staff decides build or not. You decide if serious money, price or strategy is involved. | ☐ yes ☐ no | ☐ yes ☐ no |
| 1.4 | Teaching design comes first, then the page-by-page specification. | ☐ yes ☐ no | ☐ yes ☐ no |
| 1.5 | Independent QA gives three separate results on the specification. | ☐ yes ☐ no | ☐ yes ☐ no |
| 1.6 | You approve that exact specification **before** you build. | ☐ yes ☐ no | ☐ yes ☐ no |
| 1.7 | You build the files and supply hashes, page images and one test print. | ☐ yes ☐ no | ☐ yes ☐ no |
| 1.8 | QA checks the real files. Only then is the listing finished. | ☐ yes ☐ no | ☐ yes ☐ no |
| 1.9 | You approve the final package. You publish it yourself. | ☐ yes ☐ no | ☐ yes ☐ no |
| 1.10 | After launch you export Etsy figures. The analyst reviews them. | ☐ yes ☐ no | ☐ yes ☐ no |

### Test 2. An idea with weak or missing evidence

**Situation.** Nobody knows yet if parents want it.

**Look in:** [11](./11-workflow-operating-model.md) section 3

| # | What should happen | Clear? | Do you agree? |
|---|---|---|---|
| 2.1 | Unknown evidence is shown as unknown, not as zero. | ☐ yes ☐ no | ☐ yes ☐ no |
| 2.2 | The Director cannot kill the idea. Only the Chief of Staff can stop it, for a named hard reason. | ☐ yes ☐ no | ☐ yes ☐ no |
| 2.3 | You can reopen any stopped idea. | ☐ yes ☐ no | ☐ yes ☐ no |

### Test 3. QA finds a wrong word

**Situation.** One word uses a sound the child has not learned.

**Look in:** [11](./11-workflow-operating-model.md) section 5; [13](./13-decision-authority-matrix.md) section 3

| # | What should happen | Clear? | Do you agree? |
|---|---|---|---|
| 3.1 | QA gives a fail or asks for revision. No agent can change that result. | ☐ yes ☐ no | ☐ yes ☐ no |
| 3.2 | The Director sends it back, but cannot pick the reviewer or start the QA. | ☐ yes ☐ no | ☐ yes ☐ no |
| 3.3 | After the fix, all three specification checks run again. | ☐ yes ☐ no | ☐ yes ☐ no |
| 3.4 | A difference from UFLI needs your decision, even if everything else passes. | ☐ yes ☐ no | ☐ yes ☐ no |

### Test 4. You change a file after QA

**Situation.** You fix a typo in the PDF after the file check passed.

**Look in:** [11](./11-workflow-operating-model.md) stages 5b, 5b-M, 5c, 5d

| # | What should happen | Clear? | Do you agree? |
|---|---|---|---|
| 4.1 | The old check no longer counts. | ☐ yes ☐ no | ☐ yes ☐ no |
| 4.2 | You make a new hash, page images and print proof. | ☐ yes ☐ no | ☐ yes ☐ no |
| 4.3 | File QA runs again, then the listing is updated. | ☐ yes ☐ no | ☐ yes ☐ no |
| 4.4 | If the change alters the approved specification, that needs QA and your approval again. | ☐ yes ☐ no | ☐ yes ☐ no |

### Test 5. You say no

**Situation.** You reject the final package.

**Look in:** [09](./09-target-specification.md) section 7; [11](./11-workflow-operating-model.md) stages 4 approval and 9

| # | What should happen | Clear? | Do you agree? |
|---|---|---|---|
| 5.1 | Nothing is published. | ☐ yes ☐ no | ☐ yes ☐ no |
| 5.2 | It goes back to the step you name, with your reasons. | ☐ yes ☐ no | ☐ yes ☐ no |
| 5.3 | Changed content gets QA again. | ☐ yes ☐ no | ☐ yes ☐ no |
| 5.4 | Without your signed approval no agent can publish, spend or change a price. | ☐ yes ☐ no | ☐ yes ☐ no |

### Test 6. The new system goes wrong

**Situation.** After the switch, a record is lost.

**Look in:** [05](./05-agent-and-component-migration-matrix.md) section 7

| # | What should happen | Clear? | Do you agree? |
|---|---|---|---|
| 6.1 | The Chief of Staff can stop work at once. You decide to go back. | ☐ yes ☐ no | ☐ yes ☐ no |
| 6.2 | Old agents become active again. New ones lose their write rights. | ☐ yes ☐ no | ☐ yes ☐ no |
| 6.3 | No record is deleted. Work done under new names stays readable. | ☐ yes ☐ no | ☐ yes ☐ no |
| 6.4 | You may have to close waiting handoffs and approvals yourself. No agent can close an approval. | ☐ yes ☐ no | ☐ yes ☐ no |

## 4. Decisions

| Question | Recommendation | Your answer |
|---|---|---|
| Which UFLI edition and date do you use? May the UFLI name appear in products or listings? (Q-15) | send the edition and date; name never used | |
| Nine active roles without proof of a bottleneck? (Q-26) | accept as a written exception, or choose six or seven | |
| One product on today's pipeline first? (Q-30) | yes | |
| Shorten the 25 steps? (Q-31) | decide after that product | |
| Will you make hashes, page images and a test print for each product? (AH-059) | needed; no agent can do it | |
| Outside reviewer, or a written exception with a reason and date? (Q-18) | outside reviewer for 05, 09, 11 and 13 | |
| Make the repository private? (Q-17) | yes | |
| Turn off the old shared chat link? (Q-29) | yes | |
| Older Drive authority documents (Q-02) | have them read first, then decide | |

## 5. Results

| Test | Pass or fail | Row numbers with "no" | What is wrong or missing |
|---|---|---|---|
| 1 Good idea | | | |
| 2 Weak evidence | | | |
| 3 QA failure | | | |
| 4 Changed file | | | |
| 5 You say no | | | |
| 6 Rollback | | | |

A test passes when every row has "yes" twice.

| Overall | Your answer |
|---|---|
| Result: accept, accept with changes, or reject | |
| Date | |

Accepting here is not the approval. Approval is a signature on the hash list in [17](./17-implementation-readiness-assessment.md), after the #45 question is settled.

## Change history

| Version | Date | Change |
|---|---|---|
| 0.5 | 2026-12-24 | first version |
