"""Which agent may call which outside service, against the approved design (section 6.3)."""

from __future__ import annotations

import shutil
from typing import Any

import pytest
import yaml

from core.config import REPO_ROOT, load_config
from core.exceptions import ConfigurationError, IntegrationPermissionError
from integrations.base import ToolRequest
from integrations.bootstrap import bootstrap_integrations
from integrations.etsy import EtsyHttpResponse, EtsyReadOnlyAdapter
from integrations.registry import CONTRACT, ToolRegistry, default_permissions
from scripts.validation.validate_repo import validate_external_integrations
from tests.fixtures import hierarchy as h

PUBLIC_ETSY = {"get_shop", "list_shop_listings", "get_listing", "search_public_listings"}
EXPECTED = {
    h.OPPORTUNITY: {f"etsy.{n}" for n in PUBLIC_ETSY} | {"playwright.fetch_page"},
    h.CUSTOMER: {"playwright.fetch_page"},
    h.LISTING: {f"etsy.{n}" for n in PUBLIC_ETSY},
    h.ANALYST: {"etsy.get_shop", "etsy.list_shop_listings"},
}
EVERYONE = [h.COS, h.DIRECTOR, h.QA, *h.SPECIALISTS, *h.PLANNED, *h.OLD, "owner"]


class Etsy:
    def __init__(self, body: dict[str, Any] | None = None) -> None:
        self.body = body or {"count": 0, "results": []}
        self.calls: list[tuple[str, dict[str, Any] | None]] = []

    def request(self, method, url, *, headers, params=None, timeout_seconds=30.0):
        self.calls.append((url, params))
        return EtsyHttpResponse(200, {}, self.body)


def registry(transport: Etsy) -> ToolRegistry:
    built = ToolRegistry()
    built.register(
        EtsyReadOnlyAdapter(api_key="k", shared_secret="s", shop_id="42", transport=transport)
    )
    return built


@pytest.mark.parametrize("agent", EVERYONE)
def test_each_role_has_exactly_the_services_of_the_design(agent):
    held = {name for name, agents in default_permissions().items() if agent in agents}
    assert held == EXPECTED.get(agent, set())


@pytest.mark.parametrize("agent", [a for a in EVERYONE if a not in (h.OPPORTUNITY, h.LISTING, h.ANALYST)])
def test_a_role_without_etsy_is_refused_before_any_call(agent):
    etsy = Etsy()
    with pytest.raises(IntegrationPermissionError, match="not authorized"):
        registry(etsy).invoke(ToolRequest("etsy.get_shop", agent))
    assert etsy.calls == []


def test_the_analyst_reads_only_the_configured_shop():
    etsy = Etsy()
    built = registry(etsy)
    built.invoke(ToolRequest("etsy.list_shop_listings", h.ANALYST))
    assert etsy.calls[0][0].endswith("/shops/42/listings") and etsy.calls[0][1]["state"] == "active"
    for name, arguments in (
        ("list_shop_listings", {"shop_id": "7"}),
        ("get_shop", {"shop_id": "7"}),
        ("get_listing", {"listing_id": "1"}),
        ("search_public_listings", {"keywords": "cvc"}),
    ):
        with pytest.raises(IntegrationPermissionError):
            built.invoke(ToolRequest(f"etsy.{name}", h.ANALYST, arguments))
    assert len(etsy.calls) == 1


@pytest.mark.parametrize(
    "name,arguments",
    [
        ("list_shop_listings", {"state": "draft"}),
        ("list_shop_listings", {"shop_id": "42/receipts?x="}),
        ("get_shop", {"shop_id": "../users/me"}),
        ("get_listing", {"listing_id": "1/inventory"}),
        ("get_listing_inventory", {"listing_id": "1"}),
    ],
)
def test_nothing_but_public_pages_can_be_asked_for(name, arguments):
    etsy = Etsy()
    with pytest.raises(IntegrationPermissionError):
        registry(etsy).invoke(ToolRequest(f"etsy.{name}", h.LISTING, arguments))
    assert etsy.calls == []


@pytest.mark.parametrize("state,allowed", [("active", True), ("draft", False), (None, False)])
def test_a_listing_that_is_not_public_is_withheld(state, allowed):
    built = registry(Etsy({"listing_id": 1, "title": "T", "state": state}))
    request = ToolRequest("etsy.get_listing", h.LISTING, {"listing_id": "1"})
    if allowed:
        assert built.invoke(request).data["title"] == "T"
    else:
        with pytest.raises(IntegrationPermissionError, match="public"):
            built.invoke(request)


def test_settings_cannot_add_a_web_domain():
    with pytest.raises(ConfigurationError, match="only narrow"):
        load_config({"PP_PLAYWRIGHT_ALLOWED_DOMAINS": "etsy.com,example.com"})
    assert load_config({"PP_PLAYWRIGHT_ALLOWED_DOMAINS": "etsy.com"}).playwright_allowed_domains == ("etsy.com",)


def test_without_credentials_every_service_is_off():
    report = bootstrap_integrations(load_config({})).health_report()
    assert {name: s.state for name, s in report.items()} == dict.fromkeys(
        ("canva", "etsy", "playwright", "profittree"), "unconfigured"
    )


@pytest.mark.parametrize(
    "provider,agent,operation,message",
    [
        ("canva", h.ARCHITECT, "create_design", "without the action"),
        ("etsy", h.CUSTOMER, "get_shop", "without the action"),
        ("etsy", h.ANALYST, "get_listing", "drift"),
    ],
)
def test_the_validator_finds_a_right_the_design_does_not_give(tmp_path, provider, agent, operation, message):
    shutil.copytree(REPO_ROOT / "agents", tmp_path / "agents")
    shutil.copytree(REPO_ROOT / "governance", tmp_path / "governance", ignore=shutil.ignore_patterns("proposals"))
    assert validate_external_integrations(tmp_path) == []
    path = tmp_path / CONTRACT
    contract = yaml.safe_load(path.read_text(encoding="utf-8"))
    contract["external_integrations"][provider]["agents"].setdefault(agent, []).append(operation)
    path.write_text(yaml.safe_dump(contract), encoding="utf-8")
    assert any(message in error for error in validate_external_integrations(tmp_path))
