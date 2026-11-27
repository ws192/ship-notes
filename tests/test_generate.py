from ship_notes.format import render
from ship_notes.generate import generate_notes, select_highlights
from ship_notes.models import ChangeItem, PullRequest


def test_groups_sample_history(sample_history):
    notes = generate_notes(
        sample_history,
        start="v0.1.0",
        end="v0.2.0",
        use_github=False,
        version="0.2.0",
    )
    assert notes.title == "0.2.0"
    assert notes.rev_range.spec == "v0.1.0..v0.2.0"
    assert notes.commit_count == 7
    assert notes.pr_count == 1  # (#42) still counted even without a lookup

    by_cat = {key: [i.summary for i in items] for key, items in notes.sections.items()}
    assert any("Rename /users" in s for s in by_cat.get("breaking", []))
    assert "Cache session tokens" in by_cat.get("performance", [])
    assert "Add forgotten logout button" in by_cat.get("features", [])
    assert "Typo in error message" in by_cat.get("fixes", [])
    assert "Fixed crash on logout" in by_cat.get("fixes", []) or "Crash on logout" in str(
        by_cat.get("fixes", [])
    )
    assert "Cover logout path" in by_cat.get("tests", [])
    assert "Bump dev tools" in by_cat.get("other", [])

    text = render(notes, "markdown")
    assert "## Breaking changes" in text
    assert "## Highlights" in text
    # Highlights should surface the breaking change first.
    assert notes.highlights[0].category == "breaking"


def test_default_range_is_latest_tag(sample_history):
    notes = generate_notes(sample_history, use_github=False)
    assert notes.rev_range.spec == "v0.2.0..HEAD"
    assert notes.commit_count == 1
    assert notes.title == "Release notes"


def test_title_from_end_tag(sample_history):
    notes = generate_notes(
        sample_history, start="v0.1.0", end="v0.2.0", use_github=False
    )
    assert notes.title == "v0.2.0"


def test_empty_range(sample_history):
    notes = generate_notes(
        sample_history, start="v0.2.0", end="v0.2.0", use_github=False
    )
    assert notes.commit_count == 0
    assert render(notes, "markdown").count("No changes in this range.") == 1


def test_select_highlights_prefers_breaking_then_features():
    items = [
        ChangeItem("Chore", "other"),
        ChangeItem("A fix", "fixes"),
        ChangeItem("New API", "features"),
        ChangeItem("Rename", "breaking", breaking=True),
        ChangeItem("Another feature", "features"),
    ]
    picked = select_highlights(items, limit=3)
    assert [i.summary for i in picked] == ["Rename", "New API", "Another feature"]


def test_pull_requests_are_deduped_and_prefer_pr_title(sample_history):
    # Second commit in range also claims #42 so grouping can collapse them.
    from conftest import write_and_commit, run_git

    run_git(sample_history, "checkout", "-B", "topic")  # stay on main; just add commits
    write_and_commit(sample_history, "follow-up typo on the crash fix (#42)")

    def fake_fetch(owner, name, numbers):
        assert numbers
        return {
            42: PullRequest(
                number=42,
                title="fix: prevent crash on logout",
                body="",
                author="linus",
                url="https://github.com/example/app/pull/42",
            )
        }

    notes = generate_notes(
        sample_history,
        start="v0.1.0",
        end="HEAD",
        use_github=True,
        fetch_prs=fake_fetch,
    )
    crash_items = [
        item
        for items in notes.sections.values()
        for item in items
        if item.pr_number == 42
    ]
    assert len(crash_items) == 1
    assert crash_items[0].summary == "Prevent crash on logout"
    assert crash_items[0].author == "linus"


def test_highlights_skip_typo_fixes():
    items = [
        ChangeItem("Typo in error message", "fixes"),
        ChangeItem("Prevent crash on logout", "fixes", pr_number=42),
        ChangeItem("Add login form", "features"),
    ]
    picked = select_highlights(items, limit=5)
    assert [i.summary for i in picked] == ["Add login form", "Prevent crash on logout"]
