# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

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
