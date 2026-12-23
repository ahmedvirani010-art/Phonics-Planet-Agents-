"""Repository integrity gate. Exits 1 on any critical or high finding.

Usage:
    python scripts/validation/validate_repo.py [--format text|json] [--out FILE]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import yaml

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.agent_registry import AgentRegistry
from core.authority_integrity import check_authority
from core.code_integrity import (
    check_imports,
    check_removed_names,
    check_schema_ids,
    check_secrets,
    check_test_reach,
    check_uncalled,
)
from core.component_integrity import (
    check_agent_skills,
    check_contract,
    check_exceptions,
    check_skill_mentions,
    check_skills,
    load_skills,
    schema_entries,
)
from core.config import REPO_ROOT
from core.doc_integrity import check_docs
from core.exceptions import PluginError, RegistryError, WorkflowError
from core.findings import SEVERITIES, Finding, finding
from core.workflow_engine import WorkflowEngine
from integrations.plugins.registry import PluginRegistry
from scripts.governance.enforcer import AGENT_ACTION_ALLOWLIST
from scripts.validation.system_inventory import build, list_files
from services.validation_service import ValidationService

PIPELINE = "workflows/end-to-end-product-pipeline.yaml"
EXCEPTIONS = "governance/integrity-exceptions.yaml"
_LOCATION = re.compile(r"([\w.\-/]+\.(?:py|md|yaml|yml|json|toml))(?::(\d+))?")
# Inventory class -> rule.
_INVENTORY = {
    "unreachable": "PP401",
    "duplicate-code": "PP402",
    "duplicate-file": "PP403",
    "orphan": "PP404",
    "duplicate-prose": "PP406",
    "unclear-ownership": "PP407",
    "undefined-tool": "PP408",
    "dynamic-import": "PP410",
}


def _evidence(item: dict) -> tuple[str, int | None]:
    """Split "path:line" evidence; the line is optional."""
    path, _, line = item["evidence"][0].rpartition(":")
    if path and line.isdigit():
        return path, int(line)
    return item["evidence"][0], None


def check_references(root: Path, reports: dict) -> list[Finding]:
    """Unresolved references outside historical files, and calls to deprecated schemas."""
    found = []
    for item in reports["findings.json"]:
        if item["class"] != "unresolved-reference" or item["severity"] == "info":
            continue
        if item["detail"].startswith("Unparseable YAML"):
            continue  # reported as PP101
        path, line = _evidence(item)
        if item["detail"].startswith("Syntax error"):
            found.append(finding("PP306", path, f"{item['detail']} in {path}", line=line))
            continue
        message = f"Unresolved reference {item['subject']} at {', '.join(item['evidence'])}"
        found.append(finding("PP301", path, message, line=line))
    if not (root / "schemas" / "schema-versions.yaml").is_file():
        return found
    deprecated = {
        f"schemas/{name}.schema.json"
        for name, meta in schema_entries(root).items()
        if meta.get("status") == "deprecated"
    }
    found += [
        finding(
            "PP302",
            e["source"],
            f"Deprecated schema {e['target']} is used at {e['source']}:{e['line']}",
            line=e["line"],
        )
        for e in reports["graph.json"]
        if e["target"] in deprecated
        and e["kind"] == "schema-validate"
        and not e["source"].startswith("tests/")
    ]
    return found


def _located(root: Path, rule: str, message: str, fallback: str) -> Finding:
    """Take the file and line from a check's message when it names one."""
    message = message.replace("\\", "/")  # Windows paths
    for prefix in (root.resolve().as_posix(), root.as_posix()):
        message = message.replace(prefix + "/", "")
    for match in _LOCATION.finditer(message):
        if (root / match[1]).is_file():
            line = int(match[2]) if match[2] else None
            return finding(rule, match[1], message, line=line)
    agent = re.search(r"[Aa]gent[- ]'?(?:agent-)?([a-z]+(?:-[a-z]+)+)", message)
    if rule == "PP201" and agent and (root / "agents" / agent[1]).is_dir():
        return finding(rule, f"agents/{agent[1]}", message)
    return finding(rule, fallback, message)


