# PR #35 / Issue #33 (`INT-01`) Remediation Report

Branch: `fix/pr-35-int-01-remediation` (based on `feat/int-01-integrations` / PR #35)  
Issue: `#33` (`INT-01`)

## 1. Six Review Findings Disposition

| Finding | File(s) Changed | Summary of Remediation | Status |
| --- | --- | --- | --- |
| **1 — Approval enforcement** | `integrations/base.py`, `integrations/registry.py` | Fail-closed when no approval verifier/record is present; validates APR-* records via existing `ApprovalService` (schema, authority, scope, expiry, binding); rejects reused approvals; distinguishes `allowed`, `denied`, `approval_missing`, `approval_invalid`. | **PASS** (mock-verified) |
| **2 — Runtime agent integration** | `integrations/bootstrap.py`, `integrations/__init__.py` | Single `bootstrap_integrations()` entry point instantiates and registers all 4 adapters into one canonical `ToolRegistry`; `IntegrationRuntime.execute_tool()` propagates `ExecutionContext` (`agent_id`, `task_id`, `correlation_id`) through the governed execution chain. | **PASS** (mock-verified) |
| **3 — Etsy OAuth lifecycle** | `integrations/etsy/adapter.py` | Built-in OAuth 2.0 `POST` refresh_token exchange against configured `token_url`, token rotation + optional `token_store` persistence, `threading.Lock` double-checked locking against concurrent refresh races, redacted error messages, malformed/revoked/5xx handling. Read-only Phase 1 preserved. | **PARTIAL** (mock-verified; live Etsy OAuth credentials pending) |
| **4 — Durable audit trail** | `integrations/audit.py`, `integrations/registry.py`, `core/config.py` | Append-only `JsonlAuditStore` (`0o600`, fsync on write), SHA-256 chain verification on reload, tampering detection, consumed-approval reload, fail-loudly on persistence failure, optional `PP_INTEGRATION_AUDIT_LOG_PATH`. | **PASS** (verified across simulated restarts) |
| **5 — CI trigger configuration** | `.github/workflows/ci.yml` | Updated `pull_request.branches` to `["main", "feat/cos-baseline", "feat/*"]` and `push.branches` to `["main", "feat/cos-baseline", "feat/*", "fix/*"]`; added explicit integration/security pytest step. | **PASS** (config verified; GitHub Actions run pending push) |
| **6 — Playwright navigation security** | `integrations/playwright/adapter.py` | Blocks `localhost`, loopback, private, link-local, multicast, reserved IPs, direct/alternate IP literals, and non-HTTP(S) schemes; validates DNS-resolved IPs (re-checked on every redirect hop and final URL) to mitigate DNS rebinding and internal redirects. | **PASS** (mock-verified; live browser runner pending) |

## 2. Outstanding Limitations & Owner-Input Register

| Item | Classification | Owner Action Needed |
| --- | --- | --- |
| Live Etsy Open API v3 OAuth credentials & shop ID | **BLOCKED** | Provide credentials/scopes (Phase 1 remains read-only). |
| Live Canva MCP connector endpoint & account permissions | **BLOCKED** | Connect Canva MCP to verify live tool schemas. |
| Live ProfitTree MCP server endpoint & tool schemas | **BLOCKED** | Connect ProfitTree MCP to verify live tool schemas. |
| Live Playwright browser runtime | **BLOCKED** | Attach sandboxed Playwright browser runner when enabling live research. |
| Live GitHub Actions CI run on `fix/pr-35-int-01-remediation` | **PARTIAL** | Approve push to remote when ready. |

## 3. Legacy-Code Disposition

- Zero duplicate registries or competing integration adapters introduced.
- Existing `PluginRegistry` remains unified under `ToolRegistry`.
- Existing `ApprovalService` and `ValidationService` reused directly.
- Original agent hierarchy is unchanged.
