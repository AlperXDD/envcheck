# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.5.0] - 2026-12-12

### Added
- `secret` errors for values in the example file that look like real credentials: AWS access
  keys, GitHub/Slack/Google/OpenAI/Anthropic tokens, Stripe live keys and private keys. The value
  is never printed; placeholders (`AKIAXXXXXXXXXXXXXXXX`) pass, and `allow-secret` in a key's
  comment silences it. Also `envcheck.check.find_secrets()`.

## [0.4.0] - 2026-12-12

### Added
- Range hints: `type: int(1..64)`, `int(0..)`, `float(..1.5)`.
- `type: float` (decimals and exponents; `nan`/`inf` are rejected).
- Quoted values may span lines, so PEM keys and certificates parse.

### Fixed
- A UTF-8 byte order mark (Notepad and some other Windows editors write one) made the first
  key invalid (`invalid key '\ufeffPORT'`).
- `int` and `port` accepted what Python's `int()` accepts, such as `8_080` or non-ASCII
  digits; they now need plain ASCII digits.
- The README pinned the GitHub Action and pre-commit hook to v0.2.0.

## [0.3.0] - 2026-12-11

### Added
- `--fix` appends missing keys to the env file with the example's defaults and comments
  (creating the file if needed); existing values are never changed.
- `--os-env` checks the process environment instead of a file, for containers and CI.
- `regex(...)` type hint; patterns may contain parentheses.
- `check(..., report_extra=False)` and `missing_block()` for library use.

## [0.2.0] - 2026-12-10

### Added
- `--format json` for machine-readable output.
- `--format github` to emit GitHub Actions annotations, so problems show up inline on pull requests.
- Composite GitHub Action (`action.yml`) and a pre-commit hook definition.
- CI on Linux, Windows and macOS for Python 3.10–3.13.

## [0.1.0]

### Added
- First release.
