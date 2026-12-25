"""Security & remediation verification tests for PR #35 / Issue #33 (all 6 findings)."""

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
from tests.fixtures.records import signed

# No agent may call Canva, so these tests hand out the right themselves.
CANVA = {
    "canva.create_design": frozenset({"agent-product-architect"}),
    "canva.get_design": frozenset({"agent-product-architect"}),
}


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
    return signed(
        {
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
                "agent_id": "agent-product-architect",
                "capability_id": "canva.create_design",
                "provider": "canva",
            },
        }
    )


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
        self.connected = False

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
        request_guard=None,
    ) -> BrowserFetchResult:
        # Simulate connection-level guard invocation before network access.
        if request_guard is not None:
            for hop in (*self._result.redirect_chain, self._result.final_url):
                request_guard(hop)
        self.connected = True
        return self._result


# ---------------------------------------------------------------------------
# Finding 1 — Etsy x-api-key: keystring:shared_secret & credential validation
# ---------------------------------------------------------------------------
def test_finding_1_etsy_api_key_header_format_and_validation() -> None:
    with pytest.raises(IntegrationAuthError, match="ETSY_SHARED_SECRET"):
        EtsyReadOnlyAdapter(api_key="only-key")

    with pytest.raises(IntegrationAuthError, match="ETSY_API_KEY"):
        EtsyReadOnlyAdapter(shared_secret="only-secret")

    with pytest.raises(IntegrationAuthError, match="malformed"):
        EtsyReadOnlyAdapter(api_key="bad:key", shared_secret="ok-secret")

    transport = _FakeEtsyTransport(
        lambda _m, _u, _h, _p: EtsyHttpResponse(200, {}, {"shop_id": 1, "shop_name": "PP"})
    )
    adapter = EtsyReadOnlyAdapter(
        api_key="my-keystring",
        shared_secret="my-shared-secret",
        access_token="tok",
        shop_id="1",
        transport=transport,
    )
    adapter.invoke(ToolRequest("etsy.get_shop", "agent-seo-aeo-listing-optimizer"))
    assert transport.calls[0][2]["x-api-key"] == "my-keystring:my-shared-secret"

    redacted = adapter._redact("err key=my-keystring:my-shared-secret secret=my-shared-secret")
    assert "my-keystring" not in redacted
    assert "my-shared-secret" not in redacted


