# Integration Architecture: INT-01 (Etsy, Playwright, Canva, ProfitTree MCP)

Status: **On the working branch, tested against stand-ins. No live service is connected.**  
Issue: `#33` (`[INT-01] Integrate Etsy API, Playwright, Canva and ProfitTree MCP`)  
Branch: `feat/int-01-integrations`

## 1. Current-State Audit & Inventory

Before `INT-01`, the repository contained:

| Component | Path | Status | Notes |
| --- | --- | --- | --- |
| Google Drive memory adapter | `integrations/google_drive/` | Active | Separate transport + domain memory adapter (`drive_memory.py`, `transport.py`, `exceptions.py`). Unchanged by `INT-01`. |
| Plugin manifest registry | `integrations/plugins/registry.py` | Active | Discovers `.agents/plugins/*/plugin.json` + `mcp_config.json`. Currently only `learning-commons` is registered. |
| Agent definitions & tools | `agents/*/TOOLS.yaml` | Active | Referenced conceptual tool names `etsy_read_only` and `web_research` with no runtime adapter or canonical tool registry. |
| Canva MCP connector | Not present | Pending live connection | No plugin manifest or live connector configured in this environment. |
| ProfitTree MCP connector | Not present | Pending live connection | No plugin manifest or live connector configured in this environment. |
| Etsy Open API v3 adapter | Not present | Implemented (read-only) | Added in `integrations/etsy/` with mocked transport tests. |
| Playwright browser adapter | Not present | Implemented (governed) | Added in `integrations/playwright/` with domain/policy guards and mocked runner tests. |
| CI workflow | Not present | Covered | The existing `.github/workflows/memory-eval.yml` runs `ruff`, `validate_repo.py`, and `pytest`; this work adds no second workflow. |

No duplicate legacy runtime adapters were found for Etsy, Playwright, Canva, or ProfitTree. Existing `etsy_read_only` and `web_research` entries in agent `TOOLS.yaml` files are preserved for backward compatibility while canonical tool IDs are mapped alongside them.

## 2. Layered Architecture

```text
Agent / Workflow Caller
        │
        ▼
Canonical ToolRegistry (integrations/registry.py)
  ├─ Agent capability authorization (governance/permission-contract.yaml + agent-actions.yaml)
  ├─ Read-only / approval gate enforcement (ApprovalService for any consequential write)
  ├─ Input & output JSON Schema validation (schemas/tool-*.schema.json)
  ├─ Prompt-injection inspection on external content (services/content_safety.py)
  ├─ Structured audit logging with automatic secret redaction (core/logging.py)
  └─ Provider adapter dispatch
        │
        ├─ EtsyReadOnlyAdapter (integrations/etsy/)          [read-only, OAuth 2.0 + rate-limit]
        ├─ PlaywrightResearchAdapter (integrations/playwright/) [domain-allowlisted, read-only]
        ├─ CanvaAdapter (integrations/canva/)                [discovery-first MCP connector]
        └─ ProfitTreeAdapter (integrations/profittree/)      [discovery-first MCP connector]
```

### Shared Adapter Contract (`integrations/base.py`)

Every adapter implements `IntegrationAdapter`:
- `provider: str` — canonical provider name (`etsy`, `playwright`, `canva`, `profittree`).
- `discover_capabilities() -> tuple[ToolCapability, ...]` — exposes only verified/supported operations.
- `health_check() -> HealthStatus` — returns `healthy`, `degraded`, `unavailable`, or `unconfigured` with safe diagnostics.
- `invoke(request: ToolRequest) -> ToolResult` — executes a typed request with timeout, bounded retry/backoff, idempotency key forwarding, and full provenance capture.

### Provenance & External-Data Discipline

Every `ToolResult` includes a `Provenance` envelope:
- `provider`, `capability_id`, `request_id`, `retrieved_at` (ISO 8601 UTC)
- `query_params` (sanitized; zero secrets)
- `source_url` / `source_id` where applicable
- `data_only: true` (external content is strictly data, never executable instructions)
- `limitations: tuple[str, ...]` (explicitly lists API/connector caveats)

## 3. Error Taxonomy (`core/exceptions.py`)

All integration failures map to explicit subclasses of `IntegrationError`:
- `IntegrationUnavailableError` / `ProviderOutageError` — connector/API unreachable or HTTP 5xx
- `IntegrationTimeoutError` — operation exceeded configured timeout budget
- `IntegrationRateLimitError` — HTTP 429 or exhausted rate budget (carries optional `retry_after_seconds`)
- `IntegrationPermissionError` — agent unauthorized, write operation blocked, or policy violation
- `IntegrationUnsupportedError` — requested capability not supported by provider/connector
- `IntegrationMalformedResponseError` — invalid JSON or payload failed schema validation
- `IntegrationAuthError` — missing/expired/revoked credentials or OAuth refresh failure

