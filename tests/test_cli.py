import json

from ship_notes.cli import main


def test_cli_markdown(sample_history, capsys):
    code = main(
        [
            "--repo",
            str(sample_history),
            "v0.1.0..v0.2.0",
            "--no-github",
            "--version",
            "0.2.0",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.startswith("# 0.2.0\n")
    assert "Breaking changes" in captured.out
    assert "Features" in captured.out


def test_cli_json_and_plain(sample_history, capsys):
    assert main(["--repo", str(sample_history), "--from", "v0.1.0", "--to", "v0.2.0", "--no-github", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["range"]["spec"] == "v0.1.0..v0.2.0"
    assert data["stats"]["commits"] == 7

    assert main(["--repo", str(sample_history), "v0.2.0", "--no-github", "--format", "plain"]) == 0
    plain = capsys.readouterr().out
    assert "Troubleshooting note" in plain or "troubleshooting" in plain.lower()


def test_cli_bad_repo(tmp_path, capsys):
    missing = tmp_path / "nope"
    code = main(["--repo", str(missing), "--no-github"])
    captured = capsys.readouterr()
    assert code == 2
    assert "ship-notes:" in captured.err


def test_cli_help_and_tool_version(capsys):
    try:
        main(["--help"])
    except SystemExit as exc:
        assert exc.code == 0
    help_out = capsys.readouterr().out.lower()
    assert "revision range" in help_out or "release notes" in help_out

    try:
        main(["-V"])
    except SystemExit as exc:
        assert exc.code == 0
    out = capsys.readouterr().out
    assert "ship-notes" in out