# ---------------------------------------------------------------------------
# Finding 2 — Trusted approval provenance & owner authority enforcement
# ---------------------------------------------------------------------------
def test_finding_2_trusted_approval_provenance_and_owner_authority() -> None:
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
    trusted_db: dict[str, dict[str, Any]] = {
        "APR-000102": _make_approval("APR-000102", expires_delta=timedelta(minutes=-5)),
        "APR-000103": _make_approval("APR-000103", status="revoked"),
        "APR-000104": _make_approval(
            "APR-000104",
            binding={
                "agent_id": "agent-faceless-marketing",
                "capability_id": "canva.create_design",
                "provider": "canva",
            },
        ),
        "APR-000105": _make_approval("APR-000105"),
        "APR-000106": _make_approval("APR-000106", approved_by="agent-chief-of-staff"),
    }

    # No loader -> caller-supplied fabricated approval MUST be rejected.
    no_loader_registry = ToolRegistry(permissions=CANVA)
    no_loader_registry.register(canva)
    with pytest.raises(IntegrationPermissionError):
        no_loader_registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-architect",
                {"title": "Fake"},
                approval_record=_make_approval("APR-000999"),
            )
        )
    assert no_loader_registry.audit_log[-1].authorization_result == "approval_invalid"

    # Loader raises -> fail closed.
    def failing_loader(_aid: str):
        raise RuntimeError("approval backend down")

    down_registry = ToolRegistry(approval_loader=failing_loader, permissions=CANVA)
    down_registry.register(canva)
    with pytest.raises(IntegrationPermissionError):
        down_registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-architect",
                {},
                approval_record_id="APR-000105",
            )
        )
    assert down_registry.audit_log[-1].authorization_result == "approval_invalid"

    # Trusted loader tests
    registry = ToolRegistry(approval_loader=trusted_db.get, permissions=CANVA)
    registry.register(canva)

    # Arbitrary ID not in trusted store -> rejected
    with pytest.raises(IntegrationPermissionError):
        registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-architect",
                {},
                approval_record_id="APR-888888",
            )
        )

    # Fabricated caller-supplied record matching valid ID but altered content -> rejected
    tampered = _make_approval("APR-000105", binding={"agent_id": "agent-product-architect"})
    with pytest.raises(IntegrationPermissionError):
        registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-architect",
                {},
                approval_record_id="APR-000105",
                approval_record=tampered,
            )
        )

    # Unauthorized approver (chief-of-staff instead of owner) -> rejected
    with pytest.raises(IntegrationPermissionError):
        registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-architect",
                {},
                approval_record_id="APR-000106",
            )
        )

    # Expired / revoked / wrong-binding rejected
    for bad_id in ("APR-000102", "APR-000103", "APR-000104"):
        with pytest.raises(IntegrationPermissionError):
            registry.invoke(
                ToolRequest(
                    "canva.create_design",
                    "agent-product-architect",
                    {},
                    approval_record_id=bad_id,
                )
            )

    # Valid trusted approval succeeds once, then replay is rejected
    ok_res = registry.invoke(
        ToolRequest(
            "canva.create_design",
            "agent-product-architect",
            {"title": "Pack"},
            approval_record_id="APR-000105",
        )
    )
    assert ok_res.status == "ok"

    with pytest.raises(IntegrationPermissionError):
        registry.invoke(
            ToolRequest(
                "canva.create_design",
                "agent-product-architect",
                {"title": "Replay"},
                approval_record_id="APR-000105",
            )
        )


# ---------------------------------------------------------------------------
# Finding 3 — Playwright SSRF guard at connection level (before connect)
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
def test_finding_3_playwright_blocks_local_private_and_alt_ips(blocked_url: str) -> None:
    runner = _FakeBrowserRunner(
        BrowserFetchResult(
            final_url="https://www.reddit.com/r/teachers",
            status_code=200,
            title="ok",
            text_excerpt="ok",
        )
    )
    adapter = PlaywrightResearchAdapter(
        runner=runner,
        dns_resolver=lambda _h: ["93.184.216.34"],
    )
    with pytest.raises(IntegrationPermissionError):
        adapter.invoke(
            ToolRequest("playwright.fetch_page", "agent-customer-intelligence", {"url": blocked_url})
        )
    assert runner.connected is False


def test_finding_3_playwright_blocks_redirect_and_rebinding_before_connect() -> None:
    redirect_runner = _FakeBrowserRunner(
        BrowserFetchResult(
            final_url="https://www.reddit.com/r/teachers",
            status_code=200,
            title="ok",
            text_excerpt="ok",
            redirect_chain=("http://169.254.169.254/latest/meta-data/",),
        )
    )
    adapter = PlaywrightResearchAdapter(
        runner=redirect_runner,
        dns_resolver=lambda _h: ["93.184.216.34"],
    )
    with pytest.raises(IntegrationPermissionError):
        adapter.invoke(
            ToolRequest(
                "playwright.fetch_page",
                "agent-customer-intelligence",
                {"url": "https://www.reddit.com/r/teachers"},
            )
        )
    # Must be stopped by request_guard BEFORE the runner marks itself connected.
    assert redirect_runner.connected is False

    # DNS rebinding: public IP initially, private IP on second check.
    calls = {"n": 0}

    def rebinding_dns(_host: str) -> list[str]:
        calls["n"] += 1
        return ["93.184.216.34"] if calls["n"] == 1 else ["10.0.0.5"]

    rebind_runner = _FakeBrowserRunner(
        BrowserFetchResult(
            final_url="https://www.reddit.com/r/teachers",
            status_code=200,
            title="ok",
            text_excerpt="ok",
        )
    )
    with pytest.raises(IntegrationPermissionError, match="non-public/reserved"):
        PlaywrightResearchAdapter(runner=rebind_runner, dns_resolver=rebinding_dns).invoke(
            ToolRequest(
                "playwright.fetch_page",
                "agent-customer-intelligence",
                {"url": "https://www.reddit.com/r/teachers"},
            )
        )
    assert rebind_runner.connected is False


