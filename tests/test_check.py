import io

import pytest

from envcheck.check import check
from envcheck.cli import main
from envcheck.dotenv import parse
from envcheck.rules import hint_from_comment, validate

EXAMPLE = """\
# type: url
DATABASE_URL=postgres://user:pass@localhost/db
# type: port
PORT=8000
# type: enum(debug|info|warning)
LOG_LEVEL=info
# optional
SENTRY_DSN=
SECRET_KEY=
"""


def kinds(env_text):
    return sorted((p.kind, p.key) for p in check(parse(env_text), parse(EXAMPLE)).problems)


def test_clean_env_passes():
    env = "DATABASE_URL=postgres://u@h/db\nPORT=8080\nLOG_LEVEL=debug\nSECRET_KEY=s3cret\n"
    assert kinds(env) == []


def test_missing_empty_invalid_extra_duplicate():
    env = "DATABASE_URL=nope\nPORT=99999\nLOG_LEVEL=loud\nSECRET_KEY=\nDEBUG=1\nDEBUG=0\n"
    assert kinds(env) == [
        ("duplicate", "DEBUG"),
        ("empty", "SECRET_KEY"),
        ("extra", "DEBUG"),
        ("invalid", "DATABASE_URL"),
        ("invalid", "LOG_LEVEL"),
        ("invalid", "PORT"),
    ]


def test_missing_required_but_not_optional():
    assert kinds("PORT=1\nLOG_LEVEL=info\n") == [("missing", "DATABASE_URL"), ("missing", "SECRET_KEY")]


@pytest.mark.parametrize(
    "hint, good, bad",
    [
        ("type: int", "-3", "3.5"),
        ("type: bool", "Yes", "maybe"),
        ("type: email", "a@b.co", "a@b"),
        ("type: str", "anything", None),
    ],
)
def test_validators(hint, good, bad):
    parsed = hint_from_comment(hint)
    assert validate(good, parsed) is None
    if bad is not None:
        assert validate(bad, parsed)


def test_unknown_hint_is_an_error():
    with pytest.raises(ValueError):
        hint_from_comment("type: uuid")


def test_cli_exit_codes(tmp_path):
    (tmp_path / ".env.example").write_text(EXAMPLE, encoding="utf-8")
    env = tmp_path / ".env"
    env.write_text(
        "DATABASE_URL=postgres://u@h/db\nPORT=80\nLOG_LEVEL=info\nSECRET_KEY=x\nEXTRA=1\n", encoding="utf-8"
    )
    args = [str(env), "-e", str(tmp_path / ".env.example")]

    out = io.StringIO()
    assert main(args, out=out) == 0
    assert "1 warning(s)" in out.getvalue()
    assert main([*args, "--strict", "-q"], out=io.StringIO()) == 1
    assert main([str(tmp_path / "missing.env"), "-e", args[2]], out=io.StringIO()) == 2
