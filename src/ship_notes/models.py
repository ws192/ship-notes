from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


SECTION_ORDER = (
    ("breaking", "Breaking changes"),
    ("features", "Features"),
    ("fixes", "Fixes"),
    ("performance", "Performance"),
    ("docs", "Documentation"),
    ("refactor", "Refactors"),
    ("tests", "Tests"),
    ("build", "Build and CI"),
    ("other", "Other"),
)

SECTION_TITLES = dict(SECTION_ORDER)


@dataclass
class PullRequest:
    number: int
    title: str
    body: str = ""
    author: str = ""
    url: str = ""
    labels: list[str] = field(default_factory=list)


@dataclass
class Commit:
    sha: str
    short_sha: str
    author_name: str
    author_email: str
    date: str
    subject: str
    body: str = ""
    pr_number: Optional[int] = None


@dataclass
class ChangeItem:
    summary: str
    category: str
    sha: Optional[str] = None
    short_sha: Optional[str] = None
    pr_number: Optional[int] = None
    pr_url: str = ""
    author: str = ""
    breaking: bool = False


@dataclass
class RevisionRange:
    spec: str
    start: Optional[str]
    end: str
    start_resolved: Optional[str] = None
    end_resolved: Optional[str] = None


@dataclass
class ReleaseNotes:
    title: str
    rev_range: RevisionRange
    highlights: list[ChangeItem]
    sections: dict[str, list[ChangeItem]]
    commit_count: int
    pr_count: int
