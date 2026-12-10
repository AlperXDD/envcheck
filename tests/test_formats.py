import io
import json

from envcheck.cli import main


def _files(tmp_path):
    (tmp_path / ".env.example").write_text("# type: port\nPORT=8000\nSECRET=\n", encoding="utf-8")
    (tmp_path / ".env").write_text("PORT=abc\nDEBUG=1\n", encoding="utf-8")
    return str(tmp_path / ".env"), str(tmp_path / ".env.example")


def test_json_output(tmp_path):
    env, example = _files(tmp_path)
    out = io.StringIO()
    assert main([env, "-e", example, "-f", "json"], out=out) == 1
    data = json.loads(out.getvalue())
    assert data["ok"] is False
    kinds = {(p["kind"], p["key"]) for p in data["problems"]}
    assert kinds == {("invalid", "PORT"), ("missing", "SECRET"), ("extra", "DEBUG")}


def test_github_annotations(tmp_path):
    env, example = _files(tmp_path)
    out = io.StringIO()
    main([env, "-e", example, "-f", "github"], out=out)
    lines = out.getvalue().splitlines()
    assert any(l.startswith(f"::error file={env},line=1,title=envcheck::invalid PORT") for l in lines)
    assert any(l.startswith("::warning ") and "extra DEBUG" in l for l in lines)
    assert any(l == f"::error file={env},title=envcheck::missing SECRET" for l in lines)


def test_strict_turns_warnings_into_errors(tmp_path):
    env, example = _files(tmp_path)
    out = io.StringIO()
    main([env, "-e", example, "-f", "github", "--strict"], out=out)
    assert not any(l.startswith("::warning") for l in out.getvalue().splitlines())