# ---------------------------------------------------------------------------
# Finding 4 — Production bootstrap invariants & end-to-end chain
# ---------------------------------------------------------------------------
def test_finding_4_production_bootstrap_and_end_to_end(tmp_path: Path) -> None:
    # Production MUST fail closed without durable audit storage.
    prod_cfg_no_audit = load_config(
        {
            "PP_ENV": "production",
            "PP_IDENTITY_SIGNING_SECRET": "test-identity-signing-secret-0123456789",
            "PP_DRIVE_ROOT_FOLDER_ID": "root-id",
            "PP_DRIVE_MASTER_INDEX_FILE_ID": "index-id",
        }
    )
    with pytest.raises(IntegrationUnavailableError, match="mandatory in production"):
        bootstrap_integrations(prod_cfg_no_audit)

    audit_path = tmp_path / "prod-audit.jsonl"
    cfg = load_config(
        {
            "PP_ENV": "production",
            "PP_IDENTITY_SIGNING_SECRET": "test-identity-signing-secret-0123456789",
            "PP_DRIVE_ROOT_FOLDER_ID": "root-id",
            "PP_DRIVE_MASTER_INDEX_FILE_ID": "index-id",
            "ETSY_API_KEY": "test-etsy-key",
            "ETSY_SHARED_SECRET": "test-etsy-secret",
            "ETSY_ACCESS_TOKEN": "test-access",
            "ETSY_SHOP_ID": "42",
            "PP_INTEGRATION_AUDIT_LOG_PATH": str(audit_path),
        }
    )
    trusted = {"APR-000201": _make_approval("APR-000201")}
    runtime = bootstrap_integrations(
        cfg,
        etsy_transport=_FakeEtsyTransport(
            lambda _m, _u, _h, _p: EtsyHttpResponse(200, {}, {"shop_id": 42, "shop_name": "PP"})
        ),
        playwright_runner=_FakeBrowserRunner(
            BrowserFetchResult(
                final_url="https://www.teacherspayteachers.com/Product/CVC",
                status_code=200,
                title="CVC",
                text_excerpt="Public phonics resource.",
            )
        ),
        playwright_dns_resolver=lambda _h: ["93.184.216.34"],
        canva_client=_FakeMcp(
            connected=True,
            tools=("create_design",),
            responses={"create_design": {"design_id": "DAG10", "version": 1}},
        ),
        profittree_client=_FakeMcp(
            connected=True,
            tools=("search_keywords",),
            responses={"search_keywords": {"keywords": [{"term": "cvc"}]}},
        ),
        approval_loader=trusted.get,
    )

    assert runtime.registry.list_providers() == ("canva", "etsy", "playwright", "profittree")
    res = runtime.execute_tool(
        ExecutionContext(agent_id="agent-seo-aeo-listing-optimizer", task_id="TASK-PROD-1"),
        "etsy.get_shop",
    )
    assert res.data["shop_name"] == "PP"

    page = runtime.execute_tool(
        ExecutionContext(agent_id="agent-customer-intelligence", task_id="TASK-PROD-2"),
        "playwright.fetch_page",
        {"url": "https://www.teacherspayteachers.com/Product/CVC"},
    )
    assert page.status == "ok"

    # A signed approval does not replace the right to call: no agent has Canva.
    with pytest.raises(IntegrationPermissionError, match="not authorized"):
        runtime.execute_tool(
            ExecutionContext(agent_id="agent-product-architect", task_id="TASK-PROD-3"),
            "canva.create_design",
            {"title": "Approved Pack"},
            approval_record_id="APR-000201",
        )

    reloaded = ToolRegistry(audit_store=JsonlAuditStore(audit_path), require_durable_audit=True)
    assert [r.authorization_result for r in reloaded.audit_log] == ["allowed", "allowed", "denied"]
    assert reloaded.verify_audit_chain() is True


