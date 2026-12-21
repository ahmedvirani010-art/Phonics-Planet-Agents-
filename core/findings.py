"""Structured validator findings and the rule table (SYS-05).

Rule IDs are stable. Never renumber or reuse one.
"""

from __future__ import annotations

from dataclasses import dataclass

SEVERITIES = ("critical", "high", "medium", "low", "info")
BLOCKING = frozenset({"critical", "high"})
WAIVABLE = frozenset({"medium", "low"})

# id: (default severity, remediation)
RULES: dict[str, tuple[str, str]] = {
    "PP001": ("critical", "Remove the secret, rotate it, and keep it out of history."),
    "PP002": ("critical", "Do not commit credential files or secret values."),
    "PP101": ("high", "Fix the YAML syntax."),
    "PP102": ("high", "Fix the JSON syntax."),
    "PP103": ("high", "Make the schema valid Draft 2020-12 with resolvable $ref."),
    "PP104": ("high", "Give every schema its own $id."),
    "PP105": ("high", "Fix the input named in the message, then run again."),
    "PP201": ("high", "Fix the agent definition or the agent registry policy."),
    "PP202": ("high", "Fix the pipeline definition."),
    "PP206": ("high", "Align the registry, permission contract and agent TOOLS.yaml."),
    "PP205": ("high", "Restore the limit, or change the governance policy with owner approval."),
    "PP203": ("high", "Fix the skill definition or reference."),
    "PP204": ("high", "Fix, renew or remove the exception."),
    "PP301": ("high", "Point the reference at a file that exists, or remove it."),
    "PP302": ("high", "Validate against a current schema."),
    "PP303": ("high", "Fix the document, the document map or the system design."),
    "PP304": ("high", "Declare the package in pyproject.toml, or remove the import."),
    "PP305": ("high", "Do not restore removed modules or names."),
    "PP306": ("high", "Fix the Python syntax."),
    "PP401": ("medium", "Wire it to an entrypoint, remove it, or record an exception."),
    "PP402": ("medium", "Keep one implementation and reuse it."),
    "PP403": ("medium", "Keep one copy of the file."),
    "PP404": ("medium", "Reference it, remove it, or record an exception."),
    "PP405": ("medium", "Add a test that imports it, or record an exception."),
    "PP406": ("low", "State the text once and link to it."),
    "PP407": ("low", "Name an owner."),
    "PP408": ("high", "Define the tool in governance/agent-registry-policy.yaml."),
    "PP409": ("medium", "Call it, remove it, or record an exception."),
    "PP410": ("medium", "Import by a literal name, or record an exception."),
}


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str
    path: str
    line: int | None
    message: str
    subject: str = ""
    waived: bool = False

    @property
    def remediation(self) -> str:
        return RULES[self.rule][1]

    @property
    def blocking(self) -> bool:
        return not self.waived and self.severity in BLOCKING

    def sort_key(self) -> tuple[int, str, str, int, str]:
        order = SEVERITIES.index(self.severity)
        return (order, self.rule, self.path, self.line or 0, self.message)

    def to_dict(self) -> dict[str, object]:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "path": self.path,
            "line": self.line,
            "message": self.message,
            "remediation": self.remediation,
            "waived": self.waived,
        }


def finding(
    rule: str,
    path: str,
    message: str,
    *,
    line: int | None = None,
    severity: str | None = None,
    subject: str = "",
) -> Finding:
    return Finding(rule, severity or RULES[rule][0], path, line, message, subject)
