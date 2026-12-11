import io

import pytest

from envcheck.check import check, missing_block
from envcheck.cli import main
from envcheck.dotenv import parse

EXAMPLE = """\
# type: port
PORT=8000
# type: regex(^(sk|pk)_(test|live)_)
STRIPE_KEY=
# optional
SENTRY_DSN=
GREETING=hello world
"""


def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return str(path)


@pytest.mark.parametrize("value, ok", [("sk_live_abc", True), ("pk_test_1", True), ("rk_live_x", False)])
def test_regex_hint(value, ok):
    report = check(parse(f"PORT=1\nSTRIPE_KEY={value}\nGREETING=x\n"), parse(EXAMPLE))
    assert report.ok() is ok
    if not ok:
        assert "does not match" in report.errors[0].detail


def test_regex_hint_bad_pattern():
    with pytest.raises(ValueError, match="bad pattern"):
        check(parse("A=x\n"), parse("# type: regex([)\nA=\n"))


def test_missing_block_keeps_comments_defaults_and_quotes():
    block = missing_block(parse("PORT=9000\n"), parse(EXAMPLE))
    assert block == (
        '# type: regex(^(sk|pk)_(test|live)_)\nSTRIPE_KEY=\n# optional\nSENTRY_DSN=\nGREETING="hello world"\n'
    )
    assert missing_block(parse(EXAMPLE), parse(EXAMPLE)) == ""


def test_fix_appends_and_never_overwrites(tmp_path, capsys):
    example = write(tmp_path, ".env.example", EXAMPLE)
    env = write(tmp_path, ".env", "PORT=9000")  # no trailing newline
    code = main([env, "-e", example, "--fix"], out=io.StringIO())
    text = (tmp_path / ".env").read_text(encoding="utf-8")
    assert text.startswith("PORT=9000\n\n# type: regex")
    assert 'GREETING="hello world"' in text
    assert "added 3 missing key(s)" in capsys.readouterr().err
    assert code == 1  # STRIPE_KEY is still empty: the user has to fill it in
    assert parse(text)[-1].value == "hello world"  # quoting round-trips


def test_fix_creates_missing_env_file(tmp_path):
    example = write(tmp_path, ".env.example", "A=1\nB=2\n")
    env = str(tmp_path / ".env")
    assert main([env, "-e", example, "--fix", "-q"]) == 0
    assert (tmp_path / ".env").read_text(encoding="utf-8") == "A=1\nB=2\n"


def test_os_env_mode(tmp_path, monkeypatch):
    example = write(tmp_path, ".env.example", "# type: port\nAPP_PORT=\nAPP_SECRET=\n")
    monkeypatch.setenv("APP_PORT", "70000")
    monkeypatch.delenv("APP_SECRET", raising=False)
    out = io.StringIO()
    assert main(["--os-env", "-e", example], out=out) == 1
    lines = out.getvalue().splitlines()
    assert lines[0].startswith("missing   APP_SECRET") or lines[1].startswith("missing   APP_SECRET")
    assert not any(line.startswith("extra") for line in lines)  # PATH etc. are not reported
    monkeypatch.setenv("APP_PORT", "8080")
    monkeypatch.setenv("APP_SECRET", "s3cret")
    assert main(["--os-env", "-e", example, "-q"]) == 0


def test_os_env_and_fix_are_exclusive(capsys):
    with pytest.raises(SystemExit):
        main(["--os-env", "--fix"])
