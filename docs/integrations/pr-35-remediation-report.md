# PR #35 / Issue #33 (`INT-01`) Security Remediation Report

> **Historical record.** Kept for audit; not instructions.

Branch: `feat/int-01-integrations`  
Issue: `#33` (`INT-01`)

## 1. Acceptance Matrix (6 Follow-Up Findings)

| Finding | Classification | Summary of Fix & Evidence | Remaining Limitations / Owner Input |
| --- | --- | --- | --- |
| **1 — Etsy API authentication** | **PASS** (mock-verified) / **BLOCKED** (live) | `integrations/etsy/adapter.py` now validates and sends `x-api-key: keystring:shared_secret`, rejects missing/malformed `ETSY_API_KEY` or `ETSY_SHARED_SECRET`, redacts combined and individual credentials, and remains strictly read-only. Verified by `test_finding_1_etsy_api_key_header_format_and_validation`. | Live Etsy API verification requires owner-supplied credentials. |
| **2 — Trusted approval provenance** | **PASS** (mock-verified) | `integrations/registry.py` no longer trusts caller-supplied `request.approval_record` or arbitrary IDs. It requires an authoritative `approval_loader`, rejects mismatches/tampering, fails closed on loader unavailability or exceptions, checks replay, and enforces explicit `required_authority="owner"` for `canva.create_design` via existing `ApprovalService`. Verified by `test_finding_2_trusted_approval_provenance_and_owner_authority`. | Live approval store wiring pending production deployment backend. |
| **3 — Playwright SSRF at connection level** | **PASS** (mock-verified) / **BLOCKED** (live) | `integrations/playwright/adapter.py` enables DNS validation by default (`_default_dns_resolver`), rejects localhost/loopback/private/link-local/multicast/reserved/non-global IPs and alternate numeric/hex IP literals, and passes `request_guard=self._validate_url` into `BrowserRunner.fetch()` so redirects/sub-requests are blocked before connection. Verified by `test_finding_3_playwright_*`. | Live browser runtime must wire `request_guard` into Playwright `page.route(...)` / navigation hooks. |
| **4 — Actual runtime integration** | **PARTIAL** | Repository is currently a Python library (no daemon/server `main.py`). `integrations/bootstrap.py` is the single canonical bootstrap registering all 4 providers into `ToolRegistry` with production invariants (`require_durable_audit=True`, mandatory DNS validation, no `approval_checker` bypass). Verified by `test_finding_4_production_bootstrap_and_end_to_end`. | No long-running application server entrypoint exists yet in this repo. |
| **5 — Etsy OAuth token persistence** | **PARTIAL** (adapter safe) / **BLOCKED** (vault) | `integrations/etsy/adapter.py` now persists rotated tokens via `token_store` **before** committing in-memory state and raises `IntegrationUnavailableError` on failure (verified by `test_finding_5_etsy_oauth_rotation_and_persistence_failure`). No plaintext token storage was introduced. | **Owner decision required:** choose an encrypted secret store / KMS (e.g., GCP Secret Manager, Vault, OS keyring) for durable OAuth token rotation. |
| **6 — Audit durability & integrity** | **PASS** (local durability) / **PARTIAL** (external WORM) | `integrations/audit.py` and `integrations/registry.py` serialize concurrent writes with `threading.Lock`, make `audit_store` mandatory when `environment == "production"`, verify SHA-256 chain on load, and detect modified/deleted/reordered/truncated records (`test_finding_6_concurrent_audit_chain_and_tamper`). | **Trust boundary:** a local hash chain does not stop an attacker with full write access to rewrite the entire file and recompute hashes. External append-only/WORM storage is required for full tamper-resistance. |

## 2. Legacy & Architecture Integrity

- Original agent hierarchy is unchanged.
- Single canonical `ToolRegistry` wraps `PluginRegistry` discovery and all 4 provider adapters.
- Existing `ApprovalService` and `ValidationService` are reused directly (no duplicate frameworks).
- Etsy remains strictly **read-only**.
- No paid dependencies or plaintext token storage introduced.
