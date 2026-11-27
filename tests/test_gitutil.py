import pytest

from ship_notes.gitutil import (
    GitError,
    latest_tag,
    list_commits,
    parse_github_remote,
    parse_range_spec,
)


def test_latest_tag_and_default_range(sample_history):
    assert latest_tag(sample_history) == "v0.2.0"
    rev = parse_range_spec(sample_history)
    assert rev.start == "v0.2.0"
    assert rev.end == "HEAD"
    assert rev.spec == "v0.2.0..HEAD"
    commits = list_commits(sample_history, rev)
    assert len(commits) == 1
    assert commits[0].subject == "docs: add a troubleshooting note"


def test_single_ref_means_from_that_ref_to_head(sample_history):
    rev = parse_range_spec(sample_history, range_arg="v0.1.0")
    assert rev.spec == "v0.1.0..HEAD"
    subjects = [c.subject.split("\n", 1)[0] for c in list_commits(sample_history, rev)]
    assert "feat: add login form" not in subjects
    assert any(s.startswith("feat(api)!") for s in subjects)
    assert "docs: add a troubleshooting note" in subjects


def test_explicit_from_to(sample_history):
    rev = parse_range_spec(sample_history, start="v0.1.0", end="v0.2.0")
    assert rev.spec == "v0.1.0..v0.2.0"
    commits = list_commits(sample_history, rev)
    subjects = [c.subject.split("\n", 1)[0] for c in commits]
    assert any("rename /users" in s for s in subjects)
    assert "docs: add a troubleshooting note" not in subjects
    assert "feat: add login form" not in subjects


def test_full_history_when_no_tags(repo):
    from conftest import write_and_commit

    write_and_commit(repo, "first")
    write_and_commit(repo, "second")
    rev = parse_range_spec(repo)
    assert rev.start is None
    assert rev.spec == "HEAD"
    assert len(list_commits(repo, rev)) == 2


def test_unknown_ref_raises(sample_history):
    with pytest.raises(GitError):
        parse_range_spec(sample_history, range_arg="v9.9.9")


def test_range_and_from_conflict(sample_history):
    with pytest.raises(GitError, match="not both"):
        parse_range_spec(sample_history, range_arg="v0.1.0", start="v0.1.0")


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://github.com/ws192/ship-notes.git", ("ws192", "ship-notes")),
        ("https://github.com/ws192/ship-notes", ("ws192", "ship-notes")),
        ("git@github.com:ws192/ship-notes.git", ("ws192", "ship-notes")),
        ("ssh://git@github.com/ws192/ship-notes.git", ("ws192", "ship-notes")),
        ("https://gitlab.com/ws192/ship-notes.git", None),
        ("https://example.com/repo.git", None),
    ],
)
def test_parse_github_remote(url, expected):
    assert parse_github_remote(url) == expected
