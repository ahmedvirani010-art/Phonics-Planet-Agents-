"""Repository-wide validation for YAML configs, agent frontmatter, schemas, and secret leaks."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
REQUIRED_AGENT_FILES = [
    "IDENTITY.md",
    "SOUL.md",
    "AGENTS.md",
    "RESPONSIBILITIES.md",
    "MEMORY.md",
    "TOOLS.yaml",
    "WORKFLOWS.yaml",
    "EVALUATION.md",
    "README.md",
]
REQUIRED_FRONTMATTER_KEYS = {
    "id",
    "name",
    "version",
    "status",
    "reports_to",
    "department",
    "phase",
    "authority_level",
    "memory_provider",
}
SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"ghp_[0-9A-Za-z]{36}"),
    re.compile(r"sk-[0-9A-Za-z]{20,}"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def extract_frontmatter(md_path: Path) -> dict:
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{md_path} missing YAML frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError(f"{md_path} has unterminated YAML frontmatter")
    return yaml.safe_load(text[4:end]) or {}


def validate_repository(root: Path = REPO_ROOT) -> list[str]:
    errors: list[str] = []

    for yaml_path in sorted(root.rglob("*.yaml")):
        if ".venv" in yaml_path.parts or "node_modules" in yaml_path.parts:
            continue
        try:
            yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid YAML {yaml_path}: {exc}")

    for json_path in sorted((root / "schemas").glob("*.schema.json")):
        try:
            json.loads(json_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON Schema {json_path}: {exc}")

    agents_dir = root / "agents"
    if agents_dir.exists():
        for agent_dir in sorted(p for p in agents_dir.iterdir() if p.is_dir()):
            for req in REQUIRED_AGENT_FILES:
                if not (agent_dir / req).exists():
                    errors.append(f"Agent {agent_dir.name} missing {req}")
            id_path = agent_dir / "IDENTITY.md"
            if id_path.exists():
                try:
                    fm = extract_frontmatter(id_path)
                    missing = REQUIRED_FRONTMATTER_KEYS - set(fm.keys())
                    if missing:
                        errors.append(f"{id_path} missing frontmatter keys: {sorted(missing)}")
                except Exception as exc:
                    errors.append(str(exc))

    for file_path in sorted(root.rglob("*")):
        if not file_path.is_file():
            continue
        if any(part in {".git", ".venv", "__pycache__", "node_modules"} for part in file_path.parts):
            continue
        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for pat in SECRET_PATTERNS:
            if pat.search(content):
                errors.append(f"Potential secret detected in {file_path}")

    # Cross-validate agent registration and Drive scopes against permission-contract.yaml
    contract_path = root / "governance" / "permission-contract.yaml"
    if contract_path.exists() and agents_dir.exists():
        from scripts.governance.enforcer import AGENT_ACTION_ALLOWLIST

        contract = yaml.safe_load(contract_path.read_text(encoding="utf-8")) or {}
        valid_layers = set((contract.get("drive_layers") or {}).keys())
        if "00 - Master Index and Context" not in valid_layers:
            errors.append(
                "governance/permission-contract.yaml must explicitly define '00 - Master Index and Context'"
            )
        for agent_dir in sorted(p for p in agents_dir.iterdir() if p.is_dir()):
            id_path = agent_dir / "IDENTITY.md"
            tools_path = agent_dir / "TOOLS.yaml"
            agents_md = agent_dir / "AGENTS.md"
            if agent_dir.name != "chief-of-staff" and agents_md.exists():
                agents_text = agents_md.read_text(encoding="utf-8")
                if "chief-of-staff/AGENTS.md" in agents_text:
                    errors.append(
                        f"{agents_md} must not inherit Chief of Staff management instructions (chief-of-staff/AGENTS.md)"
                    )
            if id_path.exists():
                fm = extract_frontmatter(id_path)
                aid = fm.get("id")
                if aid not in AGENT_ACTION_ALLOWLIST:
                    errors.append(f"Agent {aid} in {id_path} missing from enforcer.AGENT_ACTION_ALLOWLIST")
            if tools_path.exists():
                tools_cfg = yaml.safe_load(tools_path.read_text(encoding="utf-8")) or {}
                scope = tools_cfg.get("authorized_tools", {}).get("google_drive", {}).get("scope", [])
                if isinstance(scope, str):
                    scope = [] if scope == "Phonics Planet OS/" else [scope]
                for s in scope:
                    top_layer = s.strip("/").split("/")[0]
                    if top_layer not in valid_layers:
                        errors.append(f"{tools_path} Drive scope '{s}' references unknown layer '{top_layer}'")

    # Reject hardcoded Google Drive folder/file IDs in Python source code
    drive_id_pat = re.compile(r'DEFAULT_DRIVE_ROOT_ID\s*=\s*["\'][A-Za-z0-9_-]{20,}["\']')
    for py_path in sorted(root.rglob("*.py")):
        if any(part in {".git", ".venv", "__pycache__", "node_modules", "tests"} for part in py_path.parts):
            continue
        text = py_path.read_text(encoding="utf-8")
        if drive_id_pat.search(text):
            errors.append(f"Hardcoded Google Drive folder ID detected in {py_path}")

    return errors


if __name__ == "__main__":
    issues = validate_repository()
    if issues:
        for issue in issues:
            print(f"ERROR: {issue}")
        raise SystemExit(1)
    print("Repository validation passed.")
