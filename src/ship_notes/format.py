"""Render release notes as markdown, plain text, or JSON."""

from __future__ import annotations

import json

from ship_notes.models import ChangeItem, ReleaseNotes, SECTION_ORDER


def render(notes: ReleaseNotes, fmt: str = "markdown") -> str:
    if fmt == "json":
        return render_json(notes)
    if fmt == "plain":
        return render_plain(notes)
    if fmt == "markdown":
        return render_markdown(notes)
    raise ValueError(f"Unknown format: {fmt}")


def _item_suffix(item: ChangeItem) -> str:
    bits: list[str] = []
    if item.pr_number is not None:
        bits.append(f"#{item.pr_number}")
    # Only append an author when it looks like a GitHub login, not a git
    # display name such as "Ada Lovelace".
    handle = (item.author or "").lstrip("@").strip()
    if item.pr_number is not None and handle and " " not in handle:
        bits.append(f"@{handle}")
    if not bits:
        return ""
    return f" ({', '.join(bits)})"


def render_markdown(notes: ReleaseNotes) -> str:
    lines = [f"# {notes.title}", ""]
    lines.append(_range_line(notes, markdown=True))
    lines.append("")

    if notes.highlights:
        lines.append("## Highlights")
        lines.append("")
        for item in notes.highlights:
            lines.append(f"- {item.summary}{_item_suffix(item)}")
        lines.append("")

    for key, title in SECTION_ORDER:
        items = notes.sections.get(key) or []
        if not items:
            continue
        lines.append(f"## {title}")
        lines.append("")
        for item in items:
            lines.append(f"- {item.summary}{_item_suffix(item)}")
        lines.append("")

    if not notes.highlights and not any(notes.sections.values()):
        lines.append("No changes in this range.")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_plain(notes: ReleaseNotes) -> str:
    lines = [notes.title, ""]
    lines.append(_range_line(notes, markdown=False))
    lines.append("")

    if notes.highlights:
        lines.append("Highlights")
        lines.append("----------")
        for item in notes.highlights:
            lines.append(f"* {item.summary}{_item_suffix(item)}")
        lines.append("")

    for key, title in SECTION_ORDER:
        items = notes.sections.get(key) or []
        if not items:
            continue
        lines.append(title)
        lines.append("-" * len(title))
        for item in items:
            lines.append(f"* {item.summary}{_item_suffix(item)}")
        lines.append("")

    if not notes.highlights and not any(notes.sections.values()):
        lines.append("No changes in this range.")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _range_line(notes: ReleaseNotes, *, markdown: bool) -> str:
    counts = f"{notes.commit_count} commit" + ("s" if notes.commit_count != 1 else "")
    if notes.pr_count:
        counts += f", {notes.pr_count} pull request" + ("s" if notes.pr_count != 1 else "")
    label = "Compare" if markdown else "Range"
    return f"{label}: {notes.rev_range.spec} ({counts})"


def render_json(notes: ReleaseNotes) -> str:
    def item_dict(item: ChangeItem) -> dict:
        return {
            "summary": item.summary,
            "category": item.category,
            "sha": item.sha,
            "short_sha": item.short_sha,
            "pr_number": item.pr_number,
            "pr_url": item.pr_url or None,
            "author": item.author or None,
            "breaking": item.breaking,
        }

    payload = {
        "title": notes.title,
        "range": {
            "spec": notes.rev_range.spec,
            "from": notes.rev_range.start,
            "to": notes.rev_range.end,
        },
        "stats": {
            "commits": notes.commit_count,
            "pull_requests": notes.pr_count,
        },
        "highlights": [item_dict(item) for item in notes.highlights],
        "sections": [
            {
                "key": key,
                "title": title,
                "items": [item_dict(item) for item in (notes.sections.get(key) or [])],
            }
            for key, title in SECTION_ORDER
            if notes.sections.get(key)
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
