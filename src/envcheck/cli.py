"""envcheck command line entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Sequence
from typing import TextIO

from . import __version__
from .check import check, missing_block
from .dotenv import Entry, ParseError, load, parse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envcheck",
        description="Check a .env file against .env.example: missing, empty, extra and mistyped keys.",
    )
    parser.add_argument("env", nargs="?", default=".env", help="env file to check (default: .env)")
    parser.add_argument(
        "-e", "--example", default=".env.example", help="template file (default: .env.example)"
    )
    parser.add_argument("--strict", action="store_true", help="treat warnings (extra keys) as failures")
    parser.add_argument(
        "-f",
        "--format",
        choices=("text", "json", "github"),
        default="text",
        help="output format; 'github' emits workflow annotations (default: text)",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--os-env",
        action="store_true",
        help="check the process environment instead of a file (containers, CI); extra keys are ignored",
    )
    source.add_argument(
        "--fix",
        action="store_true",
        help="append missing keys (with the example's defaults and comments) to the env file, then check",
    )
    parser.add_argument("-q", "--quiet", action="store_true", help="print nothing, only set the exit code")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _emit(report, args: argparse.Namespace, out: TextIO) -> None:
    ok = report.ok(args.strict)
    if args.format == "json":
        payload = {
            "ok": ok,
            "env": args.env,
            "example": args.example,
            "problems": [
                {"kind": p.kind, "key": p.key, "detail": p.detail, "line": p.lineno, "error": p.is_error}
                for p in report.problems
            ],
        }
        print(json.dumps(payload, indent=2), file=out)
        return
    if args.format == "github":
        for p in report.problems:
            level = "error" if p.is_error or args.strict else "warning"
            # missing keys have no line in the env file, so point at the file itself
            loc = f"file={args.env}" + (f",line={p.lineno}" if p.lineno else "")
            message = f"{p.kind} {p.key}" + (f": {p.detail}" if p.detail else "")
            print(f"::{level} {loc},title=envcheck::{message}", file=out)
    else:
        for p in report.problems:
            print(str(p), file=out)
    status = "OK" if ok else "FAILED"
    print(f"{status}: {len(report.errors)} error(s), {len(report.warnings)} warning(s)", file=out)


def _fix(path: str, example: list[Entry]) -> None:
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except FileNotFoundError:
        text = ""
    block = missing_block(parse(text), example)
    if not block:
        return
    if text and not text.endswith("\n"):
        text += "\n"
    if text:
        text += "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text + block)
    added = sum(1 for line in block.splitlines() if not line.startswith("#"))
    print(f"envcheck: added {added} missing key(s) to {path}", file=sys.stderr)


def main(argv: Sequence[str] | None = None, out: TextIO | None = None) -> int:
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    try:
        example = load(args.example)
        if args.os_env:
            args.env = "<environment>"
            env = [Entry(k, v, 0) for k, v in os.environ.items()]
        else:
            if args.fix:
                _fix(args.env, example)
            env = load(args.env)
        report = check(env, example, report_extra=not args.os_env)
    except (OSError, ParseError, ValueError) as exc:
        print(f"envcheck: {exc}", file=sys.stderr)
        return 2

    if not args.quiet:
        _emit(report, args, out)
    return 0 if report.ok(args.strict) else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
