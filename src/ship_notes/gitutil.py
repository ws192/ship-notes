"""Git helpers. All git interaction goes through this module."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Optional

from ship_notes.classify import extract_pr_number
from ship_notes.models import Commit, RevisionRange

RECORD_SEP = "\x1e"
FIELD_SEP = "\x1f"


class GitError(RuntimeError):
    """A git command failed or the path is not a repository."""


def run_git(repo: str | Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip() or "git command failed"
        raise GitError(detail)
    return result.stdout


def is_git_repo(repo: str | Path) -> bool:
    try:
        out = run_git(repo, "rev-parse", "--is-inside-work-tree")
    except GitError:
        return False
    return out.strip() == "true"


def resolve_ref(repo: str | Path, ref: str) -> str:
    return run_git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}").strip()


def latest_tag(repo: str | Path, reachable_from: str = "HEAD") -> Optional[str]:
    """Return the highest version-like tag reachable from a ref, if any."""
    output = run_git(
        repo,
        "tag",
        "--merged",
        reachable_from,
        "--sort=-v:refname",
    )
    tags = [line.strip() for line in output.splitlines() if line.strip()]
    return tags[0] if tags else None


def parse_range_spec(
    repo: str | Path,
    range_arg: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
) -> RevisionRange:
    """Resolve a user-supplied range into a git A..B spec.

    Defaults: latest tag..HEAD, or the full history if there is no tag.
    A single ref means that ref..HEAD. start is exclusive, like git log A..B.
    """
    if range_arg and (start or end):
        raise GitError("Pass either a range argument or --from/--to, not both.")

    if range_arg:
        if "..." in range_arg:
            left, right = range_arg.split("...", 1)
            start, end = left.strip() or None, right.strip() or "HEAD"
            spec = f"{start}...{end}" if start else end
        elif ".." in range_arg:
            left, right = range_arg.split("..", 1)
            start, end = left.strip() or None, right.strip() or "HEAD"
            spec = f"{start}..{end}" if start else end
        else:
            start, end = range_arg, "HEAD"
            spec = f"{start}..{end}"
    else:
        end = end or "HEAD"
        if start:
            spec = f"{start}..{end}"
        else:
            tag = latest_tag(repo, end)
            if tag:
                start = tag
                spec = f"{start}..{end}"
            else:
                start = None
                spec = end

    end_resolved = resolve_ref(repo, end)
    start_resolved = resolve_ref(repo, start) if start else None
    return RevisionRange(
        spec=spec,
        start=start,
        end=end,
        start_resolved=start_resolved,
        end_resolved=end_resolved,
    )


def list_commits(
    repo: str | Path,
    rev_range: RevisionRange,
    *,
    include_merges: bool = False,
    max_commits: Optional[int] = None,
) -> list[Commit]:
    fmt = (
        f"%H{FIELD_SEP}%h{FIELD_SEP}%an{FIELD_SEP}%ae"
        f"{FIELD_SEP}%ad{FIELD_SEP}%s{FIELD_SEP}%b{RECORD_SEP}"
    )
    args = ["log", f"--format={fmt}", "--date=short"]
    if not include_merges:
        args.append("--no-merges")
    if max_commits is not None:
        args.extend(["-n", str(max_commits)])
    args.append(rev_range.spec)

    output = run_git(repo, *args)
    commits: list[Commit] = []
    for record in output.split(RECORD_SEP):
        record = record.strip("\n")
        if not record.strip():
            continue
        parts = record.split(FIELD_SEP, 6)
        if len(parts) != 7:
            continue
        sha, short_sha, author_name, author_email, date, subject, body = parts
        body = body.strip("\n")
        commits.append(
            Commit(
                sha=sha,
                short_sha=short_sha,
                author_name=author_name,
                author_email=author_email,
                date=date,
                subject=subject,
                body=body,
                pr_number=extract_pr_number(subject, body),
            )
        )
    return commits


def github_origin(repo: str | Path, remote: str = "origin") -> Optional[tuple[str, str]]:
    """Return (owner, name) if the given remote points at GitHub, else None."""
    try:
        url = run_git(repo, "remote", "get-url", remote).strip()
    except GitError:
        return None
    return parse_github_remote(url)


def parse_github_remote(url: str) -> Optional[tuple[str, str]]:
    cleaned = url.strip().rstrip("/")
    # git@github.com:owner/repo.git
    match = re.match(
        r"(?:git@github\.com:|ssh://git@github\.com/|https://(?:www\.)?github\.com/|git://github\.com/)([^/]+)/([^/]+?)$",
        cleaned,
        re.IGNORECASE,
    )
    if not match:
        return None
    owner, name = match.group(1), match.group(2)
    if name.endswith(".git"):
        name = name[:-4]
    if owner and name:
        return owner, name
    return None
