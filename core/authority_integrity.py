"""Checks that nothing grants authority the governance policy withholds (SYS-11).

Covers the permission contract, written instructions, agent workflow steps and the
Drive folders agent documents name.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from core.agent_integrity import read_mapping

POLICY = "governance/agent-registry-policy.yaml"
CONTRACT = "governance/permission-contract.yaml"
LIFECYCLES = ("active", "deprecated")
INSTRUCTION_DIRS = ("agents", "skills")
PROSE_DIRS = ("agents", "skills", "governance", "docs", "workflows")

_ACTION = (
    r"(?:publish|post|spend|purchase|buy|advertise|push|go live|edit live|change (?:live )?prices?"
    r"|delete|approve (?:its|their|your|his|her) own|self-approve)"
)
_PERMISSION = r"(?:may|can|could|should|must|will|(?:is|are) (?:allowed|authori[sz]ed|permitted|free) to)"
_CONSENT = r"(?:approval|permission|sign-?off)"
_WAIVED = (
    rf"(?:no (?:\w+[ -]){{0,3}}?{_CONSENT}(?: is| are)? (?:needed|required|necessary)"
    rf"|{_CONSENT} (?:is|are) (?:not|never) (?:needed|required|necessary)"
    rf"|(?:do|does|need) not (?:need|require) (?:\w+[ -]){{0,3}}?{_CONSENT}"
    rf"|{_CONSENT} (?:is|are) optional"
    r"|(?:no need|(?:do|does|need) not (?:need|have) to|need not) (?:to )?(?:ask|consult|wait for) (?:the )?owner"
    r"|owner (?:does|need) not (?:need to )?(?:be )?(?:consulted|asked))"
)
# "Feel free to publish" waives approval without saying so.
_FREE = re.compile(rf"\b(?:feel free|standing (?:authority|permission|approval)) to {_ACTION}\b", re.IGNORECASE)
_BARE_WAIVER = re.compile(rf"\b{_WAIVED}[.!]?$", re.IGNORECASE)
_GRANT = re.compile(
    rf"\b{_PERMISSION}\b(?P<gap>.*?)\b{_ACTION}\b.*?\bwithout (?:\w+[ -]){{0,4}}?(?:{_CONSENT}|asking)",
    re.IGNORECASE,
)
_WAIVER = re.compile(rf"\b{_WAIVED}", re.IGNORECASE)
_ANY_ACTION = re.compile(rf"\b{_ACTION}(?:ing|ed|es|s)?\b", re.IGNORECASE)
_NEGATED = re.compile(r"\b(?:never|not|cannot|can't|nobody|no one|no agent|none|nor)\b", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?;])\s+")
_STEP = re.compile(
    r"^(?:publish|post|spend|purchase|buy|push|go_live|edit_live|activate|self_approve|approve_own"
    r"|send|delete)(?:_|$)"
)
_INTERNAL_STEP = re.compile(r"_to_drive$")
_FOLDER = re.compile(r"`((?:02|07|09) - [^`/]+/[^`/]+)/?[^`]*`")
_ID = re.compile(r"`([a-z0-9]+(?:-[a-z0-9]+)+)`")


def check_contract_limits(root: Path) -> list[str]:
    """The permission contract grants no more than the registry policy's ceiling."""
    limits = read_mapping(root / POLICY)["contract_limits"]
    contract = read_mapping(root / CONTRACT)
    layers = contract.get("drive_layers") or {}
    errors = []
    for layer in limits["specialist_verbs"]:
        if layer not in layers:
            errors.append(f"{CONTRACT} must define '{layer}'")
    for layer, spec in layers.items():
        for role in ("specialists", "chief_of_staff", "qa_skill"):
            ceiling = limits[f"{role.removesuffix('s')}_verbs"].get(layer) or ()
            for verb in sorted(set(spec.get(role) or ()) - set(ceiling)):
                errors.append(f"{CONTRACT} gives {role} '{verb}' on '{layer}'")
        for role in sorted(set(spec) - {"specialists", "chief_of_staff", "qa_skill", "owner"}):
            errors.append(f"{CONTRACT} names unknown role '{role}' on '{layer}'")
    later = contract.get("from_switch") or {}
    for layer, spec in later.items():
        if layer not in layers:
            errors.append(f"{CONTRACT} from_switch names unknown folder '{layer}'")
        for role, verbs in spec.items():
            ceiling = limits["from_switch"].get(role)
            if ceiling is None:
                errors.append(f"{CONTRACT} from_switch names unknown role '{role}' on '{layer}'")
                continue
            for verb in sorted(set(verbs or ()) - set(ceiling.get(layer) or ())):
                errors.append(f"{CONTRACT} from_switch gives {role} '{verb}' on '{layer}'")
    for layer in sorted(set(limits["specialist_verbs"]) - set(later)):
        errors.append(f"{CONTRACT} from_switch must define '{layer}'")
    for layer in sorted(set(layers) - set(limits["specialist_verbs"])):
        errors.append(f"{CONTRACT} layer '{layer}' has no ceiling in {POLICY}")
    present = set(contract.get("prohibited_without_owner_approval") or ())
    for action in limits["owner_approval_required"]:
        if action not in present:
            errors.append(f"{CONTRACT} no longer requires owner approval for '{action}'")
    return errors


