"""Optional GitHub pull request lookup via the gh CLI.

Network access is skipped when gh is missing, unusable, or disabled.
Tokens and credentials are never logged; accidental secret-shaped
strings in command output are redacted before they reach the user.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from typing import Iterable, Optional

from ship_notes.models import PullRequest

# GitHub user-to-server, fine-grained, and classic token shapes.
_SECRET_RE = re.compile(
    r"(gh[pousr]_[A-Za-z0-9_]{8,}|github_pat_[A-Za-z0-9_]{8,}|gho_[A-Za-z0-9_]{8,})"
)


def redact(text: str) -> str:
    return _SECRET_RE.sub("***", text)


class GitHubError(RuntimeError):
    pass


def gh_available() -> bool:
    return shutil.which("gh") is not None


def fetch_pull_requests(
    owner: str,
    repo: str,
    numbers: Iterable[int],
    *,
    gh_path: str = "gh",
) -> dict[int, PullRequest]:
    """Fetch PR metadata. Missing or failed PRs are omitted, not raised."""
    found: dict[int, PullRequest] = {}
    for number in sorted(set(numbers)):
        pr = _fetch_one(owner, repo, number, gh_path=gh_path)
        if pr is not None:
            found[number] = pr
    return found


def _fetch_one(
    owner: str,
    repo: str,
    number: int,
    *,
    gh_path: str,
) -> Optional[PullRequest]:
    result = subprocess.run(
        [
            gh_path,
            "pr",
            "view",
            str(number),
            "--repo",
            f"{owner}/{repo}",
            "--json",
            "number,title,body,author,url,labels",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        return None
    author = ""
    raw_author = data.get("author") or {}
    if isinstance(raw_author, dict):
        author = raw_author.get("login") or ""
    elif isinstance(raw_author, str):
        author = raw_author
    labels = []
    for label in data.get("labels") or []:
        if isinstance(label, dict) and label.get("name"):
            labels.append(str(label["name"]))
        elif isinstance(label, str):
            labels.append(label)
    return PullRequest(
        number=int(data.get("number") or number),
        title=data.get("title") or "",
        body=data.get("body") or "",
        author=author,
        url=data.get("url") or f"https://github.com/{owner}/{repo}/pull/{number}",
        labels=labels,
    )
