"""envcheck command line entry point."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence, TextIO

from . import __version__
from .check import check
from .dotenv import ParseError, load


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="envcheck",
        description="Check a .env file against .env.example: missing, empty, extra and mistyped keys.",
    )
    parser.add_argument("env", nargs="?", default=".env", help="env file to check (default: .env)")
    parser.add_argument("-e", "--example", default=".env.example", help="template file (default: .env.example)")
    parser.add_argument("--strict", action="store_true", help="treat warnings (extra keys) as failures")
    parser.add_argument("-q", "--quiet", action="store_true", help="print nothing, only set the exit code")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Sequence[str] | None = None, out: TextIO | None = None) -> int:
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    try:
        env = load(args.env)
        example = load(args.example)
        report = check(env, example)
    except (OSError, ParseError, ValueError) as exc:
        print(f"envcheck: {exc}", file=sys.stderr)
        return 2

    if not args.quiet:
        for problem in report.problems:
            print(str(problem), file=out)
        status = "OK" if report.ok(args.strict) else "FAILED"
        print(f"{status}: {len(report.errors)} error(s), {len(report.warnings)} warning(s)", file=out)
    return 0 if report.ok(args.strict) else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
