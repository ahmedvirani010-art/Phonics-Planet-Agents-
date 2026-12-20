"""Four-tier storage adapters over ephemeral memory and Google Drive transport."""

from __future__ import annotations

import copy
from datetime import UTC, datetime
from typing import Any

from core.exceptions import (
    ConcurrencyConflictError,
    PermissionDeniedError,
    RecordNotFoundError,
    WriteVerificationError,
)
from integrations.google_drive.transport import DriveTransport
from services.governance_service import AGENT_WORKING_MEMORY_FOLDERS
from services.memory.contracts import MemoryTier, SearchHit, SearchQuery
from services.memory_service import (
    MASTER_INDEX_PATH,
    DrivePathBuilder,
    MemoryService,
    WriteResult,
)
from services.validation_service import ValidationService

DEFAULT_COMPILED_LAYER = "02 - Shared Business Knowledge/Compiled"
DEFAULT_LINKS_LAYER = "02 - Shared Business Knowledge/Links"
DEFAULT_COS_WORKING_FOLDER = "07 - Agent Working Memory/Chief of Staff"
DEFAULT_WORKING_ROOT = "07 - Agent Working Memory"


def _parse_iso_datetime(raw: str) -> datetime:
    return datetime.fromisoformat(raw)


def _matches_query(record: dict[str, Any], query: SearchQuery) -> float | None:
    """Return relevance score (>0) if record matches SearchQuery, else None."""
    rec_id = str(record.get("id", ""))
    status = str(record.get("status", ""))

    if not query.include_superseded and status in {"superseded", "archived"}:
        return None
    if query.record_ids and rec_id not in query.record_ids:
        return None
    if query.status and status != query.status:
        return None
    if query.owner and record.get("owner") != query.owner:
        return None
    if query.tags:
        rec_tags = set(record.get("tags") or ())
        if not set(query.tags).issubset(rec_tags):
            return None
    for key, expected in query.filters.items():
        if record.get(key) != expected:
            return None

    score = 1.0
    if query.text:
        needle = query.text.strip().lower()
        haystack_parts = [
            rec_id,
            str(record.get("title", "")),
            str(record.get("summary", "")),
            str(record.get("statement", "")),
            str(record.get("finding", "")),
            str(record.get("objective", "")),
        ]
        claims = record.get("claims")
        if isinstance(claims, list):
            haystack_parts.extend(str(c.get("text", "")) for c in claims if isinstance(c, dict))
        haystack = " ".join(haystack_parts).lower()
        if needle not in haystack:
            return None
        score += 1.0 if needle in str(record.get("title", "")).lower() else 0.5
        if needle == rec_id.lower():
            score += 2.0

    return score


