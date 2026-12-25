# External Integrations Setup, Operations & Validation Report (`INT-01`)

## 1. Environment Variables & Secrets

All credentials are loaded exclusively via environment variables in `core/config.py`. Never commit secrets to Git, logs, prompts, or agent-visible outputs.

| Integration | Env Variable | Secret? | Default / Notes |
| --- | --- | --- | --- |
| Etsy Open API v3 | `ETSY_API_KEY` | Yes | Required for Etsy API requests |
| Etsy Open API v3 | `ETSY_SHARED_SECRET` | Yes | Required together with `ETSY_API_KEY`. One without the other is refused |
| Etsy Open API v3 | `ETSY_ACCESS_TOKEN` | Yes | Required for private shop reads (`shops_r`, `listings_r`) |
| Etsy Open API v3 | `ETSY_REFRESH_TOKEN` | Yes | Used by token refresher on 401 expiry |
| Etsy Open API v3 | `ETSY_SHOP_ID` | No | Default shop ID for `etsy.get_shop` / `list_shop_listings` |
| Etsy Open API v3 | `ETSY_API_BASE_URL` | No | `https://openapi.etsy.com/v3` |
| Etsy Open API v3 | `ETSY_TOKEN_URL` | No | `https://api.etsy.com/v3/public/oauth/token` |
| Playwright | `PP_PLAYWRIGHT_HEADLESS` | No | `true` |
| Playwright | `PP_PLAYWRIGHT_TIMEOUT_SECONDS` | No | `30` (1–300) |
| Playwright | `PP_PLAYWRIGHT_MAX_ACTIONS` | No | `15` (1–100) |
| Playwright | `PP_PLAYWRIGHT_ALLOWED_DOMAINS` | No | `etsy.com,teacherspayteachers.com,pinterest.com,reddit.com,quora.com`. May only be narrowed |
| Canva MCP | `CANVA_MCP_URL` | No | Pending connector setup |
| Canva MCP | `CANVA_API_TOKEN` | Yes | Pending connector setup |
| ProfitTree MCP | `PROFITTREE_MCP_URL` | No | Pending connector setup |
| ProfitTree MCP | `PROFITTREE_API_TOKEN` | Yes | Pending connector setup |

## 2. Capability Status Report

| Provider | Supported (Implemented & Mock-Tested) | Blocked / Unsupported | Pending Live Verification |
| --- | --- | --- | --- |
| **Etsy** | `etsy.get_shop`, `etsy.list_shop_listings`, `etsy.get_listing`, `etsy.get_listing_inventory`, `etsy.search_public_listings` | All write/mutation ops (Phase 1 is read-only); private search volume & competitor conversion rates | Live Etsy OAuth app credentials & shop ID |
| **Playwright** | `playwright.fetch_page` on pre-approved public domains (`etsy.com`, `teacherspayteachers.com`, `pinterest.com`, `reddit.com`, `quora.com`) | Non-allowlisted domains, non-HTTP(S), auth/login paths, CAPTCHAs/paywalls, form mutations | Runtime browser binary attachment when executing live |
| **Canva** | Discovery-first adapter mapping `list_designs`, `get_design`, `export_design`, `create_design` (approval-gated) with lineage preservation | Any operation not exposed by connected MCP toolset | Live Canva MCP connector endpoint & credentials |
| **ProfitTree** | Discovery-first adapter mapping `search_keywords`, `analyze_listing`, `discover_products` with evidence provenance | Any operation not exposed by connected MCP server | Live ProfitTree MCP server endpoint & credentials |

## 3. Troubleshooting & Incident Handling

- **`unconfigured` health status:** Expected when credentials/connectors are not attached in the environment. Agents must report the integration as unavailable instead of guessing data.
- **401 / `IntegrationAuthError`:** Etsy token expired or revoked. Verify `ETSY_REFRESH_TOKEN` and `token_refresher`, or re-authorize OAuth with least-privilege scopes (`shops_r`, `listings_r`).
- **429 / `IntegrationRateLimitError`:** Adapter respects `Retry-After` and applies bounded exponential backoff before failing closed.
- **Playwright `IntegrationPermissionError`:** Confirm URL is `https://` on a pre-approved domain and is not a login/checkout/CAPTCHA/paywall page.
- **Credential revocation:** Unset or rotate the affected env var immediately; `AppConfig` and `health_check()` reflect the change on restart without leaving cached secrets in logs.
