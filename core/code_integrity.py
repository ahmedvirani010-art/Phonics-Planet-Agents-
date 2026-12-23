"""Secret, dependency, duplicate-ID, removed-name and test-reach checks (SYS-05)."""

from __future__ import annotations

import ast
import json
import posixpath
import re
import sys
import tomllib
from collections.abc import Iterable, Mapping, Sequence
from functools import lru_cache
from pathlib import Path

from core.findings import Finding, finding

# Removed by SYS-02. tests/unit/test_sys02_legacy_removal.py shares these.
REMOVED_MODULES = (
    "services/write_guard.py",
    "integrations/google_drive/exceptions.py",
)
REMOVED_SYMBOLS = re.compile(
    r"include_legacy_kb|_read_legacy_kb|extract_frontmatter|google_drive\.exceptions|write_guard"
)
SCANNED_DIRS = (
    "core", "services", "integrations", "scripts", "tests", "agents", "skills", "workflows",
    "governance",
)
SCANNED_SUFFIXES = (".py", ".md", ".yaml")
# These two hold the names they look for.
NAME_LISTS = ("core/code_integrity.py", "tests/unit/test_sys02_legacy_removal.py")
CODE_DIRS = ("core", "services", "integrations", "scripts", ".agents")

SECRET_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"gh[oprsu]_[0-9A-Za-z]{36}"),
    re.compile(r"github_pat_[0-9A-Za-z_]{40,}"),
    # OpenAI, Anthropic (sk-ant-...) and project keys (sk-proj-...).
    re.compile(r"(?<![0-9A-Za-z])sk-[0-9A-Za-z_-]{20,}"),
    re.compile(r"(?<![0-9A-Za-z])[rs]k_live_[0-9A-Za-z]{16,}"),
    re.compile(r"glpat-[0-9A-Za-z_-]{20,}"),
    re.compile(r"npm_[0-9A-Za-z]{36}"),
    re.compile(r"GOCSPX-[0-9A-Za-z_-]{20,}"),
    re.compile(r"eyJ[0-9A-Za-z_-]{10,}\.eyJ[0-9A-Za-z_-]{10,}\.[0-9A-Za-z_-]{10,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"xox[abprs]-[0-9A-Za-z-]{10,}"),
    re.compile(r"1//0[0-9A-Za-z_-]{30,}"),
    # Drive IDs belong in the environment, not in source.
    re.compile(r"DEFAULT_DRIVE_ROOT_ID\s*=\s*[\"'][A-Za-z0-9_-]{20,}[\"']"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"),
)
_SECRET_FILE = re.compile(
    r"(\.env(\.(?!example$)[\w-]+)?|.*\.(pem|key|p12|pfx)|credentials\.json|token\.json|"
    r"service[-_]account.*\.json)"
)
_SECRET_NAME = re.compile(r"(KEY|SECRET|TOKEN|PASSWORD)")
# A literal value given to something named like a secret.
_ASSIGNED_SECRET = re.compile(
    r"""(?ix)["']?\b[\w.-]*(?:password|passwd|secret|api_?key|access_?key|approval_?key
    |private_?key|token)["']?\s*(?::\s*\w+\s*)?[:=]\s*
    (?:b?(?P<quoted>"[^"\s]{8,}"|'[^'\s]{8,}')|(?P<bare>[^\s"'#,(){}\[\]]{8,})\s*(?:\#.*)?$)"""
)
# In prose and tests only values that look random count, so examples and fixtures pass.
_RANDOM_SECRET = re.compile(
    r"""(?ix)["']?\b[\w.-]*(?:
    (?:password|passwd)["']?\s*[:=,]\s*["'`]?(?=\S*[0-9])(?=\S*[a-z])(?P<phrase>[^\s"'`(){}\[\]<>$*]{14,})
    |(?:secret|key|token|credential)s?["']?\s*[:=,]\s*["'`]?
     (?=(?:[a-z+/_=]*[0-9]){4})(?=\S*[a-z])(?P<value>[a-z0-9+/_=]{24,}))"""
)
_URL_PASSWORD = re.compile(r"\b[a-z][a-z0-9+]*://[^\s:/@]+:(?P<value>[^\s@/]{6,})@")
_PLACEHOLDER = re.compile(r"\$\{|^<|\*\*\*|REDACTED|^PP_[A-Z_]+$")
_CONFIG_SUFFIXES = {".yaml", ".yml", ".json", ".toml", ".ini", ".cfg", ".env", ".sh"}
_DISTRIBUTIONS = {"yaml": "pyyaml"}


@lru_cache(maxsize=512)
def parse_nodes(text: str) -> tuple[ast.Module, tuple[ast.AST, ...]]:
    """Tree and all its nodes. Shared between checks, so callers must not change them."""
    tree = ast.parse(text)
    return tree, tuple(ast.walk(tree))


def _text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _assigns_secret(name: str, line: str) -> bool:
    """Tests hold made-up secrets, so there only a value that looks random counts."""
    suffix = posixpath.splitext(name)[1]
    for pattern in (_RANDOM_SECRET, _URL_PASSWORD):
        hit = pattern.search(line)
        if hit and not any(_PLACEHOLDER.search(v) for v in hit.groups() if v):
            return True
    if name.startswith("tests/") or suffix not in _CONFIG_SUFFIXES | {".py"}:
        return False
    match = _ASSIGNED_SECRET.search(line)
    if match is None or (suffix == ".py" and not match["quoted"]):
        return False
    value = (match["quoted"] or match["bare"]).strip("\"'")
    return not _PLACEHOLDER.search(value)


def check_secrets(root: Path, files: Iterable[str]) -> list[Finding]:
    """`files` are git-visible, so an ignored local .env is not read."""
    found: list[Finding] = []
    for name in files:
        base = posixpath.basename(name)
        if _SECRET_FILE.fullmatch(base):
            found.append(finding("PP002", name, f"Credential file committed: {name}"))
        for number, line in enumerate((_text(root / name) or "").splitlines(), 1):
            # The match is never printed.
            if any(p.search(line) for p in SECRET_PATTERNS) or _assigns_secret(name, line):
                found.append(
                    finding("PP001", name, f"Potential secret detected in {name}", line=number)
                )
            if base == ".env.example":
                key, _, value = line.partition("=")
                if _SECRET_NAME.search(key) and not key.startswith("#") and value.strip():
                    found.append(
                        finding("PP002", name, f"{key.strip()} has a value", line=number)
                    )
    return found


def _declared(root: Path) -> set[str]:
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    specs = list(project.get("dependencies", ()))
    for extra in project.get("optional-dependencies", {}).values():
        specs += extra
    return {re.split(r"[^\w.-]", s, maxsplit=1)[0].lower().replace("_", "-") for s in specs}


def check_imports(root: Path, files: Sequence[str]) -> list[Finding]:
    if not (root / "pyproject.toml").is_file():
        return []
    python = [f for f in files if f.endswith(".py")]
    internal = {f.split("/")[0].removesuffix(".py") for f in python}
    declared = _declared(root)
    found: list[Finding] = []
    for name in python:
        try:
            _, nodes = parse_nodes(_text(root / name) or "")
        except SyntaxError:
            continue  # reported as PP306
        for node in nodes:
            if isinstance(node, ast.Import):
                modules = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                modules = [node.module]
            else:
                continue
            for module in modules:
                top = module.split(".")[0]
                package = _DISTRIBUTIONS.get(top, top).lower().replace("_", "-")
                if top not in sys.stdlib_module_names | internal and package not in declared:
                    found.append(
                        finding("PP304", name, f"Undeclared dependency '{top}'", line=node.lineno)
                    )
    return found


def check_schema_ids(root: Path) -> list[Finding]:
    seen: dict[str, str] = {}
    found: list[Finding] = []
    for path in sorted((root / "schemas").glob("*.schema.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue  # reported as PP102
        ident = data.get("$id") if isinstance(data, dict) else None
        where = path.relative_to(root).as_posix()
        if ident in seen:
            found.append(finding("PP104", where, f"$id '{ident}' is also used by {seen[ident]}"))
        elif ident:
            seen[ident] = where
    return found


def check_removed_names(root: Path, files: Sequence[str]) -> list[Finding]:
    found = [
        finding("PP305", name, f"Removed module is back: {name}")
        for name in files
        if name in REMOVED_MODULES
    ]
    for name in files:
        if name.split("/")[0] not in SCANNED_DIRS or not name.endswith(SCANNED_SUFFIXES):
            continue
        if name in NAME_LISTS:
            continue
        for number, line in enumerate((_text(root / name) or "").splitlines(), 1):
            if match := REMOVED_SYMBOLS.search(line):
                found.append(
                    finding("PP305", name, f"Removed name '{match[0]}'", line=number)
                )
    return found


def check_uncalled(root: Path, files: Sequence[str]) -> list[Finding]:
    """Production functions whose name appears nowhere else, tests included.

    Matches names, so it can miss an unused function but rarely accuses a used one.
    Methods of a class with a base class may be called by that base, so they are skipped.
    """
    used: set[str] = set()
    defined: list[tuple[str, int, str]] = []
    for name in files:
        if not name.endswith(".py"):
            continue
        try:
            _, nodes = parse_nodes(_text(root / name) or "")
        except SyntaxError:
            continue  # reported as PP306
        inherited = {
            id(item)
            for node in nodes
            if isinstance(node, ast.ClassDef) and node.bases
            for item in node.body
        }
        for node in nodes:
            if isinstance(node, ast.Name):
                used.add(node.id)
            elif isinstance(node, ast.Attribute):
                used.add(node.attr)
            elif isinstance(node, ast.alias):
                used.add(node.name.split(".")[-1])
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                used.add(node.value)
            elif (
                isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
                and name.split("/")[0] in CODE_DIRS
                and not node.name.startswith("__")
                and id(node) not in inherited
            ):
                defined.append((name, node.lineno, node.name))
    return [
        finding("PP409", name, f"Nothing calls '{func}'", line=line, subject=f"{name}:{func}")
        for name, line, func in defined
        if func not in used
    ]


def check_test_reach(files: Sequence[str], edges: Sequence[Mapping]) -> list[Finding]:
    """Production modules that no test imports, directly or through another module."""
    graph: dict[str, set[str]] = {}
    for edge in edges:
        if edge["resolved"] and edge["kind"] not in {"mention", "link", "schema-literal"}:
            graph.setdefault(edge["source"], set()).add(edge["target"])
    seen = {f for f in files if f.startswith("tests/")}
    stack = list(seen)
    while stack:
        for target in graph.get(stack.pop(), set()) - seen:
            seen.add(target)
            stack.append(target)
    return [
        finding("PP405", name, f"No test reaches {name}", subject=name)
        for name in files
        if name.split("/")[0] in CODE_DIRS
        and name.endswith(".py")
        and not name.endswith("__init__.py")
        and name not in seen
    ]