# ---------------------------------------------------------------------------
# Finding 5 — Etsy OAuth refresh persistence failure rolls back cleanly
# ---------------------------------------------------------------------------
def test_finding_5_etsy_oauth_rotation_and_persistence_failure() -> None:
    refresh_calls = 0
    stored: list[tuple[str, str | None, float | None]] = []

    def handler(method: str, url: str, headers: dict[str, str], _params: dict[str, Any] | None):
        nonlocal refresh_calls
        if method == "POST" and url.endswith("/oauth/token"):
            refresh_calls += 1
            time.sleep(0.02)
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

    adapter = EtsyReadOnlyAdapter(
        api_key="keystring",
        shared_secret="sharedsecret",
        access_token="expired-token",
        refresh_token="initial-refresh",
        shop_id="42",
        transport=_FakeEtsyTransport(handler),
        token_store=lambda a, r, e: stored.append((a, r, e)),
    )

    errs: list[Exception] = []

    def worker() -> None:
        try:
            adapter.invoke(ToolRequest("etsy.get_shop", "agent-seo-aeo-listing-optimizer"))
        except Exception as exc:  # noqa: BLE001
            errs.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errs == []
    assert refresh_calls == 1
    assert stored == [("rotated-access-token", "rotated-refresh-token", 3600.0)]

    # Failing token_store must NOT commit rotated token in memory.
    def broken_store(_a: str, _r: str | None, _e: float | None) -> None:
        raise OSError("vault unavailable")

    failing_adapter = EtsyReadOnlyAdapter(
        api_key="keystring",
        shared_secret="sharedsecret",
        access_token="expired-token",
        refresh_token="initial-refresh",
        shop_id="42",
        transport=_FakeEtsyTransport(handler),
        token_store=broken_store,
        max_retries=0,
    )
    with pytest.raises(IntegrationUnavailableError, match="Failed to persist rotated"):
        failing_adapter.invoke(ToolRequest("etsy.get_shop", "agent-seo-aeo-listing-optimizer"))
    assert failing_adapter._access_token == "expired-token"
    assert failing_adapter._refresh_token == "initial-refresh"


# ---------------------------------------------------------------------------
# Finding 6 — Concurrent audit chain integrity & tamper detection
# ---------------------------------------------------------------------------
def test_finding_6_concurrent_audit_chain_and_tamper(tmp_path: Path) -> None:
    audit_path = tmp_path / "audit.jsonl"
    reg = ToolRegistry(audit_store=JsonlAuditStore(audit_path), require_durable_audit=True)
    reg.register(
        EtsyReadOnlyAdapter(
            api_key="k",
            shared_secret="s",
            shop_id="1",
            transport=_FakeEtsyTransport(
                lambda _m, _u, _h, _p: EtsyHttpResponse(200, {}, {"shop_id": 1})
            ),
        )
    )

    def invoke_one(i: int) -> None:
        reg.invoke(ToolRequest("etsy.get_shop", "agent-seo-aeo-listing-optimizer", task_id=f"T-{i}"))

    threads = [threading.Thread(target=invoke_one, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    reloaded = ToolRegistry(audit_store=JsonlAuditStore(audit_path), require_durable_audit=True)
    assert len(reloaded.audit_log) == 6
    assert reloaded.verify_audit_chain() is True

    content = audit_path.read_text(encoding="utf-8").replace('"status":"ok"', '"status":"bad"', 1)
    audit_path.write_text(content, encoding="utf-8")
    with pytest.raises(IntegrationError, match="integrity check failed"):
        ToolRegistry(audit_store=JsonlAuditStore(audit_path), require_durable_audit=True)


def test_ci_workflow_triggers_still_cover_pr_branches() -> None:
    wf_path = REPO_ROOT / ".github" / "workflows" / "memory-eval.yml"
    wf = yaml.safe_load(wf_path.read_text(encoding="utf-8"))
    on_cfg = wf.get("on") or wf.get(True)
    # No branch filter: every pull request is checked, whatever its base.
    assert "pull_request" in on_cfg and not on_cfg["pull_request"]
