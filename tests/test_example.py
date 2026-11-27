from pathlib import Path

from conftest import build_sample_history
from ship_notes.format import render
from ship_notes.generate import generate_notes

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sample-release-notes.md"


def test_checked_in_example_matches_fixture(repo):
    history = build_sample_history(repo)
    notes = generate_notes(
        history,
        start="v0.1.0",
        end="v0.2.0",
        use_github=False,
        version="0.2.0",
    )
    assert EXAMPLE.read_text(encoding="utf-8") == render(notes, "markdown")
