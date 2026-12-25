"""Static, reproducible repository inventory, reference graph and findings (SYS-01).

Read-only analysis: writes only to ``--out``. Findings never change the exit code;
gating belongs to SYS-05. A finding is a lead for review, never proof a file is unused.

    python scripts/validation/system_inventory.py --out outputs/system-inventory
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import hashlib
import json
import posixpath
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core.agent_registry import KNOWN_EXTERNAL_ACTORS, parse_frontmatter
from core.code_integrity import parse_nodes
from core.config import REPO_ROOT
from core.exceptions import RegistryError

# Its mentions of files must not count as references to them.
AUDIT_REPORT = "docs/architecture/sys-01-system-integrity-audit.md"
TEXT_SUFFIXES = {".md", ".yaml", ".yml", ".json", ".toml", ".py"}
HISTORICAL_MARKERS = ("-report", "-audit", "-inventory", "-plan", "docs/prd/")
ROOT_FILES = {
    "AGENTS.md", "README.md", "pyproject.toml", ".gitignore", ".gitattributes", ".env.example",
}
TOOL_POLICY = "governance/agent-registry-policy.yaml"
# These read the whole repository to check it. That is not use of what they read.
CHECKERS = re.compile(r"(?:core/\w+_integrity|scripts/validation/\w+)\.py")
# Name of a directory setting -> directory.
LOADER_DIRS = {
    "schemas_dir": "schemas", "agents_dir": "agents", "skills_dir": "skills",
    "plugins_dir": ".agents/plugins", "workflows_dir": "workflows",
}
CLASSIFICATIONS = {
    "duplicate-file": "duplicate", "duplicate-code": "duplicate", "duplicate-prose": "duplicate",
    "undefined-tool": "broken", "dynamic-import": "unclear", "unclear-ownership": "unclear",
}
MD_LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?\s*\)")
PATH_TOKEN = re.compile(r"(?<![\w/.\-])((?:\.{1,2}/)*\.?[\w.\-]+(?:/[\w.\-]+)*\.[A-Za-z]{2,7})\b")
REF = re.compile(r'"\$ref"\s*:\s*"([^"#]*)(#[^"]*)?"')


def list_files(root: Path) -> list[str]:
    """Git-tracked plus untracked-not-ignored files; plain walk outside a git checkout."""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "-co", "--exclude-standard"],
            capture_output=True,
            check=True,
        ).stdout.decode("utf-8")
        names = [n for n in out.split("\0") if n]
    except (OSError, subprocess.CalledProcessError):
        names = [p.relative_to(root).as_posix() for p in root.rglob("*")]
    return sorted({n for n in names if (root / n).is_file() and "__pycache__" not in n})


def classify(path: str) -> tuple[str, str]:
    """Return (component type, lifecycle class)."""
    name = posixpath.basename(path)
    if path.startswith("tests/"):
        is_fixture = any(f"/{d}/" in path for d in ("fixtures", "datasets", "baselines"))
        return ("fixture", "fixture") if is_fixture else ("test", "test")

    if path.startswith("agents/"):
        kind = {"TOOLS.yaml": "tool", "WORKFLOWS.yaml": "workflow"}.get(name, "agent")
        if name in {"AGENTS.md", "SOUL.md"}:
            kind = "prompt"
    elif path.startswith("skills/"):
        kind = "skill"
    elif path.startswith("workflows/"):
        kind = "workflow"
    elif path.startswith("schemas/"):
        kind = "schema"
    elif path.startswith(".agents/plugins/"):
        kind = "plugin"
    elif path.startswith("governance/"):
        kind = "governance"
    elif path.startswith(".github/"):
        kind = "ci"
    elif path.startswith("scripts/"):
        kind = "script"
    elif path.endswith(".py"):
        kind = "module"
    elif path.endswith(".md"):
        kind = "doc"
    else:
        kind = "config"

    if "migration" in name:
        lifecycle = "migration"
    elif path.startswith("governance/proposals/") and "/archive/" in path:
        lifecycle = "historical"  # older versions, kept as they were
    elif path.startswith("docs/") and any(m in path for m in HISTORICAL_MARKERS):
        lifecycle = "historical"
    elif name.endswith(".example"):
        lifecycle = "example"
    else:
        lifecycle = "production"
    return kind, lifecycle


class Scan:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.files = list_files(root)
        self.fileset = set(self.files)
        self.dirs = {"/".join(p[:i]) for p in (f.split("/") for f in self.files)
                     for i in range(1, len(p))}
        self.text: dict[str, str] = {}
        for path in self.files:
            if Path(path).suffix in TEXT_SUFFIXES or posixpath.basename(path).startswith("."):
                try:
                    self.text[path] = (root / path).read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    pass
        by_name = defaultdict(list)
        for path in self.files:
            by_name[posixpath.basename(path)].append(path)
        self.unique_names = {n: p[0] for n, p in by_name.items() if len(p) == 1}
        self.nodes: dict[str, tuple[ast.AST, ...]] = {}
        self.edges: set[tuple[str, str, str, int, bool]] = set()
        self.findings: list[dict] = []
        self.schemas = {
            posixpath.basename(f).removesuffix(".schema.json"): f
            for f in self.files
            if f.startswith("schemas/") and f.endswith(".schema.json")
        }
        self.agents: dict[str, str] = {}
        self.skills: dict[str, str] = {}

    def edge(self, src: str, dst: str, kind: str, line: int = 0, resolved: bool = True) -> None:
        if src != dst:
            self.edges.add((src, dst, kind, line, resolved))

    def finding(
        self, kind: str, key: str, severity: str, detail: str, evidence: list[str],
        classification: str = "",
    ) -> None:
        """`classification`: active, historical, duplicate, stale, broken or unclear."""
        digest = hashlib.sha1(f"{kind}|{key}".encode()).hexdigest()[:8]
        self.findings.append(
            {"id": f"SYS01-{digest}", "class": kind, "subject": key, "severity": severity,
             "detail": detail, "evidence": sorted(evidence),
             "classification": classification or CLASSIFICATIONS[kind]}
        )

    def line_of(self, path: str, needle: str) -> int:
        for number, line in enumerate(self.text.get(path, "").splitlines(), 1):
            if needle in line:
                return number
        return 0

    def frontmatter(self, path: str) -> dict:
        try:
            return parse_frontmatter(self.root / path)
        except RegistryError:
            return {}

    def yaml(self, path: str) -> dict:
        import yaml

        try:
            data = yaml.safe_load(self.text.get(path, ""))
        except yaml.YAMLError as exc:
            self.finding("unresolved-reference", path, "high", f"Unparseable YAML: {exc}", [path],
                         "broken")
            return {}
        return data if isinstance(data, dict) else {}

    # -- Python -----------------------------------------------------------------
    def module_path(self, dotted: str) -> str | None:
        base = dotted.replace(".", "/")
        for candidate in (f"{base}.py", f"{base}/__init__.py"):
            if candidate in self.fileset:
                return candidate
        return None

    def scan_python(self) -> None:
        roots = {f.split("/")[0] for f in self.files if f.endswith(".py") and "/" in f}
        for path in self.files:
            if not path.endswith(".py"):
                continue
            try:
                _, nodes = parse_nodes(self.text.get(path, ""))
            except SyntaxError as exc:
                self.finding("unresolved-reference", path, "high", f"Syntax error: {exc.msg}",
                             [f"{path}:{exc.lineno}"], "broken")
                continue
            self.nodes[path] = nodes
            package = path.split("/")[:-1]
            for node in nodes:
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.add_import(path, alias.name, node.lineno, roots)
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    if node.level:
                        parts = package[: len(package) - node.level + 1]
                        module = ".".join([*parts, module] if module else parts)
                    for alias in node.names:
                        sub = f"{module}.{alias.name}"
                        target = sub if self.module_path(sub) else module
                        self.add_import(path, target, node.lineno, roots)
                elif isinstance(node, ast.Call):
                    self.add_schema_call(path, node)
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    value = node.value
                    target = value if value in self.fileset else self.unique_names.get(value)
                    if target:
                        self.edge(path, target, "path-literal", node.lineno)
                    name = value.split("#")[0]
                    if name in self.schemas:
                        # Weak: short names such as "task" also occur as ordinary strings.
                        self.edge(path, self.schemas[name], "schema-literal", node.lineno)

    def add_import(self, path: str, module: str, line: int, roots: set[str]) -> None:
        target = self.module_path(module)
        if target:
            self.edge(path, target, "import", line)
            parts = module.split(".")
            for i in range(1, len(parts)):
                parent = self.module_path(".".join(parts[:i]))
                if parent:
                    self.edge(path, parent, "import-package", line)
        elif module.split(".")[0] in roots and module.replace(".", "/") not in self.dirs:
            self.edge(path, module, "import", line, resolved=False)

    def add_schema_call(self, path: str, node: ast.Call) -> None:
        func = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(
            node.func, "id", "")
        if func not in {"validate_record", "check_record"}:
            return
        arg = node.args[1] if len(node.args) > 1 else next(
            (k.value for k in node.keywords if k.arg == "schema_name"), None)
        if arg is None:
            return
        if not (isinstance(arg, ast.Constant) and isinstance(arg.value, str)):
            self.edge(path, "dynamic:schema_name", "schema-dynamic", node.lineno)
            return
        name = arg.value.split("#")[0]
        target = self.schemas.get(name)
        self.edge(path, target or f"schema:{name}", "schema-validate", node.lineno, bool(target))

    # -- Declarative components --------------------------------------------------
    def actor(self, src: str, actor: str, kind: str, needle: str | None = None) -> None:
        line = self.line_of(src, needle or actor)
        if actor in self.agents:
            self.edge(src, self.agents[actor], kind, line)
        elif actor in KNOWN_EXTERNAL_ACTORS:
            name = actor.removeprefix("skill-")
            self.edge(src, self.skills.get(name, f"actor:{actor}"), kind, line)
        else:
            self.edge(src, f"actor:{actor}", kind, line, resolved=False)

    def scan_components(self) -> None:
        identities = [f for f in self.files if re.fullmatch(r"agents/[^/]+/IDENTITY\.md", f)]
        for path in identities:
            agent_id = str(self.frontmatter(path).get("id") or "")
            if agent_id:
                self.agents[agent_id] = path
        for path in self.files:
            if path.startswith("skills/") and path.endswith("/SKILL.md"):
                self.skills[path.split("/")[-2]] = path

        if TOOL_POLICY in self.fileset:
            for tool in self.yaml(TOOL_POLICY).get("tools") or {}:
                self.edge(TOOL_POLICY, f"tool:{tool}", "defines-tool",
                          self.line_of(TOOL_POLICY, f"  {tool}:"))

        for path in identities:
            reports_to = self.frontmatter(path).get("reports_to")
            if reports_to:
                self.actor(path, str(reports_to), "reports-to")
        for path in self.files:
            if re.fullmatch(r"agents/[^/]+/TOOLS\.yaml", path):
                tools = self.yaml(path).get("authorized_tools") or {}
                for tool, spec in tools.items():
                    self.edge(path, f"tool:{tool}", "authorizes-tool", self.line_of(path, tool))
                    for target in (spec or {}).get("targets") or ():
                        self.actor(path, str(target), "orchestrates")
            elif re.fullmatch(r"agents/[^/]+/WORKFLOWS\.yaml", path):
                data = self.yaml(path)
                for key in ("owned_workflows", "assigned_workflows"):
                    for flow in data.get(key) or ():
                        flow_id = str(flow.get("id"))
                        self.edge(path, f"workflow:{flow_id}", key, self.line_of(path, flow_id))
            elif path in self.skills.values():
                for agent_id in self.frontmatter(path).get("allowed_agents") or ():
                    self.actor(path, str(agent_id), "allows-agent")
            elif path.startswith("workflows/") and path.endswith((".yaml", ".yml")):
                self.scan_pipeline(path)

    def scan_pipeline(self, path: str) -> None:
        data = self.yaml(path)
        if data.get("orchestrator"):
            self.actor(path, str(data["orchestrator"]), "orchestrator")
        stages = data.get("stages") or []
        names = {s.get("stage") for s in stages}
        for stage in stages:
            here = f"stage:{stage.get('stage')}"
            self.edge(path, here, "has-stage", self.line_of(path, str(stage.get("stage"))))
            for key in ("owner", "reviewed_by", "commissioned_by", "coordinated_by"):
                if stage.get(key):
                    self.actor(path, str(stage[key]), key, f"{key}: {stage[key]}")
            for skill in stage.get("skills") or ():
                target = self.skills.get(skill)
                self.edge(path, target or f"skill:{skill}", "uses-skill",
                          self.line_of(path, skill), bool(target))
            for dep in stage.get("depends_on") or ():
                self.edge(here, f"stage:{dep}", "depends-on", self.line_of(path, dep), dep in names)
            for output in stage.get("outputs") or ():
                self.edge(here, f"output:{output}", "outputs", self.line_of(path, str(output)))
            if stage.get("gate"):
                self.edge(here, f"gate:{stage['gate']}", "gate", self.line_of(path, stage["gate"]))

    # -- Text references ---------------------------------------------------------
    def resolve(self, src: str, ref: str) -> str | None:
        here = posixpath.dirname(src)
        for candidate in (posixpath.normpath(posixpath.join(here, ref)), posixpath.normpath(ref)):
            if candidate in self.fileset or candidate in self.dirs:
                return candidate
        return self.unique_names.get(ref)

    def scan_text(self) -> None:
        top = {f.split("/")[0] for f in self.files if "/" in f}
        for path, body in self.text.items():
            if path.endswith(".py"):
                continue
            for number, line in enumerate(body.splitlines(), 1):
                for match in REF.finditer(line):
                    ref = match.group(1)
                    if ref:
                        target = self.schemas.get(
                            posixpath.basename(ref).removesuffix(".json").removesuffix(".schema"))
                        self.edge(path, target or ref, "schema-ref", number, bool(target))
                links = set()
                if path.endswith(".md"):
                    for match in MD_LINK.finditer(line):
                        ref = match.group(1).split("#")[0]
                        if not ref or re.match(r"[a-z]+:", ref):
                            continue
                        links.add(ref)
                        target = self.resolve(path, ref)
                        self.edge(path, target or ref, "link", number, bool(target))
                for match in PATH_TOKEN.finditer(MD_LINK.sub("]", line)):
                    ref = match.group(1)
                    target = self.resolve(path, ref)
                    if target:
                        self.edge(path, target, "mention", number)
                    elif ("/" in ref and ref.split("/")[0] in top and ref not in links
                          and Path(ref).suffix in TEXT_SUFFIXES):
                        self.edge(path, ref, "mention", number, resolved=False)

    def scan_dynamic(self) -> None:
        """Find loaders from their code: directory globs, listings and computed imports."""
        for path, nodes in self.nodes.items():
            if classify(path)[1] == "test" or CHECKERS.fullmatch(path):
                continue
            words = {n.value for n in nodes
                     if isinstance(n, ast.Constant) and isinstance(n.value, str)}
            names = {n.id if isinstance(n, ast.Name) else n.arg if isinstance(n, ast.arg) else n.attr
                     for n in nodes if isinstance(n, (ast.Name, ast.arg, ast.Attribute))}
            folders = {d for name, d in LOADER_DIRS.items() if name in names}
            folders |= {w for w in words if w in LOADER_DIRS.values()}
            for node in nodes:
                if isinstance(node, ast.Call):
                    self.scan_loader_call(path, node, folders, words)

    def scan_loader_call(
        self, path: str, node: ast.Call, folders: set[str], words: set[str]
    ) -> None:
        func = getattr(node.func, "attr", getattr(node.func, "id", ""))
        arg = node.args[0] if node.args else None
        literal = arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else None
        if func in {"import_module", "__import__"}:
            target = self.module_path(literal) if literal else None
            if target:
                self.edge(path, target, "import", node.lineno)
            elif literal is None:
                self.finding("dynamic-import", f"{path}:{node.lineno}", "medium",
                             "Imports a module whose name is computed.", [f"{path}:{node.lineno}"])
        elif func in {"glob", "rglob", "iterdir"}:
            for name in self.files:
                folder = next((d for d in folders if name.startswith(f"{d}/")), None)
                if folder is None or name.endswith(".py"):
                    continue
                inner = name[len(folder) + 1:]
                if func == "iterdir":
                    hit = "/" in inner and posixpath.basename(name) in words
                else:
                    hit = literal is not None and literal != "*" and (
                        fnmatch.fnmatch(inner, literal)
                        or (func == "rglob" and fnmatch.fnmatch(posixpath.basename(name), literal)))
                if hit:
                    self.edge(path, name, "dynamic-load", node.lineno)

    # -- Findings ------------------------------------------------------------------
    def is_entrypoint(self, path: str) -> bool:
        return (
            path in ROOT_FILES
            or path.startswith((".github/", "workflows/", ".agents/"))
            or (path.startswith("scripts/") and "__main__" in self.text.get(path, ""))
        )

    def reachable(self, starts: list[str]) -> set[str]:
        graph = defaultdict(set)
        for src, dst, kind, _, resolved in self.edges:
            # Prose and weak matches do not execute anything.
            if resolved and kind not in {"mention", "link", "schema-literal"}:
                graph[src].add(dst)
        seen, stack = set(starts), list(starts)
        while stack:
            for nxt in graph[stack.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    def find_unresolved(self) -> None:
        grouped = defaultdict(list)
        for src, dst, kind, line, resolved in self.edges:
            if not resolved:
                grouped[(dst, kind)].append((src, line))
        for (dst, kind), uses in grouped.items():
            lifecycles = {classify(s)[1] for s, _ in uses if s in self.fileset}
            if lifecycles == {"historical"}:
                severity = "info"
            elif kind in {"mention", "link"}:
                severity = "low"
            else:
                severity = "high"
            self.finding("unresolved-reference", f"{dst} ({kind})", severity,
                         "Target does not exist in the repository.",
                         [f"{s}:{n}" for s, n in uses],
                         "historical" if severity == "info" else "broken")

    def find_orphans(self) -> None:
        inbound = defaultdict(set)
        for src, dst, kind, _, _ in self.edges:
            if src in self.fileset and classify(src)[1] != "historical":
                inbound[dst].add(kind)
        for path in self.files:
            kind, lifecycle = classify(path)
            if (path == AUDIT_REPORT or lifecycle == "test" or self.is_entrypoint(path)
                    or path.endswith("__init__.py")):
                continue
            kinds = inbound[path]
            if path.endswith(".schema.json"):
                self.check_schema_consumers(path)
            elif not kinds:
                severity = "info" if lifecycle == "historical" else "medium"
                self.finding("orphan", path, severity,
                             "No inbound reference from any non-historical file.", [path],
                             "historical" if lifecycle == "historical" else "stale")

    def check_schema_consumers(self, path: str) -> None:
        uses = {
            kind for src, dst, kind, _, _ in self.edges
            if dst == path and classify(src)[1] == "production"
        }
        if uses & {"schema-validate", "schema-ref"}:
            return
        if "schema-literal" in uses:
            severity, detail = "info", "Named in production code, but never validated by literal."
            classification = "active"
        else:
            severity, detail = "low", "No production validate call, $ref or name string."
            classification = "unclear"
        self.finding("orphan", path, severity,
                     f"{detail} Loaded by directory glob; runtime names may select it.", [path], classification)

    def find_undefined_tools(self) -> None:
        grouped = defaultdict(list)
        for src, dst, kind, line, _ in self.edges:
            if kind == "authorizes-tool":
                grouped[dst].append(f"{src}:{line}")
        defined = {dst for _, dst, kind, _, _ in self.edges if kind == "defines-tool"}
        for tool, uses in grouped.items():
            if tool not in defined:
                self.finding("undefined-tool", tool, "high",
                             "Authorized, but the repository holds no definition.", uses)

    def find_unreachable(self) -> None:
        live = self.reachable([f for f in self.files if self.is_entrypoint(f)])
        tested = self.reachable([f for f in self.files if f.startswith("tests/")])
        for path in self.files:
            kind, lifecycle = classify(path)
            if (kind in {"module", "script"} and lifecycle == "production" and path not in live
                    and not path.endswith("__init__.py")):
                how = "tests only" if path in tested else "nothing"
                self.finding("unreachable", path, "medium",
                             f"No script, CI, workflow or plugin entrypoint reaches it; "
                             f"reached by {how}.", [path],
                             "unclear" if path in tested else "stale")

    def find_duplicates(self) -> None:
        by_hash = defaultdict(list)
        for path in self.files:
            data = (self.root / path).read_bytes()
            if data.strip():
                by_hash[hashlib.sha256(data).hexdigest()].append(path)
        for paths in by_hash.values():
            if len(paths) > 1:
                self.finding("duplicate-file", paths[0], "medium", "Byte-identical files.", paths)

        functions = defaultdict(list)
        for path, nodes in self.nodes.items():
            if classify(path)[1] != "production":
                continue
            for node in nodes:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    body = node.body
                    if body and isinstance(body[0], ast.Expr) and isinstance(
                            body[0].value, ast.Constant):
                        body = body[1:]
                    dump = "".join(ast.dump(stmt) for stmt in body)
                    if len(dump) >= 150:
                        functions[dump].append((f"{path}:{node.lineno}", node.name))
        for uses in functions.values():
            if len(uses) > 1:
                where = sorted(u for u, _ in uses)
                self.finding("duplicate-code", " = ".join(where), "medium",
                             f"Identical function body: {', '.join(sorted({n for _, n in uses}))}.",
                             where)

        lines = defaultdict(list)
        for path, body in self.text.items():
            if not path.endswith(".md") or classify(path)[1] != "production":
                continue
            for number, line in enumerate(body.splitlines(), 1):
                # allowed_agents lists repeat by design.
                if len(line.strip()) >= 120 and not line.startswith("allowed_agents:"):
                    lines[line.strip()].append(f"{path}:{number}")
        for line, where in lines.items():
            if len(where) > 1:
                self.finding("duplicate-prose", line[:80], "low", "Repeated line.", where)

    def find_unowned(self) -> None:
        for path in self.files:
            if path in self.skills.values():
                meta = self.frontmatter(path)
                if not (meta.get("owner") or meta.get("allowed_agents")):
                    self.finding("unclear-ownership", path, "low",
                                 "Skill declares neither owner nor allowed_agents.", [path])
            elif path.startswith((".agents/", "workflows/", "governance/")) and not re.search(
                r"(?mi)^\W*(owner|orchestrator|maintainer)\W*[:=]", self.text.get(path, "")
            ):
                self.finding("unclear-ownership", path, "low",
                             "No owner, orchestrator or maintainer declared.", [path])

    def run(self) -> None:
        self.scan_python()
        self.scan_components()
        self.scan_text()
        self.scan_dynamic()
        # The audit report must not alter the analysis it describes.
        self.edges = {e for e in self.edges if e[0] != AUDIT_REPORT}
        self.find_unresolved()
        self.find_orphans()
        self.find_undefined_tools()
        self.find_unreachable()
        self.find_duplicates()
        self.find_unowned()


def build(root: Path = REPO_ROOT) -> dict[str, object]:
    """Return the three reports keyed by output file name."""
    scan = Scan(root.resolve())
    scan.run()
    inventory = [
        dict(zip(("path", "type", "lifecycle"), (p, *classify(p)), strict=True))
        for p in scan.files
    ]
    edges = [
        dict(zip(("source", "target", "kind", "line", "resolved"), e, strict=True))
        for e in sorted(scan.edges)
    ]
    order = ("high", "medium", "low", "info")
    findings = sorted(
        scan.findings, key=lambda f: (order.index(f["severity"]), f["class"], f["subject"]))
    return {"inventory.json": inventory, "graph.json": edges, "findings.json": findings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "outputs" / "system-inventory")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    reports = build(args.root)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, data in reports.items():
        (args.out / name).write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    counts = Counter((f["severity"], f["class"]) for f in reports["findings.json"])
    print(f"files={len(reports['inventory.json'])} edges={len(reports['graph.json'])}")
    for (severity, kind), total in sorted(counts.items()):
        print(f"{severity:7} {kind:22} {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