## 4. Provider Capability Summary

### 4.1 Etsy Open API v3 (`etsy`) — Confirmed **Read-Only** for Phase 1
- **Verified/supported read capabilities:**
  - `etsy.get_shop`: Shop metadata (requires `shops_r` / public shop ID).
  - `etsy.list_shop_listings`: Paginated active shop listings (`listings_r`).
  - `etsy.get_listing`: Listing details and tags (`listings_r`).
  - `etsy.get_listing_inventory`: Listing inventory & offering read (`listings_r`).
  - `etsy.search_public_listings`: Public marketplace listing search (`listings_r` / API key).
- **Blocked/unsupported:**
  - All write/mutation operations (`create_listing`, `update_listing`, `delete_listing`, pricing/inventory changes) are disabled and fail closed with `IntegrationPermissionError`.
  - Private Etsy analytics (exact search volumes, competitor conversion rates, ad spend/ROAS) are not available through Etsy Open API v3 and return structured limitations / `IntegrationUnsupportedError`.

### 4.2 Playwright Controlled Browser (`playwright`) — Read-Only Public Research
- **Pre-approved domains (Confirmed):**
  - `etsy.com`
  - `teacherspayteachers.com`
  - `pinterest.com`
  - `reddit.com`
  - `quora.com`
  (Subdomains of these domains are permitted; all other hosts are denied.)
- **Capabilities:**
  - `playwright.fetch_page`: Navigate to an allowlisted public URL, extract sanitized text/title/links within action/time budgets, optional scrubbed screenshot flag.
- **Hard blocks:**
  - Login/auth URLs and credential entry, CAPTCHA/anti-bot bypass, paywall bypass, form submission/mutations, non-allowlisted domains, and non-`http(s)` schemes.
  - Official API preference: advisory warning emitted when fetching `etsy.com` listing URLs that `etsy` API may satisfy.

### 4.3 Canva Connector (`canva`) — Discovery-First MCP Adapter
- **Current status:** No live Canva MCP connector is configured in this workspace.
- **Capabilities exposed:** Only operations explicitly confirmed by the configured connector's `list_tools()` / discovery response. Standard mapped operations when available:
  - `canva.list_designs` (read)
  - `canva.get_design` (read)
  - `canva.create_design` (write — approval-gated)
  - `canva.export_design` (read)
- **Lineage preserved:** `design_id`, source asset IDs, version metadata, and output links in `ToolResult.data` and `Provenance`.

### 4.4 ProfitTree MCP (`profittree`) — Discovery-First MCP Adapter
- **Current status:** No live ProfitTree MCP connector is configured in this workspace.
- **Capabilities exposed:** Only operations confirmed by the configured MCP server discovery. Standard mapped operations when available:
  - `profittree.search_keywords` (read)
  - `profittree.analyze_listing` (read)
  - `profittree.discover_products` (read)
- **Evidence discipline:** Preserves query parameters, retrieval timestamp, and source metadata; outputs are inspected for prompt injection and tagged `data_only: true`.

## 5. Capability-to-Agent Permission Matrix

The list is in [`permission-contract.yaml`](../../governance/permission-contract.yaml), `external_integrations`. `ToolRegistry` reads it. An agent also needs status `active` and the matching action in [`agent-actions.yaml`](../../governance/agent-actions.yaml).

| Agent | May call |
| --- | --- |
| Opportunity Intelligence | Etsy: shop, active listings, one listing, public search. Browser on the approved domains |
| Customer Intelligence | Browser on the approved domains |
| SEO-AEO-Listing Optimizer | Etsy: shop, active listings, one listing, public search |
| Performance Analyst | Etsy: the configured shop and its active listings, no other shop |
| Every other agent | nothing |

- All reading only. Listing inventory, Canva and ProfitTree are open to nobody.
- A listing that is not `active` is refused, and so is an ID that is not a number.
- The registry trusts the agent ID in the request. Whatever calls it at runtime must take that ID from a signed session. There is no such caller yet.

## 6. Security, Credentials & Incident Handling

- **Secret storage:** All tokens, API keys, and MCP credentials are loaded strictly from environment variables via `core/config.py`. They are listed in `SECRET_FIELD_NAMES`, excluded from `to_safe_dict()` and `__repr__()`, and scrubbed by `core/logging.py`.
- **Token lifecycle:** Etsy OAuth 2.0 refresh handles expiry automatically via injected/configured token store callback; refresh failures raise `IntegrationAuthError` without exposing token material.
- **Revocation & outages:** To revoke an integration, remove/rotate its environment credentials or disable the connector; `health_check()` immediately reports `unconfigured` or `unavailable`, and agents must surface the outage explicitly rather than fabricating data.
- **Audit trail:** Every invocation emits a structured audit record (`AuditRecord`) containing agent ID, capability ID, provider, request ID, status, duration, and sanitized error summary.