class InMemorySessionAdapter:
    """Tier 1 (Session): ephemeral in-process store; never persists to Drive or GitHub."""

    tier = MemoryTier.SESSION

    def __init__(self) -> None:
        self._sessions: dict[str, dict[str, Any]] = {}

    def _is_expired(self, record: dict[str, Any], now: datetime | None = None) -> bool:
        expires_at = record.get("expires_at")
        if not expires_at:
            return False
        current = now or datetime.now(UTC)
        return current >= _parse_iso_datetime(str(expires_at))

    def read(
        self,
        record_id: str,
        *,
        layer: str | None = None,
        now: datetime | None = None,
    ) -> tuple[str, dict[str, Any]]:
        if record_id not in self._sessions:
            raise RecordNotFoundError(f"Session record not found: '{record_id}'")
        record = copy.deepcopy(self._sessions[record_id])
        if self._is_expired(record, now=now):
            record["status"] = "expired"
            self._sessions[record_id] = copy.deepcopy(record)
            raise RecordNotFoundError(f"Session record expired: '{record_id}'")
        return f"session://{record_id}", record

    def search(self, query: SearchQuery, *, layer: str | None = None) -> list[SearchHit]:
        hits: list[SearchHit] = []
        for rec_id in sorted(self._sessions):
            raw = self._sessions[rec_id]
            if self._is_expired(raw):
                continue
            score = _matches_query(raw, query)
            if score is not None:
                hits.append(
                    SearchHit(
                        record_id=rec_id,
                        tier=self.tier,
                        layer="session",
                        path=f"session://{rec_id}",
                        record=copy.deepcopy(raw),
                        score=score,
                    )
                )
        hits.sort(key=lambda h: (-h.score, h.record_id))
        return hits[: query.limit]

    def write(
        self,
        schema_name: str,
        record: dict[str, Any],
        *,
        layer: str | None = None,
    ) -> WriteResult:
        rec_id = str(record["id"])
        if rec_id in self._sessions:
            raise ConcurrencyConflictError(f"Session record already exists: '{rec_id}'")
        stored = copy.deepcopy(record)
        stored.setdefault("record_version", 1)
        self._sessions[rec_id] = stored
        return WriteResult(
            path=f"session://{rec_id}",
            record_id=rec_id,
            record_version=int(stored["record_version"]),
            verified=True,
        )

    def update(
        self,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        *,
        expected_version: int,
        layer: str | None = None,
    ) -> WriteResult:
        if record_id not in self._sessions:
            raise RecordNotFoundError(f"Session record not found: '{record_id}'")
        if updated_record.get("id") != record_id:
            raise ValueError(
                f"Updated record id '{updated_record.get('id')}' does not match target '{record_id}'"
            )
        current = self._sessions[record_id]
        current_ver = int(current.get("record_version", 1))
        if current_ver != expected_version:
            raise ConcurrencyConflictError(
                f"Version conflict on session '{record_id}': "
                f"expected v{expected_version}, found v{current_ver}"
            )
        next_ver = int(updated_record.get("record_version", expected_version + 1))
        if next_ver != expected_version + 1:
            raise ValueError(
                f"Updated session record must increment record_version to {expected_version + 1}"
            )
        stored = copy.deepcopy(updated_record)
        stored["record_version"] = next_ver
        self._sessions[record_id] = stored
        return WriteResult(
            path=f"session://{record_id}",
            record_id=record_id,
            record_version=next_ver,
            verified=True,
        )

    def delete(self, record_id: str) -> None:
        self._sessions.pop(record_id, None)


class DriveWorkingStateAdapter:
    """Tier 2 (Working State): per-agent Drive-backed working memory with checkpoints."""

    tier = MemoryTier.WORKING

    def __init__(
        self,
        transport: DriveTransport,
        *,
        memory_service: MemoryService | None = None,
        root_layer: str = DEFAULT_WORKING_ROOT,
        validator: ValidationService | None = None,
    ) -> None:
        self.transport = transport
        self._validator = validator or ValidationService()
        self._memory = memory_service or MemoryService(transport, validator=self._validator)
        self.root_layer = DrivePathBuilder.normalize(root_layer)

    @staticmethod
    def folder_for_agent(agent_id: str) -> str:
        if agent_id in AGENT_WORKING_MEMORY_FOLDERS:
            return DrivePathBuilder.normalize(AGENT_WORKING_MEMORY_FOLDERS[agent_id])
        if agent_id == "agent-chief-of-staff":
            return DEFAULT_COS_WORKING_FOLDER
        return f"{DEFAULT_WORKING_ROOT}/{DrivePathBuilder.normalize(agent_id)}"

    def _resolve_layer(self, layer: str | None) -> str:
        if not layer:
            return self.root_layer
        normalized = DrivePathBuilder.normalize(layer)
        if normalized != self.root_layer and not normalized.startswith(f"{self.root_layer}/"):
            raise PermissionDeniedError(
                f"Working state tier cannot access layer outside '{self.root_layer}': '{normalized}'"
            )
        return normalized

    def read(self, record_id: str, *, layer: str | None = None) -> tuple[str, dict[str, Any]]:
        target_layer = self._resolve_layer(layer)
        path = DrivePathBuilder.record_path(target_layer, record_id)
        try:
            return path, self.transport.read_json(path)
        except FileNotFoundError as exc:
            # If caller queried root working memory without an agent subfolder, search subfolders.
            if layer is None:
                suffix = f"/{DrivePathBuilder.normalize(record_id)}.json"
                for candidate in self.transport.list_paths(f"{self.root_layer}/"):
                    if candidate.endswith(suffix):
                        return candidate, self.transport.read_json(candidate)
            raise RecordNotFoundError(f"Working state record not found: '{path}'") from exc

    def search(self, query: SearchQuery, *, layer: str | None = None) -> list[SearchHit]:
        prefix = f"{self._resolve_layer(layer)}/"
        hits: list[SearchHit] = []
        for path in self.transport.list_paths(prefix):
            if "/Idempotency/" in path or "/Checkpoints/" in path:
                continue
            record = self.transport.read_json(path)
            score = _matches_query(record, query)
            if score is not None:
                rec_layer = path.rsplit("/", 1)[0]
                hits.append(
                    SearchHit(
                        record_id=str(record.get("id", "")),
                        tier=self.tier,
                        layer=rec_layer,
                        path=path,
                        record=record,
                        score=score,
                    )
                )
        hits.sort(key=lambda h: (-h.score, h.record_id))
        return hits[: query.limit]

    def write(
        self,
        schema_name: str,
        record: dict[str, Any],
        *,
        layer: str | None = None,
    ) -> WriteResult:
        target_layer = self._resolve_layer(layer or self.folder_for_agent(str(record["agent_id"])))
        return self._memory.create_record(target_layer, schema_name, record)

    def update(
        self,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        *,
        expected_version: int,
        layer: str | None = None,
    ) -> WriteResult:
        target_layer = self._resolve_layer(
            layer or self.folder_for_agent(str(updated_record["agent_id"]))
        )
        return self._memory.update_record(
            target_layer,
            schema_name,
            record_id,
            updated_record,
            expected_version=expected_version,
        )


