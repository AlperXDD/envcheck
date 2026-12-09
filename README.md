# envcheck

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
| `int` | any integer |
| `port` | 1–65535 |
| `bool` | true/false, 1/0, yes/no, on/off |
| `url` | needs a scheme and a host |
| `email` | `name@domain.tld` |
| `enum(a\|b)` | one of the listed values |
| `str` | anything (default) |

Keys marked `optional` may be missing or empty.

## Usage

```bash
envcheck                         # .env vs .env.example
envcheck .env.prod -e .env.example
envcheck --strict                # extra keys fail too
envcheck -q && ./start.sh        # just the exit code
```

Exit codes: `0` ok, `1` problems found, `2` a file could not be read or parsed.

### As a pre-commit / CI step

```yaml
- name: Validate env template
  run: envcheck .env.ci --strict
```

## Parser notes

- `KEY=value`, `export KEY=value`, single and double quotes
- Double-quoted values support `\n`, `\t`, `\"`, `\\`
- `#` starts an inline comment only after whitespace, so `URL=http://x/#anchor` keeps its fragment
- Parse errors include the line number

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT
