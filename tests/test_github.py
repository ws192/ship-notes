import json

from ship_notes.github import fetch_pull_requests, redact


def test_redact_token_shapes():
    text = "token=gho_ABCDEFghijklmnop123456 and also github_pat_ABCDEFGH12345678 rest"
    cleaned = redact(text)
    assert "gho_" not in cleaned or "***" in cleaned
    assert "ABCDEFghijklmnop123456" not in cleaned
    assert "ABCDEFGH12345678" not in cleaned
    assert "***" in cleaned


def test_fetch_pull_requests_parses_gh_json(tmp_path, monkeypatch):
    from ship_notes import github as github_mod

    payload = {
        "number": 42,
        "title": "fix: prevent crash on logout",
        "body": "Details",
        "author": {"login": "linus"},
        "url": "https://github.com/example/app/pull/42",
        "labels": [{"name": "bug"}],
    }

    def fake_run(args, **kwargs):
        class Result:
            returncode = 0
            stdout = json.dumps(payload)
            stderr = ""

        assert args[0].endswith("fake-gh") or args[0] == "fake-gh"
        assert "42" in args
        return Result()

    monkeypatch.setattr(github_mod.subprocess, "run", fake_run)
    found = fetch_pull_requests("example", "app", [42], gh_path="fake-gh")
    assert 42 in found
    assert found[42].author == "linus"
    assert found[42].title.startswith("fix:")
    assert found[42].labels == ["bug"]


def test_fetch_pull_requests_skips_failures(monkeypatch):
    from ship_notes import github as github_mod

    def fake_run(args, **kwargs):
        class Result:
            returncode = 1
            stdout = ""
            stderr = "not found"

        return Result()

    monkeypatch.setattr(github_mod.subprocess, "run", fake_run)
    assert fetch_pull_requests("example", "app", [1, 2]) == {}