class DriveCompiledKnowledgeAdapter:
    """Tier 3 (Compiled Knowledge): derived knowledge pages and typed memory links in Drive."""

    tier = MemoryTier.COMPILED

    def __init__(
        self,
        transport: DriveTransport,
        *,
        memory_service: MemoryService | None = None,
        compiled_layer: str = DEFAULT_COMPILED_LAYER,
        links_layer: str = DEFAULT_LINKS_LAYER,
        validator: ValidationService | None = None,
    ) -> None:
        self.transport = transport
        self._validator = validator or ValidationService()
        self._memory = memory_service or MemoryService(transport, validator=self._validator)
        self.compiled_layer = DrivePathBuilder.normalize(compiled_layer)
        self.links_layer = DrivePathBuilder.normalize(links_layer)

    def _resolve_layer(self, layer: str | None) -> str:
        if not layer:
            return self.compiled_layer
        normalized = DrivePathBuilder.normalize(layer)
        allowed_roots = (self.compiled_layer, self.links_layer)
        if not any(normalized == root or normalized.startswith(f"{root}/") for root in allowed_roots):
            raise PermissionDeniedError(
                f"Compiled knowledge tier cannot access layer outside compiled/links roots: "
                f"'{normalized}'"
            )
        return normalized

    def read(self, record_id: str, *, layer: str | None = None) -> tuple[str, dict[str, Any]]:
        if layer is None and record_id.startswith("LNK-"):
            target_layer = self.links_layer
        else:
            target_layer = self._resolve_layer(layer)
        path = DrivePathBuilder.record_path(target_layer, record_id)
        try:
            return path, self.transport.read_json(path)
        except FileNotFoundError as exc:
            raise RecordNotFoundError(f"Compiled memory record not found: '{path}'") from exc

    def search(self, query: SearchQuery, *, layer: str | None = None) -> list[SearchHit]:
        prefix = f"{self._resolve_layer(layer)}/"
        hits: list[SearchHit] = []
        for path in self.transport.list_paths(prefix):
            record = self.transport.read_json(path)
            score = _matches_query(record, query)
            if score is not None:
                rec_layer = path.rsplit("/", 1)[0]
                hits.append(
                    SearchHit(
                        record_id=str(record.get("id", "")),
                        tier=self.tier,
                        layer=rec_layer,
                        path=path,
                        record=record,
                        score=score,
                    )
                )
        hits.sort(key=lambda h: (-h.score, h.record_id))
        return hits[: query.limit]

    def write(
        self,
        schema_name: str,
        record: dict[str, Any],
        *,
        layer: str | None = None,
    ) -> WriteResult:
        target_layer = self.links_layer if schema_name == "memory-link" else self._resolve_layer(layer)
        return self._memory.create_record(target_layer, schema_name, record)

    def update(
        self,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        *,
        expected_version: int,
        layer: str | None = None,
    ) -> WriteResult:
        target_layer = self.links_layer if schema_name == "memory-link" else self._resolve_layer(layer)
        return self._memory.update_record(
            target_layer,
            schema_name,
            record_id,
            updated_record,
            expected_version=expected_version,
        )

    def list_links_for(self, record_id: str) -> list[dict[str, Any]]:
        """Return all typed memory links referencing record_id as source or target."""
        links: list[dict[str, Any]] = []
        for path in self.transport.list_paths(f"{self.links_layer}/"):
            rec = self.transport.read_json(path)
            if rec.get("source_id") == record_id or rec.get("target_id") == record_id:
                links.append(rec)
        return links

    def next_link_id(self) -> str:
        """Generate the next deterministic sequential LNK-XXXXXX ID."""
        existing = self.transport.list_paths(f"{self.links_layer}/")
        max_num = 0
        for path in existing:
            stem = path.rsplit("/", 1)[-1].removesuffix(".json")
            if stem.startswith("LNK-") and stem[4:].isdigit():
                max_num = max(max_num, int(stem[4:]))
        return f"LNK-{max_num + 1:06d}"


