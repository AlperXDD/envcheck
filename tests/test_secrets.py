import pytest

from envcheck.check import check, find_secrets
from envcheck.cli import main
from envcheck.dotenv import parse

# Test values are assembled from pieces so the file never holds a literal credential
# (and secret scanners don't flag the test suite).
STRIPE_BODY = "4eC39Hq" + "LyjWDarjtT1zdp7dc"


@pytest.mark.parametrize(
    "value, name",
    [
        ("AKIAIOSFODNN7EXAMPLE", "AWS access key"),
        ("gh" + "p_" + "aB3dE5fG7hJ9kL1mN3pQ5rS7tU9vW1xY3zA5", "GitHub token"),
        ("xo" + "xb-1234567890-abcdefghij", "Slack token"),
        ("sk_" + "live_" + STRIPE_BODY, "Stripe live key"),
        ("AI" + "zaSyD-9tSrke72PouQMnMX-a7eZSW0jkFMBWY", "Google API key"),
        ('"-----BEGIN RSA PRIVATE KEY-----\\nMIIE\\n-----END RSA PRIVATE KEY-----"', "private key"),
    ],
)
def test_real_looking_secrets_in_the_example_are_errors(value, name):
    problems = find_secrets(parse(f"KEY={value}"))
    assert [p.kind for p in problems] == ["secret"]
    assert name in problems[0].detail
    assert value not in str(problems[0])  # never echo the secret


@pytest.mark.parametrize(
    "value",
    [
        "AKIAXXXXXXXXXXXXXXXX",
        "changeme",
        "sk_" + "test_" + STRIPE_BODY,
        "ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
        "",
    ],
)
def test_placeholders_pass(value):
    assert find_secrets(parse(f"KEY={value}")) == []


def test_allow_secret_comment():
    assert find_secrets(parse("# public demo key, allow-secret\nKEY=AKIAIOSFODNN7EXAMPLE")) == []


def test_secrets_in_the_env_file_itself_are_fine():
    env = parse("KEY=AKIAIOSFODNN7EXAMPLE")
    example = parse("KEY=")
    assert check(env, example).ok()


def test_cli_fails_on_secret_in_example(tmp_path, capsys):
    (tmp_path / ".env").write_text("AWS_ACCESS_KEY_ID=x\n", encoding="utf-8")
    (tmp_path / ".env.example").write_text("AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n", encoding="utf-8")
    code = main([str(tmp_path / ".env"), "--example", str(tmp_path / ".env.example")])
    assert code == 1
    captured = capsys.readouterr()
    assert "looks like a real AWS access key" in captured.out + captured.err
