from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


def run_git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if check and result.returncode != 0:
        raise AssertionError(
            f"git {' '.join(args)} failed:\n{result.stderr or result.stdout}"
        )
    return result


def write_and_commit(
    repo: Path,
    message: str,
    filename: str = "changes.txt",
    content: str | None = None,
) -> str:
    path = repo / filename
    existing = path.read_text() if path.exists() else ""
    path.write_text(existing + (content or message) + "\n")
    run_git(repo, "add", filename)
    run_git(repo, "commit", "-m", message)
    sha = run_git(repo, "rev-parse", "HEAD").stdout.strip()
    return sha


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    repo = tmp_path / "app"
    repo.mkdir()
    run_git(repo, "init", "-b", "main")
    run_git(repo, "config", "user.name", "Test User")
    run_git(repo, "config", "user.email", "test@example.com")
    run_git(repo, "config", "commit.gpgsign", "false")
    return repo


def build_sample_history(repo: Path) -> Path:
    """A small, deterministic history used by several tests and the example."""
    write_and_commit(repo, "Initial commit", content="start")
    write_and_commit(repo, "feat: add login form")
    write_and_commit(repo, "fix: handle empty password")
    write_and_commit(repo, "docs: mention login in the README")
    run_git(repo, "tag", "v0.1.0")
    write_and_commit(
        repo,
        "feat(api)!: rename /users to /accounts\n\nBREAKING CHANGE: the /users endpoint was removed.",
    )
    write_and_commit(repo, "fix: typo in error message")
    write_and_commit(repo, "perf: cache session tokens")
    write_and_commit(repo, "Add forgotten logout button")
    write_and_commit(repo, "Fixed crash on logout (#42)")
    write_and_commit(repo, "chore: bump dev tools")
    write_and_commit(repo, "test: cover logout path")
    run_git(repo, "tag", "v0.2.0")
    write_and_commit(repo, "docs: add a troubleshooting note")
    return repo


@pytest.fixture
def sample_history(repo: Path) -> Path:
    return build_sample_history(repo)
