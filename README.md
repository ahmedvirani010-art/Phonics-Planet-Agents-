# Phonics Planet Agents

Technical instruction manual, agent definitions, reusable skills, data schemas, and governance contracts for the **Phonics Planet** multi-agent business operating system.

## Architecture Separation

| Environment | Responsibility |
| :--- | :--- |
| **GitHub (`Phonics-Planet-Agents-`)** | Agent definitions, skills, workflows, JSON Schemas, validation scripts, and technical governance. |
| **Google Drive (`Phonics Planet OS/`)** | Authoritative persistent business memory, Constitution, knowledge base, active initiatives, decisions, and deliverables. |
| **Local Workspace** | Temporary execution, analysis, draft preparation, and validation. |

## Current Build Status (Incremental)

- [x] **Step 1:** Repository foundations (`AGENTS.md`, `governance/`) & **Chief of Staff (`agents/chief-of-staff/`)** baseline *(in progress)*
- [ ] **Step 2:** Core JSON Schemas (`schemas/`) & validation scripts (`scripts/validation/`)
- [ ] **Step 3+:** Phase 1 specialist agents added one by one (`customer-intelligence`, `product-innovation`, `seo-marketplace`, `aeo-brand-authority`, `faceless-marketing`)

See [`AGENTS.md`](./AGENTS.md) for repository-level operating rules and instruction precedence.
