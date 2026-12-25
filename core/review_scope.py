"""Records the QA skill may open because a deliverable under review names them."""

from __future__ import annotations

from typing import Any

from core.exceptions import DriveMemoryError
from core.write_policy import QA_AGENT, REVIEWABLE, WORKING_MEMORY, within

DELIVERABLES = "09 - Business Deliverables"
# QA writes here itself, so a link in these files must not widen what QA may read.
QA_REPORTS = f"{DELIVERABLES}/Quality Assurance"


def records_named_for_review(transport: Any, agent_id: str | None) -> frozenset[str]:
    """IDs linked from deliverables under review. Empty for every agent except the QA skill."""
    if agent_id != QA_AGENT or transport is None:
        return frozenset()
    named: set[str] = set()
    for path in transport.list_paths(f"{DELIVERABLES}/"):
        if not path.endswith(".json") or within(path, QA_REPORTS):
            continue
        try:
            doc = transport.read_json(path)
        except (DriveMemoryError, ValueError, OSError):
            continue  # an unreadable file opens nothing
        if not isinstance(doc, dict) or doc.get("status") not in REVIEWABLE:
            continue
        for key in ("related_records", "evidence_refs"):
            links = doc.get(key)
            named.update(str(link) for link in (links if isinstance(links, list) else ()))
        source = doc.get("based_on")
        if isinstance(source, dict) and source.get("record_id"):
            named.add(str(source["record_id"]))
    return frozenset(named)


def opened_by_review(path: str, named: frozenset[str]) -> bool:
    """Whether a named record sits at this path. Working memory never opens this way."""
    clean = path.strip().strip("/")
    parts = clean.split("/")
    if not named or "\\" in clean or any(part.strip() in {"", ".", ".."} for part in parts):
        return False
    if len(parts) < 2 or within(clean, WORKING_MEMORY) or not parts[-1].endswith(".json"):
        return False
    return parts[-1].removesuffix(".json") in named
