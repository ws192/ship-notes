from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "SKILL.md"


def test_skill_frontmatter_is_valid():
    text = SKILL.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    parts = text.split("---", 2)
    assert len(parts) >= 3
    import re

    fm = parts[1]
    name = re.search(r"^name:\s*(\S+)", fm, re.M)
    desc = re.search(r"^description:\s*(.+)$", fm, re.M)
    assert name and name.group(1) == "ship-notes"
    assert ROOT.name == "ship-notes"
    assert desc and 1 <= len(desc.group(1).strip().strip("\"'")) <= 1024
    assert "license: MIT" in fm
    body = parts[2]
    assert "ship-notes --repo" in body
    assert (ROOT / "references" / "style.md").is_file()
