"""Role files open with the read-section-6 line (S0/records; the ACE's call for WP1a R4).

The first non-blank line of each role file's body, after the frontmatter, is the sentence below. A planted role file
that lacks it fails with a message naming the file; its clean twin passes.
"""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
AGENTS = ROOT / ".claude" / "agents"
LINE = "Before acting, read org/PROTOCOL.md section 6 (every agent)."


def first_body_line(text):
    """The first non-blank line after the closing `---` of the frontmatter, or None."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return None
    try:
        close = lines.index("---", 1)
    except ValueError:
        return None
    for line in lines[close + 1 :]:
        if line.strip():
            return line
    return None


def check_dir(directory):
    """One message per role file in `directory` whose body does not open with LINE."""
    problems = []
    for path in sorted(directory.glob("*.md")):
        got = first_body_line(path.read_text(encoding="utf-8"))
        if got != LINE:
            problems.append(
                f"{path.name}: first body line is {got!r}, expected {LINE!r}"
            )
    return problems


def test_at_least_24_role_files():
    assert len(list(AGENTS.glob("*.md"))) >= 24


@pytest.mark.parametrize("path", sorted(AGENTS.glob("*.md")), ids=lambda p: p.name)
def test_role_file_opens_with_the_line(path):
    got = first_body_line(path.read_text(encoding="utf-8"))
    assert got == LINE, f"{path.name}: first body line is {got!r}, expected {LINE!r}"


def test_planted_role_file_is_named(tmp_path):
    (tmp_path / "planted.md").write_text(
        "---\nname: planted\n---\n\n**Expertise:** none.\n", encoding="utf-8"
    )
    problems = check_dir(tmp_path)
    assert len(problems) == 1
    assert problems[0].startswith("planted.md:")


def test_planted_line_not_first_is_caught(tmp_path):
    (tmp_path / "late.md").write_text(
        f"---\nname: late\n---\n\nSomething else.\n\n{LINE}\n", encoding="utf-8"
    )
    assert [p.split(":")[0] for p in check_dir(tmp_path)] == ["late.md"]


def test_clean_twin_passes(tmp_path):
    (tmp_path / "clean.md").write_text(
        f"---\nname: clean\n---\n\n{LINE}\n\n**Expertise:** none.\n", encoding="utf-8"
    )
    assert check_dir(tmp_path) == []
