"""Type hints read from comments in the example file, e.g. `# type: int`."""

from __future__ import annotations

import re
from collections.abc import Callable
from urllib.parse import urlparse

# greedy argument so regex hints may contain parentheses: `type: regex(^(sk|pk)_live_)`
_HINT_RE = re.compile(r"\btype:\s*([a-z]+)(?:\((.*)\))?", re.IGNORECASE)
_TRUE_FALSE = {"true", "false", "1", "0", "yes", "no", "on", "off"}


# plain ASCII digits only: Python's int() also takes "1_000" and "٣", most programs don't
_INT_RE = re.compile(r"[+-]?[0-9]+")
_FLOAT_RE = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_RANGE_RE = re.compile(r"\s*(-?[0-9.]*)\s*\.\.\s*(-?[0-9.]*)\s*")


def _bounds(arg: str | None) -> tuple[float | None, float | None]:
    if not arg:
        return None, None
    m = _RANGE_RE.fullmatch(arg)
    if not m:
        raise ValueError(f"bad range {arg!r} in type hint; use e.g. int(1..10), int(0..), float(..1.5)")
    lo, hi = (float(x) if x else None for x in m.groups())
    return lo, hi


def _in_range(number: float, arg: str | None, kind: str) -> str | None:
    lo, hi = _bounds(arg)
    if (lo is not None and number < lo) or (hi is not None and number > hi):

        def fmt(x: float | None) -> str:
            return "" if x is None else (str(int(x)) if x == int(x) else str(x))

        return f"expected {kind} in {fmt(lo)}..{fmt(hi)}"
    return None


def _int(value: str, arg: str | None) -> str | None:
    if not _INT_RE.fullmatch(value):
        return "expected an integer"
    return _in_range(int(value), arg, "an integer")


def _float(value: str, arg: str | None) -> str | None:
    if not _FLOAT_RE.fullmatch(value):
        return "expected a number"
    return _in_range(float(value), arg, "a number")


def _port(value: str, arg: str | None) -> str | None:
    if not _INT_RE.fullmatch(value) or not 0 < int(value) < 65536:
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
    "float": _float,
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
