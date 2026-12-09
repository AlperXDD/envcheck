"""A small, strict parser for .env files."""

from __future__ import annotations

import re
from dataclasses import dataclass

_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}


class ParseError(ValueError):
    def __init__(self, lineno: int, msg: str) -> None:
        super().__init__(f"line {lineno}: {msg}")
        self.lineno = lineno


@dataclass(frozen=True)
class Entry:
    key: str
    value: str
    lineno: int
    comment: str | None = None


def _unescape(raw: str, lineno: int) -> str:
    out, i = [], 0
    while i < len(raw):
        ch = raw[i]
        if ch == "\\":
            if i + 1 >= len(raw):
                raise ParseError(lineno, "dangling backslash")
            out.append(_ESCAPES.get(raw[i + 1], "\\" + raw[i + 1]))
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _parse_value(rest: str, lineno: int) -> tuple[str, str | None]:
    rest = rest.strip()
    if not rest:
        return "", None
    quote = rest[0]
    if quote in ("'", '"'):
        end = 1
        while end < len(rest):
            if rest[end] == "\\" and quote == '"':
                end += 2
                continue
            if rest[end] == quote:
                break
            end += 1
        else:
            raise ParseError(lineno, "unterminated quoted value")
        body = rest[1:end]
        tail = rest[end + 1 :].strip()
        if tail and not tail.startswith("#"):
            raise ParseError(lineno, "unexpected text after quoted value")
        comment = tail[1:].strip() or None if tail else None
        value = _unescape(body, lineno) if quote == '"' else body
        return value, comment
    # unquoted: an inline comment must be preceded by whitespace
    match = re.search(r"\s#", rest)
    if match:
        return rest[: match.start()].rstrip(), rest[match.end() :].strip() or None
    return rest, None


def parse(text: str) -> list[Entry]:
    entries: list[Entry] = []
    pending_comment: str | None = None
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            pending_comment = None
            continue
        if stripped.startswith("#"):
            pending_comment = stripped.lstrip("#").strip() or None
            continue
        if stripped.startswith("export "):
            stripped = stripped[len("export ") :].lstrip()
        key, sep, rest = stripped.partition("=")
        key = key.strip()
        if not sep:
            raise ParseError(lineno, f"expected KEY=VALUE, got {stripped!r}")
        if not _KEY_RE.match(key):
            raise ParseError(lineno, f"invalid key {key!r}")
        value, inline = _parse_value(rest, lineno)
        entries.append(Entry(key, value, lineno, inline or pending_comment))
        pending_comment = None
    return entries


def load(path: str) -> list[Entry]:
    with open(path, encoding="utf-8") as fh:
        return parse(fh.read())
