"""Security tests verifying MEM-05 never leaks restricted/owner_only records or spoofed identities."""

from __future__ import annotations

from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_service import MemoryService
from services.retrieval_service import HybridRetrievalService, TaskAwareRetrievalRequest
from tests.fixtures.records import make_valid_records


def test_caller_cannot_spoof_owner_via_request_agent_id():
    auth = ActorAuthenticator()
    records = make_valid_records()
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "classification": "internal",
            },
            "01 - Business Constitution/Owner-Margins.json": {
                **records["knowledge"],
                "id": "CONST-999999",
                "title": "Owner Confidential Profit Margins",
                "statement": "Margin is 92% secret formula",
                "classification": "owner_only",
            },
            "02 - Shared Business Knowledge/KB-000001.json": {
                **records["knowledge"],
                "id": "KB-000001",
                "title": "Public CVC Note",
                "statement": "Margin and blending tips",
                "classification": "internal",
            },
        }
    )
    mem = MemoryService(transport, authenticator=auth)
    hybrid = HybridRetrievalService(mem)

    # Even if request.agent_id claims "owner", unauthenticated caller MUST NOT see owner_only data.
    spoof_req = TaskAwareRetrievalRequest(
        agent_id="owner",
        query="Owner Confidential Profit Margins CONST-999999",
    )
    resp = hybrid.retrieve(spoof_req, caller="owner")
    ids = [r.record_id for r in resp.results]
    assert "CONST-999999" not in ids
    # PRD §6: restricted records must not even be disclosed through excluded_count.
    assert resp.excluded_count == 0

    # Explanations must never leak restricted record IDs or names.
    joined_reasons = " ".join(" ".join(r.inclusion_reasons) for r in resp.results)
    assert "CONST-999999" not in joined_reasons
    assert "Confidential Profit Margins" not in joined_reasons

    # Authenticated owner DOES receive CONST-999999.
    owner = auth.issue("owner")
    owner_resp = hybrid.retrieve(spoof_req, caller=owner)
    assert "CONST-999999" in [r.record_id for r in owner_resp.results]
