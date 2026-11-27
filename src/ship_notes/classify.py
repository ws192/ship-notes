"""Classify commits and clean subjects for changelog entries."""

from __future__ import annotations

import re
from typing import Optional

from ship_notes.models import Commit

CONVENTIONAL_RE = re.compile(
    r"^(?P<type>feat|fix|docs|doc|perf|refactor|style|test|tests|build|ci|"
    r"chore|revert|breaking|enhancement)"
    r"(?:\((?P<scope>[^)]+)\))?(?P<bang>!)?:\s*(?P<subject>.+)$",
    re.IGNORECASE,
)

BREAKING_BODY_RE = re.compile(r"^BREAKING[- ]CHANGE:", re.MULTILINE | re.IGNORECASE)

PR_IN_SUBJECT_RE = re.compile(
    r"""
    (?:
        \( \# (?P<paren>\d+) \)
        | Merge\ pull\ request\ \# (?P<merge>\d+) \b
        | See\ merge\ request\ [^\s]+! (?P<gitlab>\d+)
    )
    \s*$
    """,
    re.IGNORECASE | re.VERBOSE,
)

PR_ANYWHERE_RE = re.compile(
    r"(?:Merge pull request #(\d+)\b|\(#(\d+)\))",
    re.IGNORECASE,
)

TYPE_TO_CATEGORY = {
    "feat": "features",
    "enhancement": "features",
    "fix": "fixes",
    "docs": "docs",
    "doc": "docs",
    "perf": "performance",
    "refactor": "refactor",
    "style": "other",
    "test": "tests",
    "tests": "tests",
    "build": "build",
    "ci": "build",
    "chore": "other",
    "revert": "other",
    "breaking": "breaking",
}

# Longer / more specific phrases first.
_HEURISTICS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(breaking change|breaking:?)\b"), "breaking"),
    (re.compile(r"\b(unit tests?|coverage|snapshot tests?)\b"), "tests"),
    (re.compile(r"\b(changelog|readme|docs?|documentation)\b"), "docs"),
    (re.compile(r"\b(github actions|workflow|ci\b|cd\b)\b"), "build"),
    (re.compile(r"\b(dependenc(?:y|ies)|deps|bump|chore)\b"), "other"),
    (re.compile(r"\b(refactor|clean\s*up|cleanup|rename)\b"), "refactor"),
    (re.compile(r"\b(perf|performance|optimiz|speed up|faster)\b"), "performance"),
    (re.compile(r"\b(fix|fixes|fixed|bugfix|hotfix|bug|patch|regression|workaround)\b"), "fixes"),
    (re.compile(r"\b(add|added|adds|implement|introduced?|support|feat|feature)\b"), "features"),
]


def extract_pr_number(subject: str, body: str = "") -> Optional[int]:
    match = PR_IN_SUBJECT_RE.search(subject.strip())
    if match:
        for key in ("paren", "merge", "gitlab"):
            value = match.group(key)
            if value:
                return int(value)
    combined = f"{subject}\n{body}"
    match = PR_ANYWHERE_RE.search(combined)
    if match:
        return int(next(g for g in match.groups() if g))
    return None


def is_breaking(subject: str, body: str, conventional_bang: bool = False) -> bool:
    if conventional_bang:
        return True
    if BREAKING_BODY_RE.search(body or ""):
        return True
    if re.match(r"^breaking(?:\([^)]+\))?:", subject.strip(), re.IGNORECASE):
        return True
    return False


def classify_subject(subject: str, body: str = "") -> tuple[str, bool, str]:
    """Return (category, breaking, cleaned_subject)."""
    stripped = subject.strip()
    # Drop a trailing (#123) so classification sees the real title.
    without_pr = PR_IN_SUBJECT_RE.sub("", stripped).strip()

    match = CONVENTIONAL_RE.match(without_pr)
    if match:
        commit_type = match.group("type").lower()
        category = TYPE_TO_CATEGORY.get(commit_type, "other")
        bang = bool(match.group("bang"))
        breaking = is_breaking(stripped, body, conventional_bang=bang)
        if breaking:
            category = "breaking"
        cleaned = _clean_phrase(match.group("subject"))
        return category, breaking, cleaned

    breaking = is_breaking(stripped, body)
    category = "breaking" if breaking else _heuristic_category(without_pr)
    return category, breaking, _clean_phrase(without_pr)


def _heuristic_category(subject: str) -> str:
    lowered = subject.lower()
    for pattern, category in _HEURISTICS:
        if pattern.search(lowered):
            return category
    return "other"


def _clean_phrase(phrase: str) -> str:
    text = phrase.strip()
    text = PR_IN_SUBJECT_RE.sub("", text).strip()
    text = text.rstrip(".").strip()
    if not text:
        return phrase.strip()
    # Keep existing leading capitals or acronyms as-is; otherwise capitalize.
    if text[0].islower():
        text = text[0].upper() + text[1:]
    return text


def classify_commit(commit: Commit) -> tuple[str, bool, str]:
    return classify_subject(commit.subject, commit.body)
