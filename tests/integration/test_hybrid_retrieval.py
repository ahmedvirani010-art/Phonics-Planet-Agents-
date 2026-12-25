"""Integration tests for MEM-05 HybridRetrievalService end-to-end pipeline and caching."""

from __future__ import annotations

from core.exceptions import DriveMemoryError
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_cache import MemoryCache
from services.memory_service import MemoryService, RetrievalRequest
from services.retrieval_service import HybridRetrievalService, TaskAwareRetrievalRequest
from services.validation_service import ValidationService
from tests.fixtures.memory import AUTH, P
from tests.fixtures.records import make_valid_records, open_task


def _make_hybrid_stack() -> tuple[
    InMemoryTestDriveTransport,
    ActorAuthenticator,
    MemoryCache,
    MemoryService,
    HybridRetrievalService,
]:
    auth = ActorAuthenticator()
    cache = MemoryCache()
    records = make_valid_records()
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "classification": "internal",
            },
            "01 - Business Constitution/Brand-Rules.json": {
                **records["knowledge"],
                "id": "CONST-000001",
                "title": "Brand Phonics Rules",
                "statement": "Science of Reading accuracy overrides commercial urgency.",
                "classification": "owner_only",
            },
            "02 - Shared Business Knowledge/KB-000001.json": {
                **records["knowledge"],
                "id": "KB-000001",
                "title": "CVC Blending Parent Pain Point",
                "statement": "Parents report learners stall on CVC blending.",
                "classification": "internal",
                "product_ids": ["PROD-CVC"],
                "persona_ids": ["PERS-HOME"],
                "provenance": [{"source_record_id": "EVD-000001"}],
            },
            "02 - Shared Business Knowledge/KB-000002.json": {
                **records["knowledge"],
                "id": "KB-000002",
                "title": "Disputed CVC Pricing Note",
                "statement": "CVC packs should be priced at $29.",
                "classification": "internal",
                "status": "disputed",
                "validation_status": "disputed",
            },
            "02 - Shared Business Knowledge/KB-000003.json": {
                **records["knowledge"],
                "id": "KB-000003",
                "title": "Superseded CVC Guide",
                "statement": "Old CVC blending guide.",
                "classification": "internal",
                "status": "superseded",
            },
            "03 - Active Initiatives/INIT-000001.json": {
                **records["initiative"],
                "title": "CVC Blending Pack Launch",
                "classification": "internal",
            },
            "05 - Decisions and Approvals/DEC-000001.json": {
                **records["decision"],
                "id": "DEC-000001",
                "title": "Pilot CVC Blending Pack",
                "classification": "internal",
                "provenance": [{"source_record_id": "INIT-000001"}],
            },
            **open_task("agent-customer-intelligence", "DEC-000001"),
        }
    )
    mem = MemoryService(transport, authenticator=auth, cache=cache)
    hybrid = HybridRetrievalService(mem, cache=cache)
    return transport, auth, cache, mem, hybrid


def test_hybrid_retrieval_exact_keyword_conflict_budget_and_schema():
    _, auth, cache, _, hybrid = _make_hybrid_stack()
    ci = auth.issue("agent-customer-intelligence")

    req = TaskAwareRetrievalRequest(
        query="CVC blending DEC-000001",
        initiative_id="INIT-000001",
        product_ids=("PROD-CVC",),
        persona_ids=("PERS-HOME",),
        include_review_items=True,
        max_results=10,
        max_context_tokens=2000,
    )
    resp = hybrid.retrieve(req, caller=ci)
    ValidationService().validate_record(resp.to_dict(), "retrieval-result")

    ids = [r.record_id for r in resp.results]
    assert "INIT-000001" in ids
    assert "DEC-000001" in ids
    assert "KB-000001" in ids
    assert "CONST-000001" not in ids  # owner_only excluded
    assert resp.conflict_count >= 1
    assert resp.cache_hit is False

    # Second identical call hits permission-aware cache.
    resp2 = hybrid.retrieve(req, caller=ci)
    assert resp2.cache_hit is True
    assert [r.record_id for r in resp2.results] == ids

    # Invalidation clears cached results.
    cache.invalidate("mutation")
    resp3 = hybrid.retrieve(req, caller=ci)
    assert resp3.cache_hit is False


def test_owner_only_results_are_never_cached():
    _, auth, _, _, hybrid = _make_hybrid_stack()
    owner = auth.issue("owner")

    req = TaskAwareRetrievalRequest(query="Brand Phonics Rules")
    r1 = hybrid.retrieve(req, caller=owner)
    assert any(item.record_id == "CONST-000001" for item in r1.results)

    r2 = hybrid.retrieve(req, caller=owner)
    assert r2.cache_hit is False


def test_search_skips_documents_that_are_not_records() -> None:
    """Drive folders also hold PDFs and Google Docs, which cannot be read as JSON."""

    class Drive(InMemoryTestDriveTransport):
        def read_json(self, path):
            if not path.endswith(".json"):
                raise DriveMemoryError(f"Invalid JSON in Drive file {path}")
            return super().read_json(path)

    record = {"id": "CONST-000001", "classification": "internal", "title": "Phonics charter"}
    transport = Drive(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {"schema_version": "1.0.0"},
            "01 - Business Constitution/CONST-000001.json": record,
            "01 - Business Constitution/01 Owner Charter": {},
            "04 - Episodic Memory/Daily Logs/Findings.pdf": {},
        }
    )
    memory = MemoryService(transport, authenticator=AUTH)
    caller = P("agent-seo-aeo-listing-optimizer")
    found = HybridRetrievalService(memory).retrieve(
        TaskAwareRetrievalRequest(query="phonics charter"), caller=caller
    )
    assert [item.record_id for item in found.results] == ["CONST-000001"]
    memory.retrieve_context(RetrievalRequest(initiative_id="INIT-000001"), caller=caller)