def _split(message: str) -> list[str]:
    """One entry per problem; indented lines belong to the line above."""
    entries: list[str] = []
    for line in message.splitlines():
        if entries and line[:1] in {" ", "\t"}:
            entries[-1] += "\n" + line
        elif line:
            entries.append(line)
    return entries


def _check_data_files(root: Path, files: list[str]) -> list[Finding]:
    found = []
    for name in files:
        if name.endswith(".py"):
            try:
                (root / name).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                found.append(finding("PP306", name, f"Unreadable Python file {name}: {exc}"))
        if name.endswith((".yaml", ".yml")):
            try:
                yaml.safe_load((root / name).read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
                found.append(finding("PP101", name, f"Invalid YAML {name}: {exc}"))
    schemas_dir = root / "schemas"
    if not schemas_dir.is_dir():
        return found
    broken = []
    for path in sorted(schemas_dir.glob("*.schema.json")):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            where = path.relative_to(root).as_posix()
            broken.append(finding("PP102", where, f"Invalid JSON Schema {where}: {exc}"))
    found += broken + check_schema_ids(root)
    if not broken:
        try:
            errors = ValidationService(schemas_dir=schemas_dir).validate_all_schemas()
        except Exception as exc:  # noqa: BLE001 - a bad schema must be reported, not crash
            errors = [f"Schemas could not be loaded: {type(exc).__name__}: {exc}"]
        found += [_located(root, "PP103", e, "schemas") for e in errors]
    return found


def _check_components(root: Path, reports: dict) -> list[Finding]:
    """Agents, pipeline, skills and exceptions, then what the exceptions waive."""
    found: list[Finding] = []
    registry: AgentRegistry | None = None
    if (root / "agents").is_dir():
        try:
            registry = AgentRegistry.from_directory(
                root / "agents",
                policy_path=root / "governance" / "agent-registry-policy.yaml",
            )
        except RegistryError as exc:
            found += [_located(root, "PP201", e, "agents") for e in _split(str(exc))]
            found.append(
                finding(
                    "PP201",
                    "agents",
                    "Pipeline, skill and exception checks were skipped: agent registry is invalid",
                )
            )
    if registry is None:
        return found
    if (root / PIPELINE).is_file():
        try:
            WorkflowEngine(registry=registry).load_and_validate(root / PIPELINE)
        except WorkflowError as exc:
            found += [_located(root, "PP202", e, PIPELINE) for e in _split(str(exc))]
    skills, skill_errors = load_skills(root)
    skill_errors += check_skills(skills, registry)
    skill_errors += check_skill_mentions(root, skills, registry)
    skill_errors += check_agent_skills(root, skills)
    agents = {a.agent_id for a in registry.list_agents()}
    found += [_located(root, "PP205", e, "agents") for e in check_authority(root, skills, agents)]
    if (root / "governance" / "permission-contract.yaml").is_file():
        contract_errors = check_contract(root, set(AGENT_ACTION_ALLOWLIST))
        found += [_located(root, "PP201", e, "agents") for e in contract_errors]
    return found + [_located(root, "PP203", e, "skills") for e in skill_errors]


def _check_plugins(root: Path) -> list[Finding]:
    try:
        PluginRegistry.from_directory(root / ".agents" / "plugins")
    except PluginError as exc:
        return [_located(root, "PP203", str(exc), ".agents/plugins")]
    return []


def _apply_exceptions(root: Path, found: list[Finding]) -> list[Finding]:
    """Mark waived findings and report bad, expired or unused exceptions."""
    if not (root / EXCEPTIONS).is_file() or any(f.rule == "PP201" for f in found):
        return found
    skills, _ = load_skills(root)
    unreachable = frozenset(f.subject for f in found if f.rule == "PP401")
    waivable = frozenset(f"{f.rule}:{f.subject}" for f in found if f.severity == "medium")
    errors, waived = check_exceptions(root, skills, unreachable=unreachable, findings=waivable)

    def is_waived(f: Finding) -> bool:
        if f.severity not in {"medium", "low"}:
            return False
        if ("finding", f"{f.rule}:{f.subject}") in waived:
            return True
        if f.rule == "PP401":
            return ("no-runtime-caller", f.subject) in waived
        if f.rule == "PP404" and f.subject.startswith("skills/"):
            return ("unused-skill", f.subject.split("/")[-2]) in waived
        return False

    marked = [replace(f, waived=True) if is_waived(f) else f for f in found]
    return marked + [_located(root, "PP204", e, EXCEPTIONS) for e in errors]


def _inventory_findings(reports: dict) -> list[Finding]:
    found = []
    for item in reports["findings.json"]:
        rule = _INVENTORY.get(item["class"])
        if rule is None:
            continue
        path, line = _evidence(item)
        found.append(
            finding(
                rule,
                path,
                f"{item['subject']}: {item['detail']}",
                line=line,
                severity=item["severity"],
                subject=item["subject"],
            )
        )
    return found


def _stage(
    root: Path, found: list[Finding], name: str, check: Callable[[], list[Finding]], fallback: str = "."
) -> bool:
    """Add a check's findings. A check that raises becomes a finding, not a traceback."""
    try:
        found += check()
    except Exception as exc:  # noqa: BLE001 - one bad input must not hide the other checks
        message = f"Check '{name}' could not run: {type(exc).__name__}: {exc}"
        found.append(_located(root, "PP105", message, fallback))
        return False
    return True


def collect(root: Path = REPO_ROOT) -> list[Finding]:
    """Every finding, in a stable order."""
    root = root.resolve()
    files = [
        f
        for f in list_files(root)
        if not {".git", ".venv", "node_modules"} & set(f.split("/"))
    ]
    found: list[Finding] = []
    reports: dict = {}

    def scan() -> list[Finding]:
        reports.update(build(root))
        return []

    _stage(root, found, "data files", lambda: _check_data_files(root, files))
    _stage(root, found, "plugins", lambda: _check_plugins(root), ".agents/plugins")
    if _stage(root, found, "inventory", scan):
        _stage(root, found, "components", lambda: _check_components(root, reports))
        _stage(root, found, "references", lambda: check_references(root, reports))
        _stage(root, found, "test reach", lambda: check_test_reach(files, reports["graph.json"]))
        _stage(root, found, "inventory findings", lambda: _inventory_findings(reports))
    _stage(
        root,
        found,
        "external integrations",
        lambda: [
            _located(root, "PP206", e, "governance/permission-contract.yaml")
            for e in validate_external_integrations(root)
        ],
    )
    _stage(root, found, "docs", lambda: [_located(root, "PP303", e, "docs") for e in check_docs(root)])
    _stage(root, found, "secrets", lambda: check_secrets(root, files))
    _stage(root, found, "imports", lambda: check_imports(root, files), "pyproject.toml")
    _stage(root, found, "uncalled functions", lambda: check_uncalled(root, files))
    _stage(root, found, "removed names", lambda: check_removed_names(root, files))
    waived: list[Finding] = []
    if _stage(root, waived, "exceptions", lambda: _apply_exceptions(root, found)):
        found = waived
    else:
        found += waived
    return sorted(found, key=Finding.sort_key)


def validate_external_integrations(root: Path = REPO_ROOT) -> list[str]:
    """Check permission alignment between permission-contract.yaml, agent TOOLS.yaml, and ToolRegistry."""
    errors: list[str] = []
    contract_path = root / "governance" / "permission-contract.yaml"
    if not contract_path.is_file():
        return errors

    contract = yaml.safe_load(contract_path.read_text(encoding="utf-8")) or {}
    ext = contract.get("external_integrations")
    if not isinstance(ext, dict):
        return errors

    from integrations.registry import DEFAULT_CAPABILITY_PERMISSIONS

    expected_by_provider: dict[str, set[str]] = {
        "etsy": set(ext.get("etsy", {}).get("authorized_agents", [])),
        "playwright": set(ext.get("playwright", {}).get("authorized_agents", [])),
        "profittree": set(ext.get("profittree", {}).get("authorized_agents", [])),
    }
    canva_read = set(ext.get("canva", {}).get("read_agents", []))
    canva_write = set(ext.get("canva", {}).get("write_agents_requiring_approval", []))

    for cap_id, agents in sorted(DEFAULT_CAPABILITY_PERMISSIONS.items()):
        provider = cap_id.split(".", 1)[0]
        if provider in expected_by_provider:
            expected = expected_by_provider[provider]
        elif cap_id == "canva.create_design":
            expected = canva_write
        elif provider == "canva":
            expected = canva_read
        else:
            errors.append(f"Unknown provider '{provider}' in DEFAULT_CAPABILITY_PERMISSIONS ({cap_id})")
            continue
        if set(agents) != expected:
            errors.append(
                f"Permission drift for '{cap_id}': registry={sorted(agents)} "
                f"vs permission-contract.yaml={sorted(expected)}"
            )

    # Verify each agent's TOOLS.yaml canonical_integrations matches DEFAULT_CAPABILITY_PERMISSIONS.
    agents_dir = root / "agents"
    if agents_dir.is_dir():
        for tools_path in sorted(agents_dir.glob("*/TOOLS.yaml")):
            data = yaml.safe_load(tools_path.read_text(encoding="utf-8")) or {}
            agent_id = data.get("agent_id")
            if not agent_id:
                continue
            auth_tools = data.get("authorized_tools") or {}
            declared = set(
                (auth_tools.get("canonical_integrations") or {}).get("capabilities") or []
            )
            expected_caps = {
                cap_id for cap_id, agents in DEFAULT_CAPABILITY_PERMISSIONS.items() if agent_id in agents
            }
            if declared != expected_caps:
                errors.append(
                    f"TOOLS.yaml drift for '{agent_id}': declared={sorted(declared)} "
                    f"vs registry={sorted(expected_caps)}"
                )

    # Detect unexpected duplicate legacy integration directories.
    integrations_dir = root / "integrations"
    allowed_dirs = {"command_centre", "google_drive", "plugins", "etsy", "playwright", "canva", "profittree", "__pycache__"}
    if integrations_dir.is_dir():
        for child in sorted(p for p in integrations_dir.iterdir() if p.is_dir()):
            if child.name not in allowed_dirs:
                errors.append(f"Unexpected or legacy integration directory detected: {child}")

    return errors


def validate_repository(root: Path = REPO_ROOT) -> list[str]:
    """Messages of the findings that fail the gate."""
    return [f.message for f in collect(root) if f.blocking]


def render(findings: list[Finding], fmt: str) -> str:
    counts = Counter(f.severity for f in findings if not f.waived)
    summary = {s: counts[s] for s in SEVERITIES}
    waived = sum(f.waived for f in findings)
    failed = any(f.blocking for f in findings)
    if fmt == "json":
        report = {
            "passed": not failed,
            "summary": summary,
            "waived": waived,
            "findings": [f.to_dict() for f in findings],
        }
        return json.dumps(report, indent=2, sort_keys=True)
    lines = []
    for f in findings:
        if f.waived or f.severity not in {"critical", "high", "medium"}:
            continue
        where = f"{f.path}:{f.line}" if f.line else f.path
        label = "ERROR" if f.blocking else "WARNING"
        message = f.message.removeprefix(f"{f.path}: ")
        lines.append(f"{label}: {f.rule} {f.severity} {where}: {message}")
        lines.append(f"  fix: {f.remediation}")
    lines.append(", ".join(f"{s}={n}" for s, n in summary.items()) + f", waived={waived}")
    lines.append("Repository validation failed." if failed else "Repository validation passed.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--out", type=Path, help="write the report to a file")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    findings = collect(args.root)
    report = render(findings, args.format)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report + "\n", encoding="utf-8", newline="\n")
    else:
        print(report)
    return 1 if any(f.blocking for f in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
