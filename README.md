# envcheck

[![CI](https://github.com/AlperXDD/envcheck/actions/workflows/ci.yml/badge.svg)](https://github.com/AlperXDD/envcheck/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/dependencies-0-success)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
![License](https://img.shields.io/badge/license-MIT-blue)

Catch broken `.env` files before your app does. `envcheck` compares a `.env` against the committed
`.env.example` and reports missing, empty, extra, duplicated and mistyped keys. Zero dependencies.

```text
$ envcheck
missing   SECRET_KEY
invalid   PORT (line 2): expected a port number (1-65535)
extra     DEBUG (line 5): not in example file
FAILED: 2 error(s), 1 warning(s)
```

## Typed examples

Comments above a key in `.env.example` become rules:

```bash
# type: url
DATABASE_URL=postgres://user:pass@localhost/app
# type: port
PORT=8000
# type: enum(debug|info|warning|error)
LOG_LEVEL=info
# type: bool
FEATURE_SIGNUP=true
# optional
SENTRY_DSN=
SECRET_KEY=
```

| Hint | Accepts |
| --- | --- |
| `int`, `int(1..64)`, `int(0..)` | plain ASCII digits (not `8_080`), optionally within a range |
| `float`, `float(0..1)` | a decimal or `1e-3` style number (not `nan`/`inf`), optionally within a range |
| `port` | 1–65535 |
| `bool` | true/false, 1/0, yes/no, on/off |
| `url` | needs a scheme and a host |
| `email` | `name@domain.tld` |
| `enum(a\|b)` | one of the listed values |
| `regex(^sk_(test\|live)_)` | values the pattern matches (searched, so anchor with `^`/`$`) |
| `str` | anything (default) |

Keys marked `optional` may be missing or empty.

```text
$ envcheck
invalid   WORKERS (line 1): expected an integer in 1..64
invalid   PORT (line 2): expected a port number (1-65535)
FAILED: 2 error(s), 0 warning(s)
```

(`WORKERS=200` against `# type: int(1..64)`, and `PORT=8_000`, which Python's `int()` would
accept but your web server won't.)

## Real secrets in the example file

`.env.example` is committed, so a real key pasted into it is a leak. envcheck flags values that
look like real credentials (AWS access keys, GitHub, Slack, Google, OpenAI and Anthropic tokens,
Stripe live keys, private keys) as errors, without printing the value. Obvious placeholders such
as `AKIAXXXXXXXXXXXXXXXX` pass:

```text
$ envcheck
secret    AWS_ACCESS_KEY_ID (line 3): looks like a real AWS access key; use a placeholder in the example file
secret    STRIPE_KEY (line 4): looks like a real Stripe live key; use a placeholder in the example file
FAILED: 2 error(s), 0 warning(s)
```

A public demo key can stay with `allow-secret` in its comment. The `.env` file itself is never
checked for secrets: that is where they belong.

## Usage

```bash
envcheck                         # .env vs .env.example
envcheck .env.prod -e .env.example
envcheck --strict                # extra keys fail too
envcheck -q && ./start.sh        # just the exit code
```

Exit codes: `0` ok, `1` problems found, `2` a file could not be read or parsed.

## New clone? `--fix`

`--fix` appends every missing key to `.env` with the example's default and comment (creating the
file if needed), then checks. Values you already set are never touched:

```text
$ envcheck --fix
envcheck: added 3 missing key(s) to .env
empty     STRIPE_KEY (line 6)
FAILED: 1 error(s), 0 warning(s)
$ cat .env
PORT=9000

# type: url
DATABASE_URL=postgres://localhost/app
# type: regex(^sk_(test|live)_)
STRIPE_KEY=
GREETING="hello world"
```

## No `.env` file? `--os-env`

In containers and CI the configuration lives in real environment variables. `--os-env` checks
those against the example instead of a file (other variables such as `PATH` are ignored):

```text
$ docker run --env-file prod.env myapp envcheck --os-env
invalid   STRIPE_KEY: does not match /^sk_(test|live)_/
FAILED: 1 error(s), 0 warning(s)
```

### Output formats

`--format text` (default), `--format json` for scripts, and `--format github`, which prints
[workflow annotations](https://docs.github.com/actions/reference/workflow-commands-for-github-actions)
so each problem is shown on the right line of the env file in the pull request.

## GitHub Action

```yaml
# .github/workflows/env.yml
name: Env
on: [push, pull_request]
jobs:
  envcheck:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: AlperXDD/envcheck@v0.5.0
        with:
          env: .env.ci
          example: .env.example
          strict: true
```

## pre-commit

```yaml
- repo: https://github.com/AlperXDD/envcheck
  rev: v0.5.0
  hooks:
    - id: envcheck
```

## Parser notes

- `KEY=value`, `export KEY=value`, single and double quotes
- Double-quoted values support `\n`, `\t`, `\"`, `\\`
- Quoted values may span several lines, so PEM keys and certificates can be pasted as-is
- A UTF-8 byte order mark (added by some Windows editors) is ignored
- `#` starts an inline comment only after whitespace, so `URL=http://x/#anchor` keeps its fragment
- Parse errors include the line number

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