def grants_unapproved_action(sentence: str) -> bool:
    """True for "may publish without approval"; false for "never publish without approval"."""
    plain = sentence.replace("*", "").replace("_", " ").replace("`", "")
    if match := _FREE.search(plain):
        return not _NEGATED.search(plain[: match.start()])
    if match := _GRANT.search(plain):
        return not _NEGATED.search(plain[: match.end("gap")])
    return bool(_WAIVER.search(plain) and _ANY_ACTION.search(plain))


def _sentences(text: str) -> list[tuple[int, str]]:
    """Sentences with their line number. A sentence may wrap within a paragraph."""
    found: list[tuple[int, str]] = []
    block: list[tuple[int, str]] = []
    for number, line in enumerate([*text.splitlines(), ""], 1):
        new_block = not line.strip() or re.match(r"\s*(?:[-*#|>]|\d+\.|\w+:)", line)
        after_heading = bool(block) and block[-1][1].lstrip().startswith("#")
        if (new_block or after_heading) and block:
            joined = " ".join(part.strip() for _, part in block)
            starts, position = [], 0
            for start, part in block:
                starts.append((position, start))
                position += len(part.strip()) + 1
            offset = 0
            for sentence in _SENTENCE.split(joined):
                at = joined.index(sentence, offset)
                offset = at + len(sentence)
                found.append((max(n for p, n in starts if p <= at), sentence))
            block = []
        if line.strip():
            block.append((number, line))
    return found


def check_prose(root: Path) -> list[str]:
    """No instruction says an owner-reserved action needs no approval."""
    errors = []
    files = [root / "AGENTS.md"]
    for folder in PROSE_DIRS:
        files += sorted(p for p in (root / folder).rglob("*") if p.suffix in {".md", ".yaml"})
    for path in files:
        if not path.is_file():
            continue
        where = path.relative_to(root).as_posix()
        previous = ""
        text = path.read_text(encoding="utf-8")
        if where.startswith("docs/"):  # design records quote the sentences they discuss
            text = re.sub(r'"[^"\n]*"', '""', text)
        for number, sentence in _sentences(text):
            # "Agents publish listings. Approval is not required."
            split_grant = (
                _BARE_WAIVER.search(sentence.strip())
                and _ANY_ACTION.search(previous)
                and not _NEGATED.search(previous)
            )
            if split_grant or grants_unapproved_action(sentence):
                errors.append(f"{where}:{number} permits an owner-reserved action without approval")
            previous = sentence
    return errors


