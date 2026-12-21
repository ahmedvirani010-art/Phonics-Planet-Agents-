"""Remediation verification tests for PR #35 / Issue #33 (all 6 review findings)."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import yaml

from core.config import REPO_ROOT, load_config
from core.exceptions import (
    IntegrationAuthError,
    IntegrationError,
    IntegrationPermissionError,
    IntegrationUnavailableError,
)
from core.execution_context import ExecutionContext
from integrations.audit import JsonlAuditStore
from integrations.base import ToolRequest
from integrations.bootstrap import bootstrap_integrations
from integrations.canva import CanvaAdapter
from integrations.etsy import EtsyHttpResponse, EtsyReadOnlyAdapter
from integrations.playwright import BrowserFetchResult, PlaywrightResearchAdapter
from integrations.registry import ToolRegistry


def _make_approval(
    approval_id: str = "APR-000101",
    *,
    status: str = "approved",
    scope: str = "draft_preparation",
    approved_by: str = "owner",
    expires_delta: timedelta = timedelta(hours=2),
    binding: dict[str, Any] | None = None,
) -> dict[str, Any]:
    now = datetime.now(UTC)
    return {
        "id": approval_id,
        "schema_version": "1.1.0",
        "record_version": 1,
        "title": f"Test approval {approval_id}",
        "status": status,
        "owner": "owner",
        "approval_status": "approved" if status == "approved" else "pending_owner_approval",
        "created_at": now.isoformat().replace("+00:00", "Z"),
        "updated_at": now.isoformat().replace("+00:00", "Z"),
        "created_by": "agent-chief-of-staff",
        "evidence_refs": [],
        "related_records": [],
        "scope": scope,
        "authority_tier": "level_2",
        "target_record_id": "INIT-0001",
        "target_record_version": 1,
        "approved_by": approved_by,
        "expires_at": (now + expires_delta).isoformat().replace("+00:00", "Z"),
        "binding_metadata": binding
        or {
            "agent_id": "agent-product-innovation",
            "capability_id": "canva.create_design",
            "provider": "canva",
        },
    }


@dataclass
class _FakeMcp:
    connected: bool
    tools: tuple[str, ...]
    responses: dict[str, Any]

    def is_connected(self) -> bool:
        return self.connected

    def list_tools(self) -> tuple[str, ...]:
        return self.tools

    def call_tool(
        self, tool_name: str, arguments: dict[str, Any], *, timeout_seconds: float
    ) -> dict[str, Any]:
        return self.responses[tool_name]


class _FakeEtsyTransport:
    def __init__(self, handler) -> None:
        self._handler = handler
        self.calls: list[tuple[str, str, dict[str, str], dict[str, Any] | None]] = []
        self._lock = threading.Lock()

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str],
        params: dict[str, Any] | None = None,
        timeout_seconds: float = 30.0,
    ) -> EtsyHttpResponse:
        with self._lock:
            self.calls.append((method, url, dict(headers), dict(params) if params else None))
        return self._handler(method, url, headers, params)


class _FakeBrowserRunner:
    def __init__(self, result: BrowserFetchResult) -> None:
        self._result = result

    def is_available(self) -> bool:
        return True

    def fetch(
        self,
        url: str,
        *,
        max_actions: int,
        timeout_seconds: float,
        headless: bool,
        capture_screenshot: bool,
    ) -> BrowserFetchResult:
        return self._result


# ---------------------------------------------------------------------------
# Finding 1 — Fail-closed approval verification
# ---------------------------------------------------------------------------
def test_finding_1_approval_fails_closed_and_validates_lifecycle() -> None:
    canva = CanvaAdapter(
        client=_FakeMcp(
            connected=True,
            tools=("get_design", "create_design"),
            responses={
                "get_design": {"design_id": "DAG1", "version": 1},
                "create_design": {"design_id": "DAG2", "version": 1},
            },
        )
    )
    registry = ToolRegistry()
    registry.register(canva)

    # Read-only operation does not require approval.
    read_res = registry.invoke(
        ToolRequest("canva.get_design", "agent-product-innovation", {"design_id": "DAG1"})
    )
    assert read_res.status == "ok"

    # Missing approval -> approval_missing
    with pytest.raises(IntegrationPermissionError):
        registry.invoke(ToolRequest("canva.create_design", "agent-product-innovation", {}))
    assert registry.audit_log[-1].authorization_result == "approval_missing"

    # Arbitrary approval_record_id with NO verifier/loader -> fail closed (approval_invalid)
    with pytest.raises(IntegrationPermissionError):
        registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-innovation",
                {},
                approval_record_id="APR-999999",
            )
        )
    assert registry.audit_log[-1].authorization_result == "approval_invalid"

    # Expired approval rejected
    with pytest.raises(IntegrationPermissionError):
        registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-innovation",
                {},
                approval_record=_make_approval("APR-000102", expires_delta=timedelta(minutes=-5)),
            )
        )
    assert registry.audit_log[-1].authorization_result == "approval_invalid"

    # Revoked approval rejected
    with pytest.raises(IntegrationPermissionError):
        registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-innovation",
                {},
                approval_record=_make_approval("APR-000103", status="revoked"),
            )
        )
    assert registry.audit_log[-1].authorization_result == "approval_invalid"

    # Mismatched agent binding rejected
    with pytest.raises(IntegrationPermissionError):
        registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-innovation",
                {},
                approval_record=_make_approval(
                    "APR-000104",
                    binding={
                        "agent_id": "agent-faceless-marketing",
                        "capability_id": "canva.create_design",
                        "provider": "canva",
                    },
                ),
            )
        )
    assert registry.audit_log[-1].authorization_result == "approval_invalid"

    # Valid approval succeeds once, then reuse is rejected.
    valid = _make_approval("APR-000105")
    ok_res = registry.invoke(
        ToolRequest(
            "canva.create_design",
            "agent-product-innovation",
            {"title": "Pack"},
            approval_record=valid,
        )
    )
    assert ok_res.status == "ok"
    assert registry.audit_log[-1].authorization_result == "allowed"

    with pytest.raises(IntegrationPermissionError):
        registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-innovation",
                {"title": "Replay"},
                approval_record=valid,
            )
        )
    assert registry.audit_log[-1].authorization_result == "approval_invalid"


# ---------------------------------------------------------------------------
# Finding 2 — Single runtime bootstrap & end-to-end execution path
# ---------------------------------------------------------------------------
def test_finding_2_runtime_bootstrap_end_to_end(tmp_path: Path) -> None:
    audit_path = tmp_path / "integration-audit.jsonl"
    cfg = load_config(
        {
            "ETSY_API_KEY": "test-etsy-key",
            "ETSY_ACCESS_TOKEN": "test-access",
            "ETSY_SHOP_ID": "42",
            "PP_INTEGRATION_AUDIT_LOG_PATH": str(audit_path),
        }
    )

    etsy_transport = _FakeEtsyTransport(
        lambda _m, _u, _h, _p: EtsyHttpResponse(200, {}, {"shop_id": 42, "shop_name": "PP"})
    )
    runner = _FakeBrowserRunner(
        BrowserFetchResult(
            final_url="https://www.teacherspayteachers.com/Product/CVC",
            status_code=200,
            title="CVC",
            text_excerpt="Public phonics resource.",
        )
    )
    canva = _FakeMcp(
        connected=True,
        tools=("get_design", "create_design"),
        responses={
            "get_design": {"design_id": "DAG9", "version": 2},
            "create_design": {"design_id": "DAG10", "version": 1},
        },
    )
    pt = _FakeMcp(
        connected=True,
        tools=("search_keywords",),
        responses={"search_keywords": {"keywords": [{"term": "cvc"}]}},
    )

    runtime = bootstrap_integrations(
        cfg,
        etsy_transport=etsy_transport,
        playwright_runner=runner,
        playwright_dns_resolver=lambda _h: ["93.184.216.34"],
        canva_client=canva,
        profittree_client=pt,
    )

    assert runtime.registry.list_providers() == ("canva", "etsy", "playwright", "profittree")
    seo_caps = {c.capability_id for c in runtime.discover_for_agent("agent-seo-marketplace")}
    assert "etsy.get_shop" in seo_caps
    assert "profittree.search_keywords" in seo_caps
    assert "canva.create_design" not in seo_caps

    ctx = ExecutionContext(agent_id="agent-seo-marketplace", task_id="TASK-E2E-1")
    etsy_res = runtime.execute_tool(ctx, "etsy.get_shop")
    assert etsy_res.data["shop_name"] == "PP"

    pw_res = runtime.execute_tool(
        ctx, "playwright.fetch_page", {"url": "https://www.teacherspayteachers.com/Product/CVC"}
    )
    assert pw_res.status == "ok"

    pt_res = runtime.execute_tool(ctx, "profittree.search_keywords", {"query": "cvc"})
    assert pt_res.provenance.data_only is True

    # Unauthorized capability via runtime bootstrap
    with pytest.raises(IntegrationPermissionError):
        runtime.execute_tool(ctx, "canva.create_design", {"title": "No"})

    # Persisted audit trail verifies cleanly after simulated restart.
    reloaded = ToolRegistry(audit_store=JsonlAuditStore(audit_path))
    assert len(reloaded.audit_log) == 4
    assert reloaded.verify_audit_chain() is True
    assert all(r.task_id == "TASK-E2E-1" for r in reloaded.audit_log)


# ---------------------------------------------------------------------------
# Finding 3 — Etsy built-in OAuth refresh, rotation, concurrency, redaction
# ---------------------------------------------------------------------------
def test_finding_3_etsy_oauth_refresh_rotation_and_concurrency() -> None:
    refresh_calls = 0
    stored: list[tuple[str, str | None, float | None]] = []

    def handler(method: str, url: str, headers: dict[str, str], params: dict[str, Any] | None):
        nonlocal refresh_calls
        if method == "POST" and url.endswith("/oauth/token"):
            refresh_calls += 1
            time.sleep(0.03)
            return EtsyHttpResponse(
                200,
                {},
                {
                    "access_token": "rotated-access-token",
                    "refresh_token": "rotated-refresh-token",
                    "expires_in": 3600,
                },
            )
        if headers.get("Authorization") == "Bearer expired-token":
            return EtsyHttpResponse(401, {}, {"error": "expired"})
        return EtsyHttpResponse(200, {}, {"shop_id": 42, "shop_name": "PP"})

    transport = _FakeEtsyTransport(handler)
    adapter = EtsyReadOnlyAdapter(
        api_key="client-key-secret",
        access_token="expired-token",
        refresh_token="initial-refresh-secret",
        shop_id="42",
        transport=transport,
        token_store=lambda a, r, e: stored.append((a, r, e)),
    )

    errors: list[Exception] = []

    def worker() -> None:
        try:
            adapter.invoke(ToolRequest("etsy.get_shop", "agent-seo-marketplace"))
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []
    assert refresh_calls == 1
    assert stored == [("rotated-access-token", "rotated-refresh-token", 3600.0)]

    # Invalid/revoked refresh token fails cleanly without leaking secrets.
    revoked_transport = _FakeEtsyTransport(
        lambda m, _u, _h, _p: (
            EtsyHttpResponse(400, {}, {"error": "invalid_grant"})
            if m == "POST"
            else EtsyHttpResponse(401, {}, {})
        )
    )
    revoked = EtsyReadOnlyAdapter(
        api_key="k-secret",
        access_token="expired-secret",
        refresh_token="revoked-secret",
        shop_id="42",
        transport=revoked_transport,
    )
    with pytest.raises(IntegrationAuthError) as exc_info:
        revoked.invoke(ToolRequest("etsy.get_shop", "agent-seo-marketplace"))
    assert "revoked-secret" not in str(exc_info.value)

    # Malformed refresh response rejected.
    malformed_transport = _FakeEtsyTransport(
        lambda m, _u, _h, _p: (
            EtsyHttpResponse(200, {}, {"not_access_token": "x"})
            if m == "POST"
            else EtsyHttpResponse(401, {}, {})
        )
    )
    malformed = EtsyReadOnlyAdapter(
        api_key="k",
        access_token="old",
        refresh_token="rt",
        shop_id="42",
        transport=malformed_transport,
    )
    with pytest.raises(IntegrationAuthError):
        malformed.invoke(ToolRequest("etsy.get_shop", "agent-seo-marketplace"))

    # OAuth endpoint outage (503) surfaces IntegrationUnavailableError.
    outage_transport = _FakeEtsyTransport(
        lambda m, _u, _h, _p: (
            EtsyHttpResponse(503, {}, {}) if m == "POST" else EtsyHttpResponse(401, {}, {})
        )
    )
    outage = EtsyReadOnlyAdapter(
        api_key="k",
        access_token="old",
        refresh_token="rt",
        shop_id="42",
        transport=outage_transport,
        max_retries=0,
    )
    with pytest.raises(IntegrationUnavailableError):
        outage.invoke(ToolRequest("etsy.get_shop", "agent-seo-marketplace"))


# ---------------------------------------------------------------------------
# Finding 4 — Durable audit trail tamper detection & persistence failure
# ---------------------------------------------------------------------------
def test_finding_4_audit_persistence_tamper_and_failure(tmp_path: Path) -> None:
    audit_path = tmp_path / "audit.jsonl"
    store = JsonlAuditStore(audit_path)
    reg = ToolRegistry(audit_store=store)
    reg.register(
        EtsyReadOnlyAdapter(
            api_key="k",
            shop_id="1",
            transport=_FakeEtsyTransport(
                lambda _m, _u, _h, _p: EtsyHttpResponse(200, {}, {"shop_id": 1})
            ),
        )
    )
    reg.invoke(ToolRequest("etsy.get_shop", "agent-seo-marketplace", task_id="T-1"))
    assert audit_path.exists()

    # Tamper with stored line -> reload MUST fail integrity verification.
    content = audit_path.read_text(encoding="utf-8").replace('"status":"ok"', '"status":"tampered"')
    audit_path.write_text(content, encoding="utf-8")
    with pytest.raises(IntegrationError, match="integrity check failed"):
        ToolRegistry(audit_store=JsonlAuditStore(audit_path))

    # Failing audit store must fail loudly.
    class _FailingStore:
        def append(self, _record) -> None:
            raise IntegrationUnavailableError("disk full")

        def load_all(self):
            return []

    failing_reg = ToolRegistry(audit_store=_FailingStore())
    failing_reg.register(
        EtsyReadOnlyAdapter(
            api_key="k",
            shop_id="1",
            transport=_FakeEtsyTransport(
                lambda _m, _u, _h, _p: EtsyHttpResponse(200, {}, {"shop_id": 1})
            ),
        )
    )
    with pytest.raises(IntegrationUnavailableError, match="disk full"):
        failing_reg.invoke(ToolRequest("etsy.get_shop", "agent-seo-marketplace"))


# ---------------------------------------------------------------------------
# Finding 5 — CI triggers cover intended PR branches
# ---------------------------------------------------------------------------
def test_finding_5_ci_workflow_triggers() -> None:
    ci_path = REPO_ROOT / ".github" / "workflows" / "ci.yml"
    wf = yaml.safe_load(ci_path.read_text(encoding="utf-8"))
    on_cfg = wf.get("on") or wf.get(True)  # PyYAML loads bare `on:` as boolean True
    pr_branches = set(on_cfg["pull_request"]["branches"])
    assert {"main", "feat/cos-baseline", "feat/*"}.issubset(pr_branches)


# ---------------------------------------------------------------------------
# Finding 6 — Playwright SSRF, IP literals, DNS rebinding, redirect chain
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://localhost/admin",
        "http://127.0.0.1/secret",
        "http://[::1]/secret",
        "http://10.0.0.1/internal",
        "http://169.254.169.254/latest/meta-data/",
        "http://2130706433/",
        "http://0x7f000001/",
        "file:///etc/passwd",
    ],
)
def test_finding_6_playwright_blocks_local_private_and_alt_ips(blocked_url: str) -> None:
    adapter = PlaywrightResearchAdapter(
        runner=_FakeBrowserRunner(
            BrowserFetchResult(
                final_url="https://www.reddit.com/r/teachers",
                status_code=200,
                title="ok",
                text_excerpt="ok",
            )
        ),
        dns_resolver=lambda _h: ["93.184.216.34"],
    )
    with pytest.raises(IntegrationPermissionError):
        adapter.invoke(
            ToolRequest("playwright.fetch_page", "agent-customer-intelligence", {"url": blocked_url})
        )


def test_finding_6_playwright_blocks_dns_rebinding_and_redirect_to_internal() -> None:
    # DNS rebinding: resolves to public IP first, then private IP on redirect check.
    calls = {"n": 0}

    def rebinding_dns(_host: str) -> list[str]:
        calls["n"] += 1
        return ["93.184.216.34"] if calls["n"] == 1 else ["10.0.0.5"]

    adapter = PlaywrightResearchAdapter(
        runner=_FakeBrowserRunner(
            BrowserFetchResult(
                final_url="https://www.reddit.com/r/teachers",
                status_code=200,
                title="ok",
                text_excerpt="ok",
            )
        ),
        dns_resolver=rebinding_dns,
    )
    with pytest.raises(IntegrationPermissionError, match="non-public/reserved"):
        adapter.invoke(
            ToolRequest(
                "playwright.fetch_page",
                "agent-customer-intelligence",
                {"url": "https://www.reddit.com/r/teachers"},
            )
        )

    # Redirect hop to internal network blocked even when final URL is allowlisted.
    redirect_adapter = PlaywrightResearchAdapter(
        runner=_FakeBrowserRunner(
            BrowserFetchResult(
                final_url="https://www.reddit.com/r/teachers",
                status_code=200,
                title="ok",
                text_excerpt="ok",
                redirect_chain=("http://169.254.169.254/latest/meta-data/",),
            )
        ),
        dns_resolver=lambda _h: ["93.184.216.34"],
    )
    with pytest.raises(IntegrationPermissionError):
        redirect_adapter.invoke(
            ToolRequest(
                "playwright.fetch_page",
                "agent-customer-intelligence",
                {"url": "https://www.reddit.com/r/teachers"},
            )
        )
