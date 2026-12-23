# Legacy Code Review & Acceptance Report — INT-01 (`#33`)

> **Historical record.** Kept for audit; not instructions.

Status: **Implemented & Verified (Mocked/Discovery-First; Live Connectors Pending)**  
Branch: `feat/int-01-integrations`

## 1. Legacy & Duplicate Integration Review

| Path | Classification | Status | Notes |
| --- | --- | --- | --- |
| `integrations/google_drive/` | Existing active memory adapter | Retained (unchanged) | Governs Google Drive OS memory; outside INT-01 provider scope. |
| `integrations/plugins/registry.py` | Existing plugin manifest registry | Retained & unified | Bridged into `ToolRegistry.list_plugins()` and `ToolRegistry.discover_all()` — no competing registry. |
| `.agents/plugins/learning-commons/` | Existing MCP plugin | Retained (unchanged) | Discovered automatically via `ToolRegistry.discover_all()`. |
| `agents/*/TOOLS.yaml` (`etsy_read_only`, `web_research`) | Conceptual tool entries | Retained alongside canonical IDs | Preserved for backward compatibility; `canonical_integrations.capabilities` added and validated in CI. |
| Duplicate Etsy/Playwright/Canva/ProfitTree adapters | None existed | N/A | Zero legacy duplicate runtime adapters found; `validate_external_integrations()` now blocks unexpected directories under `integrations/`. |

## 2. PRD Acceptance Criteria Summary

| # | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Four providers registered via one canonical registry | Done | `integrations/registry.py` (`ToolRegistry` bridging `PluginRegistry`) |
| 2 | Common adapter contract | Done | `integrations/base.py` (`IntegrationAdapter`) |
| 3 | Discoverable provider capabilities | Done | `discover_capabilities()`, `list_capabilities()`, `discover_all()` |
| 4–5 | Agent-level authorization enforced; unauthorized rejected | Done | `DEFAULT_CAPABILITY_PERMISSIONS`, `permission-contract.yaml`, `agents/*/TOOLS.yaml`, `validate_repo.py` drift check |
| 6 | Credentials excluded from logs and responses | Done | `core/config.py` redaction + `ToolRegistry` error-path secret-redaction test |
| 7 | Owner approval enforced for consequential writes | Done | `approval_checker` gate in `ToolRegistry`; Etsy writes strictly disabled |
| 8 | Etsy OAuth & authorized API operations | Mock-verified / Live pending | `EtsyReadOnlyAdapter` tested (read-only, 401 refresh, pagination, 429/timeout/503); live OAuth creds pending |
| 9 | Playwright domain & action restrictions | Done (mock-verified) | Pre-approved allowlist (`etsy.com`, `teacherspayteachers.com`, `pinterest.com`, `reddit.com`, `quora.com`), auth/CAPTCHA/paywall/mutation blocks |
| 10–11 | Canva & ProfitTree verified against actual connectors | Discovery-first / Live pending | Adapters expose only verified MCP tools with lineage & data-only provenance; live connectors pending |
| 12 | Responses validated & traceable | Done | Draft 2020-12 schemas + `Provenance` + `AuditRecord` SHA-256 chain (`verify_audit_chain()`) |
| 13–15 | Failure/retry, workflow & CI tests pass | Done | `pytest`, `validate_repo.py`, `ruff check .`, `.github/workflows/memory-eval.yml` |
| 16 | Legacy duplicates removed or documented | Done | Documented above; enforced by `validate_external_integrations()` |
| 17 | Existing memory/orchestration/governance regression-tested | Done | Full pytest suite passes |

## 3. Pending Owner-Supplied External Inputs

- Live Etsy OAuth credentials & shop ID (Phase 1 confirmed read-only).
- Live Canva MCP connector endpoint & credentials.
- Live ProfitTree MCP server endpoint & tool schemas.
- Runtime Playwright browser binary when enabling live public research.
