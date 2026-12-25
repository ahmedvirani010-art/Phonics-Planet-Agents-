"""Unit tests for persistent signing secrets, strict_auth, TF-IDF semantic retrieval, and weight validation."""

from __future__ import annotations

import pytest

from core.config import load_config
from core.exceptions import ConfigurationError, PermissionDeniedError
from core.identity import ActorAuthenticator
from integrations.google_drive.transport import InMemoryTestDriveTransport
from services.memory_service import MemoryService, RetrievalRequest
from services.retrieval_ranker import compute_recency_score, validate_weights
from services.retrieval_semantic import LocalTfIdfSemanticRetriever
from services.rollout_controller import RolloutController
from tests.fixtures.records import make_valid_records, open_task


def test_persistent_signing_secret_config_and_redaction():
    secret = "s" * 40
    cfg = load_config(
        env={
            "PP_ENV": "production",
            "PP_DRIVE_ROOT_FOLDER_ID": "root-id",
            "PP_DRIVE_MASTER_INDEX_FILE_ID": "index-id",
            "PP_IDENTITY_SIGNING_SECRET": secret,
        }
    )
    assert secret not in repr(cfg)
    assert cfg.to_safe_dict()["identity_signing_secret"] == "***REDACTED***"
    assert secret in cfg.secret_values()

    # Tokens minted by one process verify identically in another using the same persistent secret.
    auth1 = ActorAuthenticator.from_config(cfg)
    auth2 = ActorAuthenticator.from_config(cfg)
    principal = auth1.issue("agent-chief-of-staff")
    assert auth2.verify(principal).agent_id == "agent-chief-of-staff"

    # Production fails closed when signing secret is missing or too short.
    with pytest.raises(ConfigurationError, match="PP_IDENTITY_SIGNING_SECRET"):
        load_config(
            env={
                "PP_ENV": "production",
                "PP_DRIVE_ROOT_FOLDER_ID": "root-id",
                "PP_DRIVE_MASTER_INDEX_FILE_ID": "index-id",
            }
        )
    with pytest.raises(ConfigurationError, match="at least 32"):
        load_config(env={"PP_ENV": "development", "PP_IDENTITY_SIGNING_SECRET": "short"})


def test_strict_auth_rejects_omitted_caller_even_for_internal_records():
    auth = ActorAuthenticator()
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "classification": "internal",
            },
            "03 - Active Initiatives/INIT-000001.json": {
                **make_valid_records()["initiative"],
                "classification": "internal",
            },
            **open_task("agent-customer-intelligence"),
        }
    )
    strict_mem = MemoryService(transport, authenticator=auth, strict_auth=True)
    with pytest.raises(PermissionDeniedError):
        strict_mem.get_master_index()
    with pytest.raises(PermissionDeniedError):
        strict_mem.get_record("03 - Active Initiatives", "INIT-000001")

    ci = auth.issue("agent-customer-intelligence")
    assert strict_mem.get_master_index(caller=ci)["schema_version"] == "1.0.0"
    assert strict_mem.get_record("03 - Active Initiatives", "INIT-000001", caller=ci)["id"] == "INIT-000001"


def test_local_tfidf_semantic_retriever_and_memory_service_bridge():
    records = make_valid_records()
    docs = [
        {
            **records["knowledge"],
            "id": "KB-000101",
            "title": "Phonemic Blending Worksheets",
            "statement": "Early readers practice sounding out consonant vowel consonant words.",
            "classification": "internal",
            "provenance": [{"source_record_id": "EVD-1"}],
        },
        {
            **records["knowledge"],
            "id": "KB-000102",
            "title": "Pinterest Pin Scheduling",
            "statement": "Best times to schedule seasonal classroom printables.",
            "classification": "internal",
            "provenance": [{"source_record_id": "EVD-2"}],
        },
    ]
    retriever = LocalTfIdfSemanticRetriever(docs)
    hits = retriever.search("blending consonant vowel words", limit=2)
    assert hits[0]["id"] == "KB-000101"
    assert hits[0]["semantic_score"] > 0

    auth = ActorAuthenticator()
    ci = auth.issue("agent-customer-intelligence")
    transport = InMemoryTestDriveTransport(
        initial_files={
            "00 - Master Index and Context/Master-Memory-Index.json": {
                "schema_version": "1.0.0",
                "classification": "internal",
            },
            "02 - Shared Business Knowledge/KB-000101.json": docs[0],
        }
    )
    mem = MemoryService(transport, authenticator=auth)
    rollout = RolloutController(mem)
    cos = auth.issue("agent-chief-of-staff")
    rollout.transition_phase("shadow", actor=cos, reason="test")
    rollout.transition_phase("pilot", actor=cos, reason="test")
    resp = mem.retrieve_hybrid(
        RetrievalRequest(query="sounding out consonant vowel"),
        caller=ci,
        semantic_retriever=retriever,
    )
    assert any(r.record_id == "KB-000101" and "semantic" in r.retrieval_methods for r in resp.results)


def test_weight_validation_and_recency_decay():
    valid = {
        "task_relevance": 0.30,
        "source_authority": 0.25,
        "exactness_or_relationship": 0.15,
        "temporal_relevance": 0.15,
        "validation_and_provenance": 0.10,
        "confidence": 0.05,
    }
    assert validate_weights(valid) == valid

    with pytest.raises(ValueError, match="sum to 1.0"):
        validate_weights({**valid, "confidence": 0.50})
    with pytest.raises(ValueError, match="Missing ranking weight"):
        validate_weights({"task_relevance": 1.0})

    assert compute_recency_score(0) == 1.0
    assert compute_recency_score(90, half_life_days=90) == 0.5
    assert compute_recency_score(None) == 0.5