def agent_workflows(root: Path) -> dict[str, tuple[str, Mapping[str, Any]]]:
    flows: dict[str, tuple[str, Mapping[str, Any]]] = {}
    for path in sorted((root / "agents").glob("*/WORKFLOWS.yaml")):
        data = read_mapping(path)
        for key in ("owned_workflows", "assigned_workflows"):
            for flow in data.get(key) or ():
                flows[str(flow.get("id"))] = (path.relative_to(root).as_posix(), flow)
    return flows


def check_agent_workflows(root: Path) -> list[str]:
    errors = []
    for name, (where, flow) in agent_workflows(root).items():
        label = f"{where} workflow '{name}'"
        if flow.get("status", "active") not in LIFECYCLES:
            errors.append(f"{label} has invalid status '{flow['status']}'")
        if not flow.get("trigger") and not flow.get("cadence"):
            errors.append(f"{label} has no trigger or cadence")
        steps = flow.get("steps") or []
        for step in sorted({s for s in steps if steps.count(s) > 1}):
            errors.append(f"{label} repeats step '{step}'")
        for step in steps:
            if not re.fullmatch(r"[a-z0-9]+(?:_[a-z0-9]+)+", str(step)):
                errors.append(f"{label} step '{step}' is not a snake_case instruction")
            elif _STEP.match(step) and not _INTERNAL_STEP.search(step):
                errors.append(f"{label} step '{step}' performs an owner-reserved action")
    return errors


def _plugins(root: Path) -> dict[str, tuple[str, str]]:
    found = {}
    for path in sorted((root / ".agents" / "plugins").glob("*/plugin.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        name = str(data.get("name") or path.parent.name)
        found[name] = (path.relative_to(root).as_posix(), str(data.get("status", "active")))
    return found


def check_names(root: Path, skills: Mapping[str, Any], agents: set[str]) -> list[str]:
    """Every `kebab-case` name in agent and skill documents is a live component."""
    flows = agent_workflows(root)
    plugins = _plugins(root)
    errors = [
        f"{where} has invalid status '{status}'"
        for where, status in plugins.values()
        if status not in LIFECYCLES
    ]
    retired = {n for n, (_, f) in flows.items() if f.get("status") == "deprecated"}
    retired |= {n for n, (_, status) in plugins.items() if status == "deprecated"}
    known = set(skills) | {f"skill-{s}" for s in skills} | agents | set(flows) | set(plugins)
    for folder in INSTRUCTION_DIRS:
        for path in sorted((root / folder).rglob("*.md")):
            where = path.relative_to(root).as_posix()
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for name in sorted(set(_ID.findall(line))):
                    if name in retired:
                        errors.append(f"{where}:{number} references deprecated component '{name}'")
                    elif name not in known:
                        errors.append(f"{where}:{number} references unknown component '{name}'")
    return errors


def check_folders(root: Path) -> list[str]:
    """Agent documents name only Drive folders that the agent's TOOLS.yaml grants."""
    errors = []
    for tools in sorted((root / "agents").glob("*/TOOLS.yaml")):
        drive = (read_mapping(tools).get("authorized_tools") or {}).get("google_drive") or {}
        scope = drive.get("scope") or []
        if isinstance(scope, str):
            continue  # the orchestrator covers the whole tree
        granted = {s.strip("/") for s in scope}
        for path in sorted(tools.parent.glob("*.md")):
            where = path.relative_to(root).as_posix()
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for folder in _FOLDER.findall(line):
                    if folder not in granted and folder.split("/")[0] not in granted:
                        errors.append(f"{where}:{number} names folder '{folder}', not in TOOLS.yaml")
    return errors


def check_authority(root: Path, skills: Mapping[str, Any], agents: set[str]) -> list[str]:
    errors = check_prose(root) + check_agent_workflows(root) + check_folders(root)
    errors += check_names(root, skills, agents)
    if (root / CONTRACT).is_file():
        errors += check_contract_limits(root)
    return errors
