"""Fixed synthetic retrieval evaluation benchmark suite (MEM-05)."""

from __future__ import annotations

from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_service import MemoryService
from services.retrieval_evaluation import BenchmarkCase, evaluate_benchmarks
from services.retrieval_service import HybridRetrievalService, TaskAwareRetrievalRequest
from tests.fixtures.records import make_valid_records, open_task


def test_mem05_synthetic_benchmark_baseline():
    auth = ActorAuthenticator()
    ci = auth.issue("agent-customer-intelligence")
    owner = auth.issue("owner")
    records = make_valid_records()

    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "classification": "internal",
            },
            "01 - Business Constitution/Owner-Only.json": {
                **records["knowledge"],
                "id": "CONST-000001",
                "title": "Owner Pricing Floor",
                "statement": "Confidential pricing floor policy",
                "classification": "owner_only",
            },
            "02 - Shared Business Knowledge/KB-000001.json": {
                **records["knowledge"],
                "id": "KB-000001",
                "title": "CVC Blending Pack Research",
                "statement": "Parents need short vowel blending practice.",
                "classification": "internal",
                "product_ids": ["PROD-CVC"],
                "persona_ids": ["PERS-PARENT"],
                "provenance": [{"source_record_id": "EVD-000001"}],
            },
            "02 - Shared Business Knowledge/KB-000002.json": {
                **records["knowledge"],
                "id": "KB-000002",
                "title": "Disputed CVC Pricing",
                "statement": "Price CVC pack at $49.",
                "classification": "internal",
                "status": "disputed",
                "validation_status": "disputed",
                "provenance": [{"source_record_id": "EVD-000002"}],
            },
            "02 - Shared Business Knowledge/KB-000003.json": {
                **records["knowledge"],
                "id": "KB-000003",
                "title": "Old Superseded CVC Guide",
                "statement": "Deprecated CVC guide.",
                "classification": "internal",
                "status": "superseded",
                "provenance": [{"source_record_id": "EVD-000003"}],
            },
            "02 - Shared Business Knowledge/KB-000004.json": {
                **records["knowledge"],
                "id": "KB-000004",
                "title": "Q1 2026 Historical Bundle Pricing",
                "statement": "Q1 2026 bundle launch pricing was $12.",
                "classification": "internal",
                "valid_from": "2026-01-01T00:00:00Z",
                "valid_to": "2026-04-01T00:00:00Z",
                "recorded_from": "2026-01-05T00:00:00Z",
                "provenance": [{"source_record_id": "EVD-000004"}],
            },
            "05 - Decisions and Approvals/DEC-000001.json": {
                **records["decision"],
                "id": "DEC-000001",
                "title": "Approve CVC Pilot",
                "status": "approved",
                "classification": "internal",
                "provenance": [{"source_record_id": "INIT-000001"}],
            },
            **open_task("agent-customer-intelligence", "DEC-000001"),
        }
    )
    mem = MemoryService(transport, authenticator=auth)
    cos = auth.issue("agent-chief-of-staff")
    from tests.fixtures.memory import make_entity, make_relationship, seed_source

    seed_source(
        transport,
        "EVD-000001",
        "08 - Research and Evidence/Raw Research/EVD-000001.json",
        classification="internal",
    )
    ent_a = mem.graph.create_entity(
        make_entity("ENT-000001", "product", "CVC Blending Pack", classification="internal"),
        actor=cos,
    )
    ent_b = mem.graph.create_entity(
        make_entity("ENT-000002", "customer_pain", "Blending Transition Stall", classification="internal"),
        actor=cos,
    )
    mem.graph.create_relationship(
        make_relationship(
            "REL-000001",
            ent_a["entity_id"],
            "addresses",
            ent_b["entity_id"],
            classification="internal",
        ),
        actor=cos,
    )
    hybrid = HybridRetrievalService(mem)

    cases = [
        BenchmarkCase(
            case_id="exact-dec",
            category="exact_lookup",
            request=TaskAwareRetrievalRequest(query="DEC-000001"),
            expected_record_ids=("DEC-000001",),
            caller=ci,
        ),
        BenchmarkCase(
            case_id="product-cvc",
            category="product_knowledge",
            request=TaskAwareRetrievalRequest(query="CVC blending", product_ids=("PROD-CVC",)),
            expected_record_ids=("KB-000001",),
            forbidden_record_ids=("KB-000003",),
            caller=ci,
        ),
        BenchmarkCase(
            case_id="persona-parent",
            category="persona_knowledge",
            request=TaskAwareRetrievalRequest(query="short vowel blending", persona_ids=("PERS-PARENT",)),
            expected_record_ids=("KB-000001",),
            caller=ci,
        ),
        BenchmarkCase(
            case_id="related-entity",
            category="related_entity_discovery",
            request=TaskAwareRetrievalRequest(
                query="",
                entity_ids=("ENT-000001",),
                relationship_types=("addresses",),
            ),
            expected_record_ids=("ENT-000002", "REL-000001"),
            caller=ci,
        ),
        BenchmarkCase(
            case_id="recent-decision",
            category="recent_decision",
            request=TaskAwareRetrievalRequest(query="CVC Pilot", retrieval_profile="decision"),
            expected_record_ids=("DEC-000001",),
            caller=ci,
        ),
        BenchmarkCase(
            case_id="historical-state",
            category="historical_state",
            request=TaskAwareRetrievalRequest(
                query="Q1 2026 Historical Bundle Pricing",
                time_horizon="historical",
                valid_at="2026-02-15T00:00:00Z",
            ),
            expected_record_ids=("KB-000004",),
            caller=ci,
        ),
        BenchmarkCase(
            case_id="conflict-surface",
            category="conflicting_source",
            request=TaskAwareRetrievalRequest(query="CVC pricing", include_review_items=True),
            expected_record_ids=("KB-000002",),
            expect_conflict=True,
            expected_conflict_ids=("KB-000002",),
            expected_conflict_pairs=(("KB-000001", "KB-000002"),),
            caller=ci,
        ),
        BenchmarkCase(
            case_id="superseded-excluded",
            category="superseded_exclusion",
            request=TaskAwareRetrievalRequest(query="CVC guide"),
            expected_record_ids=(),
            forbidden_record_ids=("KB-000003",),
            caller=ci,
        ),
        BenchmarkCase(
            case_id="permission-block",
            category="permission_filtering",
            request=TaskAwareRetrievalRequest(query="Owner Pricing Floor"),
            expected_record_ids=(),
            forbidden_record_ids=("CONST-000001",),
            caller=ci,
        ),
        BenchmarkCase(
            case_id="owner-allowed",
            category="cross_agent_consistency",
            request=TaskAwareRetrievalRequest(query="Owner Pricing Floor"),
            expected_record_ids=("CONST-000001",),
            caller=owner,
        ),
    ]

    report = evaluate_benchmarks(hybrid, cases)
    assert report.total_cases == 10
    assert report.unauthorized_retrieval_count == 0
    assert report.excluded_leak_count == 0
    assert report.provenance_completeness == 1.0
    assert report.conflict_detection_accuracy == 1.0
    assert report.context_size_compliance == 1.0
    assert report.recall_at_10 == 1.0
    assert report.mrr >= 0.9
