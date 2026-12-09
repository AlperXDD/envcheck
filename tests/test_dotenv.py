import pytest

from envcheck.dotenv import ParseError, parse


def values(text):
    return {e.key: e.value for e in parse(text)}


def test_basic_and_export():
    assert values("A=1\nexport B = two\n") == {"A": "1", "B": "two"}


def test_quotes_and_escapes():
    got = values('A="line\\nbreak"\nB=\'raw\\n\'\nC="has # hash"\n')
    assert got == {"A": "line\nbreak", "B": "raw\\n", "C": "has # hash"}


def test_inline_comment_needs_whitespace():
    got = values("URL=http://x/#frag\nPORT=80 # web\n")
    assert got == {"URL": "http://x/#frag", "PORT": "80"}


def test_preceding_comment_is_attached():
    (entry,) = parse("# type: int\nWORKERS=4\n")
    assert entry.comment == "type: int"


def test_blank_line_detaches_comment():
    (entry,) = parse("# header\n\nKEY=v\n")
    assert entry.comment is None


def test_empty_value():
    assert values("EMPTY=\n") == {"EMPTY": ""}


@pytest.mark.parametrize(
    "text, msg",
    [
        ("NOEQUALS\n", "expected KEY=VALUE"),
        ("1BAD=x\n", "invalid key"),
        ('A="open\n', "unterminated"),
        ('A="x" junk\n', "unexpected text"),
    ],
)
def test_errors_report_line(text, msg):
    with pytest.raises(ParseError, match=msg) as info:
        parse("OK=1\n" + text)
    assert info.value.lineno == 2
