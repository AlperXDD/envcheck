"""Type hints read from comments in the example file, e.g. `# type: int`."""

from __future__ import annotations

import re
from collections.abc import Callable
from urllib.parse import urlparse

# greedy argument so regex hints may contain parentheses: `type: regex(^(sk|pk)_live_)`
_HINT_RE = re.compile(r"\btype:\s*([a-z]+)(?:\((.*)\))?", re.IGNORECASE)
_TRUE_FALSE = {"true", "false", "1", "0", "yes", "no", "on", "off"}


def _int(value: str, _arg: str | None) -> str | None:
    try:
        int(value)
    except ValueError:
        return "expected an integer"
    return None


def _port(value: str, arg: str | None) -> str | None:
    if _int(value, arg) or not 0 < int(value) < 65536:
        return "expected a port number (1-65535)"
    return None


def _bool(value: str, _arg: str | None) -> str | None:
    return None if value.lower() in _TRUE_FALSE else "expected a boolean (true/false/1/0/yes/no/on/off)"


def _url(value: str, _arg: str | None) -> str | None:
    parsed = urlparse(value)
    return None if parsed.scheme and parsed.netloc else "expected a URL with scheme and host"


def _email(value: str, _arg: str | None) -> str | None:
    return None if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value) else "expected an email address"


def _enum(value: str, arg: str | None) -> str | None:
    options = [o.strip() for o in (arg or "").split("|") if o.strip()]
    return None if value in options else f"expected one of: {', '.join(options)}"


def _str(_value: str, _arg: str | None) -> str | None:
    return None


def _regex(value: str, arg: str | None) -> str | None:
    if not arg:
        raise ValueError("regex hint needs a pattern, e.g. type: regex(^sk_)")
    try:
        pattern = re.compile(arg)
    except re.error as exc:
        raise ValueError(f"bad pattern in regex hint {arg!r}: {exc}") from None
    return None if pattern.search(value) else f"does not match /{arg}/"


VALIDATORS: dict[str, Callable[[str, str | None], str | None]] = {
    "int": _int,
    "port": _port,
    "bool": _bool,
    "url": _url,
    "email": _email,
    "enum": _enum,
    "str": _str,
    "regex": _regex,
}


def hint_from_comment(comment: str | None) -> tuple[str, str | None] | None:
    if not comment:
        return None
    match = _HINT_RE.search(comment)
    if not match:
        return None
    name = match.group(1).lower()
    if name not in VALIDATORS:
        raise ValueError(f"unknown type hint {name!r}")
    return name, match.group(2)


def is_optional(comment: str | None) -> bool:
    return bool(comment) and re.search(r"\boptional\b", comment, re.IGNORECASE) is not None


def validate(value: str, hint: tuple[str, str | None]) -> str | None:
    name, arg = hint
    return VALIDATORS[name](value, arg)
