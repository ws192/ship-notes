from ship_notes.classify import classify_subject, extract_pr_number, is_breaking


def test_conventional_feature():
    category, breaking, summary = classify_subject("feat: add login form")
    assert category == "features"
    assert breaking is False
    assert summary == "Add login form"


def test_conventional_scope_and_bang():
    category, breaking, summary = classify_subject("feat(api)!: rename /users to /accounts")
    assert category == "breaking"
    assert breaking is True
    assert summary == "Rename /users to /accounts"


def test_breaking_change_in_body():
    category, breaking, summary = classify_subject(
        "feat: ship webhooks",
        "Some detail.\n\nBREAKING CHANGE: webhook signatures are now required.",
    )
    assert category == "breaking"
    assert breaking is True
    assert summary == "Ship webhooks"


def test_fix_docs_perf_and_chore():
    assert classify_subject("fix: handle empty password")[0] == "fixes"
    assert classify_subject("docs: mention login in the README")[0] == "docs"
    assert classify_subject("perf: cache session tokens")[0] == "performance"
    assert classify_subject("chore: bump dev tools")[0] == "other"
    assert classify_subject("ci: run tests on 3.12")[0] == "build"
    assert classify_subject("test: cover logout path")[0] == "tests"
    assert classify_subject("refactor: extract session helpers")[0] == "refactor"


def test_heuristic_messages():
    assert classify_subject("Add forgotten logout button")[0] == "features"
    assert classify_subject("Fixed crash on logout")[0] == "fixes"
    assert classify_subject("Speed up image thumbnails")[0] == "performance"
    assert classify_subject("Bump pytest to 8.0")[0] == "other"


def test_clean_subject_strips_pr_and_period():
    _, _, summary = classify_subject("fix: typo in error message. (#42)")
    assert summary == "Typo in error message"


def test_extract_pr_number_from_subject_and_merge():
    assert extract_pr_number("Fixed crash on logout (#42)") == 42
    assert extract_pr_number("Merge pull request #7 from alice/logout") == 7
    assert extract_pr_number("feat: add login form") is None
    assert extract_pr_number("fiddle", "Merge pull request #9 from bob/topic") == 9


def test_is_breaking_body_variants():
    assert is_breaking("feat: x", "BREAKING-CHANGE: gone")
    assert not is_breaking("feat: x", "nothing unusual")
