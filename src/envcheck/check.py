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


def check(env: list[Entry], example: list[Entry]) -> Report:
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
        if key not in expected:
            report.problems.append(Problem("extra", key, "not in example file", entry.lineno))
    return report
