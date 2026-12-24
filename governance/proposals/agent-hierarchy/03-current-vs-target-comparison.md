# 03 — Current against target

**Owner:** business owner.

**PROPOSED analysis.** Set: [01](./01-source-material-digestion.md) · [02](./02-existing-system-inventory.md) · [04](./04-consistency-and-conflict-register.md) · [05](./05-agent-and-component-migration-matrix.md) · [06](./06-integration-roadmap.md) · [07](./07-owner-decisions-and-open-questions.md) · [08](./08-source-and-evidence-index.md)

## 1. Hierarchy

Current (**Verified**):

```
Owner
└─ Chief of Staff
   ├─ Customer Intelligence
   ├─ Product Innovation
   ├─ SEO & Marketplace
   ├─ AEO & Brand Authority
   └─ Faceless Marketing
Educational QA: skill, commissioned by the Chief of Staff
```

Proposed (**Proposed**):

```
Owner
└─ Chief of Staff
   ├─ Product Director
   │  ├─ Opportunity Intelligence
   │  ├─ Customer Intelligence
   │  ├─ Instructional Intelligence
   │  ├─ Product Architect
   │  ├─ SEO-AEO-Listing Optimizer
   │  ├─ Performance Analyst
   │  ├─ Development (planned)
   │  └─ Content Distribution (planned)
   └─ Independent QA (dotted line to Product Director)
```

## 2. Main differences

| Aspect | Current | Proposed |
|---|---|---|
| Roles | 6 agents, 1 QA skill | 9 active, 2 planned |
| Authority levels | 2 | 4 |
| Delegators | CoS | CoS and Director |
| First stage | Customer research | Commercial triage |
| QA | Skill | Registered agent |
| Product design | One role | Instructional role and architect |
| Discovery and listing | SEO and AEO roles | One role |
| Marketing | Active | Planned |
| Performance | CoS stage 11 | Analyst |
| Approval | Three tiers | Every action |
| Channels | Etsy and Teachers Pay Teachers | Etsy only |

## 3. Role assessment

Readiness: **1** = Phase 1 after reconciliation; **2** = stays planned.

| Role | Clear? | Overlap | Reporting | Decision rights | Skills and workflows | Permissions | Memory support | Conflicts with existing | Phase |
|---|---|---|---|---|---|---|---|---|---|
| Chief of Staff | Yes | Stage 8c against QA scope | Consistent | Final decision after QA; stage 3 review dropped | Adds QA decision and inbox workflows; drops product orchestration | Orchestrator level fits; targets change | Inbox folder name wrong | AH-018, AH-019, AH-022 | 1 |
| Product Director | Mostly | With CoS on coordination and acceptance | Consistent | "Complete control" is wider than #46 allows | Needs delegation skill | New level; commissions QA | Read list wider than write scope | AH-006, AH-007, AH-016 | 1 |
| Opportunity Intelligence | Yes | Part of Product Innovation; SEO keyword data | Consistent | Recommends only | Reuses opportunity skill | Operational fits | `OPP` has no schema | AH-005, AH-010 | 1 |
| Customer Intelligence | Yes | None material | Moves under Director | Recommends only | Trigger narrowed to winners | Unchanged | Classification gap | AH-008, AH-026 | 1 |
| Instructional Intelligence | Yes | With architect and QA on alignment | Consistent | Locks inventory | Uses opportunity skill; poor fit | Shares folders | Learning Commons undeclared | AH-024, AH-027, AH-032 | 1 |
| Product Architect | Yes | Pricing with Opportunity | Consistent | Draft only | Reuses opportunity skill | Operational fits | Shares folders | AH-031, AH-032 | 1 |
| Independent QA | Yes | 8c completeness check | CoS, dotted to Director | Verdict only | QA skill must allow it | New level; layer `06` | Folder name wrong | AH-015, AH-017, AH-020 | 1 |
| SEO-AEO-Listing | Yes, broad | Merges two roles | Consistent | Draft only | Holds listing and AEO skills | Operational fits | Supported | AH-010, AH-030 | 1 |
| Performance Analyst | Yes | CoS KPI duties | Consistent | Drafts findings | No performance skill | Layer `06` refused | `EXP`, `LL` untyped | AH-020, AH-021, AH-025 | 1, data-blocked |
| Development | Yes | Owner build | Consistent | None | Workflow declared, unused | Planned, not delegable | Folders defined | AH-031 | 2 |
| Content Distribution | Yes | Current Faceless Marketing | Moves under Director | None | Keeps faceless skill | Planned, not delegable | Folders defined | AH-029 | 2 |

Is the split sound? (**Inferred**) CoS governs, Director delivers, QA checks: yes, provided the Director neither commissions nor accepts QA of its own line, and the CoS keeps a logged fallback.

## 4. Duty mapping: current to target

| Current duty | Target holder | Gap |
|---|---|---|
| CoS intake, priority, briefings, memory custody, pilot assurance | CoS | - |
| CoS specialist delegation and product coordination | Director | fallback (AH-009) |
| CoS KPI monitoring | CoS and Performance Analyst | split undefined |
| Customer research | Customer Intelligence | broad research now needs triage first |
| Opportunity scoring and pricing | Opportunity Intelligence; pricing draft also Architect | two writers |
| Curriculum design and word lists | Instructional Intelligence | - |
| Product specification, bundles | Product Architect | - |
| Keywords, listing audit, listing copy, visual briefs | SEO-AEO-Listing | Teachers Pay Teachers dropped |
| AEO questions, citation audit | SEO-AEO-Listing | community drafts and structured data unnamed |
| Faceless video, Pinterest, launch drafts | Content Distribution (planned) | no active holder |
| Educational QA | Independent QA using the same skill | - |

## 5. Evaluation against the PRDs

The two PRDs were not found, and the owner waived them on 2026-12-24. The waiver does not show compatibility. Principles below come from the trace in the unmerged change specification (`claude/project-thread-kwrisi` @ `e11ff9b`, §14) and issues #38–#40. All rows are **Unverified** against the original text.

| Principle | Proposed structure |
|---|---|
| Discovery and baseline approval before implementation | Kept if the Phase A gate is enforced |
| Director under CoS, specialists under Director | Matches |
| No Transformation Agent | Matches |
| Independent QA | Stronger independence than the listing under the Director noted in the trace; a deviation to record |
| Capability preservation | Not met: see section 4 |
| Least privilege | Not met as packaged (AH-004, AH-020) |
| No business memory in this repository | At risk (AH-038) |

## 6. Usable without redesign (**Inferred**)

- Role purposes, prohibitions, faceless and child-safety rules.
- Planned status for two roles.
- Mission, responsibility and evaluation text, after name and folder fixes.
- Operational tool sets for Opportunity, Customer, Instructional, Architect and SEO roles.

No package folder passes the registry dry run as a set. "Without redesign" means wording stays; wiring still changes.

## 7. Registry dry run (**Verified**)

The package was copied into a scratch copy of the repository. Nothing was written to the repository.

| Variant | Result |
|---|---|
| Overlay (old agents kept) | fails: 18 high; CoS direct reports and targets inconsistent |
| Replace (old agents removed) | fails: 21 high; unknown levels, layer `06` scope, Director delegation, broken README links, skill and pipeline references |
| Replace, levels and scopes patched | fails: Director lacks a `publishing` approval category |
| Then IDs patched in skills and pipeline | fails: no action allowlist for nine roles; skills refused to new roles |

Later layers (stage gates, runtime, tests) stay hidden until these pass.
