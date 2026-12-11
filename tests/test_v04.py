import io

import pytest

from envcheck.check import check
from envcheck.cli import main
from envcheck.dotenv import ParseError, parse
from envcheck.rules import validate

PEM = """KEY="-----BEGIN PRIVATE KEY-----
MIIBVgIBADANBgkqhkiG9w0BAQEFAASCAUAwggE8
-----END PRIVATE KEY-----" # optional
NEXT=1
"""


def test_multiline_quoted_value():
    entries = parse(PEM)
    assert [e.key for e in entries] == ["KEY", "NEXT"]
    assert entries[0].value.splitlines()[1] == "MIIBVgIBADANBgkqhkiG9w0BAQEFAASCAUAwggE8"
    assert entries[0].comment == "optional"
    assert entries[1].lineno == 4


def test_multiline_single_quotes_and_escaped_quote():
    entries = parse('A=\'one\ntwo\'\nB="say \\"hi\\"\nbye"\n')
    assert entries[0].value == "one\ntwo"
    assert entries[1].value == 'say "hi"\nbye'


def test_unterminated_multiline_value_is_still_an_error():
    with pytest.raises(ParseError, match="unterminated"):
        parse('KEY="never closed\nMORE=1\n')


def test_bom_is_ignored(tmp_path):
    (tmp_path / ".env.example").write_text("PORT=\n", encoding="utf-8")
    (tmp_path / ".env").write_bytes(b"\xef\xbb\xbfPORT=8080\n")
    out = io.StringIO()
    code = main([str(tmp_path / ".env"), "-e", str(tmp_path / ".env.example")], out=out)
    assert code == 0, out.getvalue()


@pytest.mark.parametrize("value", ["8_080", "٣٠٠٠", " 80", "0x50"])
def test_port_and_int_need_plain_digits(value):
    assert validate(value, ("port", None)) is not None
    assert validate(value, ("int", None)) is not None


@pytest.mark.parametrize(
    "hint, value, ok",
    [
        (("int", "1..10"), "10", True),
        (("int", "1..10"), "11", False),
        (("int", "0.."), "-1", False),
        (("int", "..5"), "-100", True),
        (("float", None), "0.25", True),
        (("float", None), "1e-3", True),
        (("float", None), "nan", False),
        (("float", "0..1"), "1.5", False),
        (("float", "0..1"), ".5", True),
    ],
)
def test_ranges_and_floats(hint, value, ok):
    assert (validate(value, hint) is None) is ok


def test_range_message_and_bad_range():
    assert validate("11", ("int", "1..10")) == "expected an integer in 1..10"
    with pytest.raises(ValueError, match="bad range"):
        validate("1", ("int", "one..ten"))


def test_range_hint_from_example_comment():
    example = parse("# type: int(1..64)\nWORKERS=4\n")
    report = check(parse("WORKERS=100\n"), example)
    assert [str(p) for p in report.errors] == ["invalid   WORKERS (line 1): expected an integer in 1..64"]
