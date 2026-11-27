from ship_notes.format import render
from ship_notes.models import ChangeItem, ReleaseNotes, RevisionRange


def _notes(**kwargs) -> ReleaseNotes:
    item = ChangeItem(
        summary="Add login form",
        category="features",
        short_sha="abc1234",
        pr_number=12,
        author="ada",
    )
    fix = ChangeItem(
        summary="Handle empty password",
        category="fixes",
        short_sha="def5678",
        author="ada",
    )
    defaults = dict(
        title="v0.2.0",
        rev_range=RevisionRange(spec="v0.1.0..v0.2.0", start="v0.1.0", end="v0.2.0"),
        highlights=[item],
        sections={"features": [item], "fixes": [fix]},
        commit_count=4,
        pr_count=1,
    )
    defaults.update(kwargs)
    return ReleaseNotes(**defaults)


def test_markdown_has_sections_and_suffixes():
    text = render(_notes(), "markdown")
    assert text.startswith("# v0.2.0\n")
    assert "Compare: v0.1.0..v0.2.0 (4 commits, 1 pull request)" in text
    assert "## Highlights" in text
    assert "- Add login form (#12, @ada)" in text
    assert "## Features" in text
    assert "## Fixes" in text
    assert "- Handle empty password" in text
    assert "def5678" not in text
    assert "Build and CI" not in text  # empty sections omitted


def test_plain_and_json():
    plain = render(_notes(), "plain")
    assert "Highlights" in plain
    assert "* Add login form (#12, @ada)" in plain
    assert "----------" in plain

    data = render(_notes(), "json")
    assert '"title": "v0.2.0"' in data
    assert '"pr_number": 12' in data
    assert '"commits": 4' in data


def test_empty_range_message():
    notes = _notes(highlights=[], sections={}, commit_count=0, pr_count=0)
    assert "No changes in this range." in render(notes, "markdown")
    assert "No changes in this range." in render(notes, "plain")
