"""Compare an env file against its example/template."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .dotenv import Entry
from .rules import hint_from_comment, is_optional, validate


@dataclass(frozen=True)
class Problem:
    kind: str  # missing | empty | invalid | extra | duplicate | secret
    key: str
    detail: str = ""
    lineno: int | None = None

    @property
    def is_error(self) -> bool:
        return self.kind in ("missing", "empty", "invalid", "duplicate", "secret")

    def __str__(self) -> str:
        where = f" (line {self.lineno})" if self.lineno else ""
        detail = f": {self.detail}" if self.detail else ""
        return f"{self.kind:<9} {self.key}{where}{detail}"


@dataclass
class Report:
    problems: list[Problem] = field(default_factory=list)

    @property
    def errors(self) -> list[Problem]:
        return [p for p in self.problems if p.is_error]

    @property
    def warnings(self) -> list[Problem]:
        return [p for p in self.problems if not p.is_error]

    def ok(self, strict: bool = False) -> bool:
        return not self.errors and not (strict and self.warnings)


# Credentials with a recognisable shape. Placeholders such as AKIAXXXXXXXXXXXXXXXX are skipped.
_SECRETS = (
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)([0-9A-Z]{16})\b")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_|github_pat_)([A-Za-z0-9_]{30,})")),
    ("Slack token", re.compile(r"\bxox[abprs]-([A-Za-z0-9-]{10,})")),
    ("Stripe live key", re.compile(r"\b[sr]k_live_([A-Za-z0-9]{16,})")),
    ("Google API key", re.compile(r"\bAIza([0-9A-Za-z_-]{35})")),
    ("Anthropic API key", re.compile(r"\bsk-ant-([A-Za-z0-9_-]{20,})")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-)?([A-Za-z0-9_-]{32,})")),
    ("private key", re.compile(r"-----BEGIN ((?:[A-Z]+ )?PRIVATE KEY)-----")),
)


def find_secrets(example: list[Entry]) -> list[Problem]:
    r"""Values in the (committed) example file that look like real credentials.

    A comment containing ``allow-secret`` on the key silences it.

    >>> from envcheck.dotenv import parse
    >>> [str(p) for p in find_secrets(parse("AWS_KEY=AKIAIOSFODNN7EXAMPLE\nOK=AKIAXXXXXXXXXXXXXXXX"))]
    ['secret    AWS_KEY (line 1): looks like a real AWS access key; use a placeholder in the example file']
    """
    found = []
    for entry in example:
        if entry.comment and "allow-secret" in entry.comment.lower():
            continue
        for name, pattern in _SECRETS:
            match = pattern.search(entry.value)
            if match and (name == "private key" or len(set(match.group(1))) >= 6):
                detail = f"looks like a real {name}; use a placeholder in the example file"
                found.append(Problem("secret", entry.key, detail, entry.lineno))
                break
    return found


def check(env: list[Entry], example: list[Entry], *, report_extra: bool = True) -> Report:
    report = Report()
    report.problems.extend(find_secrets(example))
    seen: dict[str, Entry] = {}
    for entry in env:
        if entry.key in seen:
            report.problems.append(
                Problem(
                    "duplicate", entry.key, f"first defined on line {seen[entry.key].lineno}", entry.lineno
                )
            )
        seen[entry.key] = entry

    expected = {e.key: e for e in example}
    for key, spec in expected.items():
        optional = is_optional(spec.comment)
        hint = hint_from_comment(spec.comment)
        actual = seen.get(key)
        if actual is None:
            if not optional:
                report.problems.append(Problem("missing", key))
            continue
        if actual.value == "":
            if not optional:
                report.problems.append(Problem("empty", key, lineno=actual.lineno))
            continue
        if hint is not None:
            message = validate(actual.value, hint)
            if message:
                report.problems.append(Problem("invalid", key, message, actual.lineno))

    for key, entry in seen.items():
        if report_extra and key not in expected:
            report.problems.append(Problem("extra", key, "not in example file", entry.lineno))
    return report


def missing_block(env: list[Entry], example: list[Entry]) -> str:
    """Lines to append to an env file so every key of the example exists.

    Each missing key gets the example's default value and its comment, so the result is a
    starting point to fill in, never an overwrite of values already set.
    """
    present = {e.key for e in env}
    lines: list[str] = []
    for spec in example:
        if spec.key in present:
            continue
        if spec.comment:
            lines.append(f"# {spec.comment}")
        lines.append(f"{spec.key}={_quote(spec.value)}")
    return "\n".join(lines) + ("\n" if lines else "")


def _quote(value: str) -> str:
    if value == "" or all(c.isalnum() or c in "_-./:@,+=" for c in value):
        return value
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{escaped}"'
