# Phonics Planet Agents

Technical instruction manual, agent definitions, reusable skills, JSON Schema Draft 2020-12 contracts, governance enforcement, and Google Drive memory interface for the **Phonics Planet** multi-agent business operating system.

## Architecture Separation

| Environment | Responsibility |
| :--- | :--- |
| **Google Drive (`Phonics Planet OS/`)** | Single authoritative persistent business memory, Business Constitution, knowledge base, active initiatives, decisions, and deliverables. |
| **GitHub (`Phonics-Planet-Agents-`)** | Agent definitions, skills, workflows, JSON Schemas, governance enforcement, and validation tests. **Zero live business data or credentials.** |
| **Local Workspace** | Temporary execution, analysis, draft preparation, and synthetic testing. |

## Development & Stabilization Status

- **Current Branch:** `feat/architecture-stabilization` (local incremental build; not pushed to remote without owner approval)
- **Operational Readiness:** *In stabilization & synthetic verification* — not classified as operationally ready until all workstreams and synthetic failure tests pass and owner-required GitHub/Drive gates are resolved.

### Phase 1 Roster
- **Orchestrator:** [`agents/chief-of-staff/`](./agents/chief-of-staff/)
- **Specialists (5):**
  1. [`agents/customer-intelligence/`](./agents/customer-intelligence/)
  2. [`agents/product-innovation/`](./agents/product-innovation/)
  3. [`agents/seo-marketplace/`](./agents/seo-marketplace/)
  4. [`agents/aeo-brand-authority/`](./agents/aeo-brand-authority/)
  5. [`agents/faceless-marketing/`](./agents/faceless-marketing/)
- **Independent On-Demand Skill:** [`skills/educational-quality-assurance/`](./skills/educational-quality-assurance/)

## Quick Validation

```bash
.venv/bin/pytest
```

## System Inventory

```bash
python scripts/validation/system_inventory.py --out outputs/system-inventory
```

Writes `inventory.json`, `graph.json` and `findings.json`. Findings are review leads, not deletion approval. See the [integrity audit](./docs/architecture/sys-01-system-integrity-audit.md).

See [`AGENTS.md`](./AGENTS.md) for the canonical 8-level instruction precedence hierarchy and [`governance/technical-guardrails.md`](./governance/technical-guardrails.md) for non-negotiable guardrails.
