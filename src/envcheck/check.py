"""Compare an env file against its example/template."""

from __future__ import annotations

from dataclasses import dataclass, field

from .dotenv import Entry
from .rules import hint_from_comment, is_optional, validate


@dataclass(frozen=True)
class Problem:
    kind: str  # missing | empty | invalid | extra | duplicate
    key: str
    detail: str = ""
    lineno: int | None = None

    @property
    def is_error(self) -> bool:
        return self.kind in ("missing", "empty", "invalid", "duplicate")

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


def check(env: list[Entry], example: list[Entry], *, report_extra: bool = True) -> Report:
    report = Report()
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
