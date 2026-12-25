# Phonics Planet Agents

Technical instruction manual, agent definitions, reusable skills, JSON Schema Draft 2020-12 contracts, governance enforcement, and Google Drive memory interface for the **Phonics Planet** multi-agent business operating system.

## Architecture Separation

| Environment | Responsibility |
| :--- | :--- |
| **Google Drive (`Phonics Planet OS/`)** | Single authoritative persistent business memory, Business Constitution, knowledge base, active initiatives, decisions, and deliverables. |
| **GitHub (`Phonics-Planet-Agents-`)** | Agent definitions, skills, workflows, JSON Schemas, governance enforcement, and validation tests. **Zero live business data or credentials.** |
| **Local Workspace** | Temporary execution, analysis, draft preparation, and synthetic testing. |

## Operational & Governance Status

- **Repository Model:** Protected `main` branch recommended (pending owner consolidation and branch-protection setup; all agent changes developed on isolated feature branches without unapproved remote pushes).
- **Operational Readiness:** *Controlled Business Pilot Ready (Pending Owner GitHub & Pilot Sign-Off)* — runtime governance enforcement, Drive memory controls, QA gates, and automated control tests verified; live Drive writes, live listing edits, and paid spend remain gated by explicit Level 3 Owner Approval.
## Documentation

- [System design](./docs/architecture/system-overview.md): the authoritative description, including known gaps.
- [Documentation map](./docs/README.md): which documents are current.

## Status

Synthetic tests only. Live Drive rollout needs owner approval; see the system design.

### Core Workforce Roster
- **Orchestrator:** [`agents/chief-of-staff/`](./agents/chief-of-staff/)
- **Specialists (5):**
  1. [`agents/customer-intelligence/`](./agents/customer-intelligence/)
  2. [`agents/product-innovation/`](./agents/product-innovation/)
  3. [`agents/seo-marketplace/`](./agents/seo-marketplace/)
  4. [`agents/aeo-brand-authority/`](./agents/aeo-brand-authority/)
  5. [`agents/faceless-marketing/`](./agents/faceless-marketing/)
- **Target hierarchy (built, switched off):** nine roles with status `planned`. Every service refuses them until the owner approves the switch.
  - [`agents/product-director/`](./agents/product-director/), [`agents/independent-qa/`](./agents/independent-qa/)
  - [`agents/opportunity-intelligence/`](./agents/opportunity-intelligence/), [`agents/instructional-intelligence/`](./agents/instructional-intelligence/), [`agents/product-architect/`](./agents/product-architect/), [`agents/seo-aeo-listing-optimizer/`](./agents/seo-aeo-listing-optimizer/), [`agents/performance-analyst/`](./agents/performance-analyst/)
  - Phase 2 only: [`agents/development/`](./agents/development/), [`agents/content-distribution/`](./agents/content-distribution/)
- **Independent On-Demand Skill:** [`skills/educational-quality-assurance/`](./skills/educational-quality-assurance/)

## Quick Validation

```bash
pip install -e ".[dev]"
```

```bash
pytest && python scripts/validation/validate_repo.py && ruff check .
```

## Integrity Gate

```bash
python scripts/validation/validate_repo.py
```

Exits 1 on any critical or high finding. Medium findings print as warnings. Each line is `LEVEL: RULE severity path:line: message`, then the fix.

```bash
python scripts/validation/validate_repo.py --format json --out /tmp/integrity.json
```

JSON holds `passed`, `summary`, `waived` and `findings` (`rule`, `severity`, `path`, `line`, `message`, `remediation`, `waived`). Rules are in [`core/findings.py`](./core/findings.py); exceptions in [`governance/integrity-exceptions.yaml`](./governance/integrity-exceptions.yaml).

## System Inventory

```bash
python scripts/validation/system_inventory.py --out outputs/system-inventory
```

Writes `inventory.json`, `graph.json` and `findings.json`. Findings are review leads, not deletion approval. See the [integrity audit](./docs/architecture/sys-01-system-integrity-audit.md).

See [`AGENTS.md`](./AGENTS.md) for the canonical 8-level instruction precedence hierarchy and [`governance/technical-guardrails.md`](./governance/technical-guardrails.md) for non-negotiable guardrails.
