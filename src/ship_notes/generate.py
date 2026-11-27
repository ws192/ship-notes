"""Build release notes from a repository."""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path
from typing import Optional

from ship_notes.classify import classify_subject
from ship_notes.gitutil import (
    GitError,
    github_origin,
    is_git_repo,
    list_commits,
    parse_range_spec,
)
from ship_notes.github import fetch_pull_requests, gh_available
from ship_notes.models import ChangeItem, Commit, PullRequest, ReleaseNotes, RevisionRange


def generate_notes(
    repo: str | Path,
    *,
    range_arg: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
    title: Optional[str] = None,
    version: Optional[str] = None,
    include_merges: bool = False,
    max_commits: Optional[int] = None,
    use_github: Optional[bool] = None,
    highlights: int = 5,
    warn: Optional[callable] = None,
    fetch_prs=None,
) -> ReleaseNotes:
    repo = Path(repo)
    if not repo.exists():
        raise GitError(f"Repository path does not exist: {repo}")
    if not is_git_repo(repo):
        raise GitError(f"Not a git repository: {repo}")

    rev_range = parse_range_spec(repo, range_arg=range_arg, start=start, end=end)
    commits = list_commits(
        repo,
        rev_range,
        include_merges=include_merges,
        max_commits=max_commits,
    )

    prs, pr_count = _load_pull_requests(
        repo,
        commits,
        use_github=use_github,
        warn=warn,
        fetch_prs=fetch_prs,
    )

    items = _group_changes(commits, prs)
    sections: dict[str, list[ChangeItem]] = defaultdict(list)
    for item in items:
        sections[item.category].append(item)

    highlight_items = select_highlights(items, limit=highlights)
    heading = _title(title=title, version=version, rev_range=rev_range)

    return ReleaseNotes(
        title=heading,
        rev_range=rev_range,
        highlights=highlight_items,
        sections=dict(sections),
        commit_count=len(commits),
        pr_count=pr_count,
    )


def _minor_fix(item: ChangeItem) -> bool:
    summary = item.summary.lower()
    return "typo" in summary or summary.startswith("lint")


def select_highlights(items: list[ChangeItem], limit: int = 5) -> list[ChangeItem]:
    if limit <= 0 or not items:
        return []
    picked: list[ChangeItem] = []

    def take(predicate) -> None:
        for item in items:
            if len(picked) >= limit:
                return
            if item in picked:
                continue
            if predicate(item):
                picked.append(item)

    take(lambda item: item.breaking or item.category == "breaking")
    take(lambda item: item.category == "features")
    take(lambda item: item.category == "fixes" and item.pr_number is not None and not _minor_fix(item))
    take(lambda item: item.category == "fixes" and not _minor_fix(item))
    take(lambda item: item.category == "performance")
    return picked


def _title(*, title: Optional[str], version: Optional[str], rev_range: RevisionRange) -> str:
    if title:
        return title
    if version:
        return version
    # If the range ends at a tag-like ref, use that as the heading.
    end = rev_range.end
    if end and end not in {"HEAD", "head"} and not _looks_like_sha(end):
        return end
    return "Release notes"


def _looks_like_sha(value: str) -> bool:
    return len(value) >= 7 and all(c in "0123456789abcdefABCDEF" for c in value)


def _group_changes(
    commits: list[Commit],
    prs: dict[int, PullRequest],
) -> list[ChangeItem]:
    """One item per pull request (when known) plus leftover commits."""
    seen_prs: set[int] = set()
    items: list[ChangeItem] = []

    for commit in commits:
        number = commit.pr_number
        if number is not None:
            if number in seen_prs:
                continue
            seen_prs.add(number)
            items.append(_item_from_pr_or_commit(commit, prs.get(number)))
            continue
        items.append(_item_from_commit(commit))
    return items


def _item_from_commit(commit: Commit) -> ChangeItem:
    category, breaking, summary = classify_subject(commit.subject, commit.body)
    return ChangeItem(
        summary=summary,
        category=category,
        sha=commit.sha,
        short_sha=commit.short_sha,
        pr_number=commit.pr_number,
        author=commit.author_name,
        breaking=breaking,
    )


def _item_from_pr_or_commit(commit: Commit, pr: Optional[PullRequest]) -> ChangeItem:
    if pr is None:
        item = _item_from_commit(commit)
        item.pr_number = commit.pr_number
        return item

    source_title = pr.title or commit.subject
    source_body = "\n".join(part for part in (pr.body, commit.body) if part)
    category, breaking, summary = classify_subject(source_title, source_body)
    # PR labels can nudge classification when the title is informal.
    labels = {label.lower() for label in pr.labels}
    if "breaking-change" in labels or "breaking change" in labels:
        category, breaking = "breaking", True
    elif category == "other":
        if "bug" in labels or "bugfix" in labels:
            category = "fixes"
        elif "enhancement" in labels or "feature" in labels:
            category = "features"
        elif "documentation" in labels or "docs" in labels:
            category = "docs"
    return ChangeItem(
        summary=summary,
        category=category,
        sha=commit.sha,
        short_sha=commit.short_sha,
        pr_number=pr.number,
        pr_url=pr.url,
        author=pr.author or commit.author_name,
        breaking=breaking,
    )


def _load_pull_requests(
    repo: Path,
    commits: list[Commit],
    *,
    use_github: Optional[bool],
    warn: Optional[callable],
    fetch_prs,
) -> tuple[dict[int, PullRequest], int]:
    numbers = [c.pr_number for c in commits if c.pr_number is not None]
    unique = sorted(set(numbers))
    if not unique:
        return {}, 0

    # Injected fetchers are for tests and custom front-ends; they should run
    # even when the repo has no GitHub remote.
    if fetch_prs is not None:
        owner, name = github_origin(repo) or ("local", Path(repo).name)
        try:
            return fetch_prs(owner, name, unique), len(unique)
        except Exception as exc:  # noqa: BLE001 — PR lookup must never fail the run
            _warn(warn, f"Skipping GitHub lookup: {exc}")
            return {}, len(unique)

    should = use_github
    if should is None:
        should = gh_available() and github_origin(repo) is not None

    if not should:
        return {}, len(unique)

    origin = github_origin(repo)
    if origin is None:
        _warn(warn, "Skipping GitHub lookup: origin is not a GitHub remote.")
        return {}, len(unique)

    owner, name = origin
    try:
        prs = fetch_pull_requests(owner, name, unique)
    except Exception as exc:  # noqa: BLE001 — PR lookup must never fail the run
        _warn(warn, f"Skipping GitHub lookup: {exc}")
        return {}, len(unique)
    return prs, len(unique)


def _warn(warn: Optional[callable], message: str) -> None:
    if warn is not None:
        warn(message)
    else:
        print(message, file=sys.stderr)