class DriveAuthoritativeAdapter:
    """Tier 4 (Authoritative): wraps existing MemoryService preserving all Drive protections."""

    tier = MemoryTier.AUTHORITATIVE

    def __init__(
        self,
        memory_service: MemoryService,
        *,
        default_layer: str = "02 - Shared Business Knowledge",
    ) -> None:
        self.memory_service = memory_service
        self.transport = memory_service.transport
        self.default_layer = DrivePathBuilder.normalize(default_layer)

    def _resolve_layer(self, layer: str | None) -> str:
        return DrivePathBuilder.normalize(layer) if layer else self.default_layer

    def read(self, record_id: str, *, layer: str | None = None) -> tuple[str, dict[str, Any]]:
        target_layer = self._resolve_layer(layer)
        path = DrivePathBuilder.record_path(target_layer, record_id)
        try:
            return path, self.transport.read_json(path)
        except FileNotFoundError as exc:
            if layer is None:
                suffix = f"/{DrivePathBuilder.normalize(record_id)}.json"
                for candidate in self.transport.list_paths(f"{self.default_layer}/"):
                    if candidate.endswith(suffix):
                        return candidate, self.transport.read_json(candidate)
            raise RecordNotFoundError(f"Authoritative record not found: '{path}'") from exc

    def search(self, query: SearchQuery, *, layer: str | None = None) -> list[SearchHit]:
        prefix = f"{self._resolve_layer(layer)}/"
        hits: list[SearchHit] = []
        for path in self.transport.list_paths(prefix):
            if path == MASTER_INDEX_PATH:
                continue
            record = self.transport.read_json(path)
            score = _matches_query(record, query)
            if score is not None:
                rec_layer = path.rsplit("/", 1)[0]
                hits.append(
                    SearchHit(
                        record_id=str(record.get("id", "")),
                        tier=self.tier,
                        layer=rec_layer,
                        path=path,
                        record=record,
                        score=score,
                    )
                )
        hits.sort(key=lambda h: (-h.score, h.record_id))
        return hits[: query.limit]

    def write(
        self,
        schema_name: str,
        record: dict[str, Any],
        *,
        layer: str | None = None,
    ) -> WriteResult:
        return self.memory_service.create_record(self._resolve_layer(layer), schema_name, record)

    def update(
        self,
        schema_name: str,
        record_id: str,
        updated_record: dict[str, Any],
        *,
        expected_version: int,
        layer: str | None = None,
    ) -> WriteResult:
        return self.memory_service.update_record(
            self._resolve_layer(layer),
            schema_name,
            record_id,
            updated_record,
            expected_version=expected_version,
        )

    def write_archive_copy(self, record_id: str, archived_record: dict[str, Any]) -> str:
        """Write an immutable archive snapshot into 99 - Archive after governance approval."""
        archive_path = DrivePathBuilder.record_path(
            "99 - Archive",
            f"{record_id}-v{archived_record['record_version']}",
        )
        self.transport.write_json(archive_path, archived_record)
        persisted = self.transport.read_json(archive_path)
        if persisted != archived_record:
            raise WriteVerificationError(f"Archive copy verification failed for {archive_path}")
        return archive_path
