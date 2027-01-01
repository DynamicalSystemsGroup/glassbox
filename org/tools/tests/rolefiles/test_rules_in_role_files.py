"""Role-file rules of S0/WP3 R4 and R5, written before the role files change (S0/WP3-U2).

R4 (revised scope, with the ACE's call on rows C1 to C9 of D1 section 5, word for word):

* Block B, two lines, in python-developer, test-engineer, build-engineer and pm: the uv invocation line (never bare
  `python`, `python3` or `pip`) and the Edit or Write line (never a shell substitution or heredoc script).
* reviewer.md carries Block B's first line only (the uv line), not the Edit or Write line.
* Block K, one line, in python-developer, test-engineer, build-engineer and reviewer: kill only by a pid you started,
  never `pkill`, `killall` or a `-f` pattern.
* The exit-status line is left out: finding F12 is not found in the records, so the scope says it is left out.

R5: every role file's front matter has `name` equal to its file name, a `model` and a `tools` line; pm.md's known
shape (no `tools` line) is the one stated exception.

ONE table, REQUIRED, maps a role file to the phrases its body must carry (matched case-insensitively, whitespace
folded). Every row is the approved text; no row awaits the call. A line carried by several files must be identical in
each (`VERBATIM`).

An empty table, a missing file, or a file with no phrases fails loudly rather than passing by having nothing to check.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
AGENTS = ROOT / ".claude" / "agents"

B_UV = (
    "Run Python only as `UV_PYTHON_PREFERENCE=only-managed uv run ...`. "
    "Never run bare `python`, `python3` or `pip`, not even with `--version`."
)
B_EDIT = (
    "Change a file with the agent runtime's Edit or Write tool, "
    "never by a shell substitution or a heredoc script."
)
K = "Kill a process only by a pid you started; never use `pkill`, `killall` or a `-f` pattern."

_BLOCK_B = [B_UV, B_EDIT]
_BUILDER = _BLOCK_B + [K]

# role file -> phrases its body must carry (the ACE's approved text, D1 section 5 rows C1 to C9).
REQUIRED = {
    "python-developer.md": _BUILDER,
    "test-engineer.md": _BUILDER,
    "build-engineer.md": _BUILDER,
    "pm.md": _BLOCK_B,
    "reviewer.md": [
        B_UV,
        K,
    ],  # block B's first line only, and block K; no Edit or Write line
}

# Phrases whose carrying line must be identical in every file that has it ("a change is made once and copied verbatim").
VERBATIM = [B_UV, B_EDIT, K]

# Phrases a file must NOT carry (the reviewer holds no Edit or Write tool; the exit-status line is left out).
FORBIDDEN = {"reviewer.md": [B_EDIT]}

FRONT_KEYS = ("name", "model", "tools")
FRONT_EXCEPTIONS = {"pm.md": {"tools"}}  # pm.md's known shape: no tools line


def split_role_file(text):
    """(front matter lines, body text) or (None, text) when there is no front matter."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return None, text
    try:
        close = lines.index("---", 1)
    except ValueError:
        return None, text
    return lines[1:close], "\n".join(lines[close + 1 :])


def fold(text):
    return re.sub(r"\s+", " ", text).lower()


def check_phrases(directory, table):
    """One message per (role file, missing phrase); names the file."""
    problems = []
    for name, phrases in sorted(table.items()):
        path = directory / name
        if not path.is_file():
            problems.append(f"{name}: role file missing")
            continue
        _, body = split_role_file(path.read_text(encoding="utf-8"))
        folded = fold(body)
        for phrase in phrases:
            if fold(phrase) not in folded:
                problems.append(f"{name}: body lacks {phrase!r}")
    return problems


def check_verbatim(directory, table, phrases):
    """One message per file that carries a phrase's opening words but not the whole phrase (drift), and one per
    phrase no file carries. The sentence may share a line with other text (python-developer.md), so the phrase, not
    the line, is compared."""
    problems = []
    for phrase in phrases:
        anchor = fold(phrase)[:24]
        carriers = 0
        for name in sorted(table):
            path = directory / name
            if not path.is_file():
                continue
            _, body = split_role_file(path.read_text(encoding="utf-8"))
            folded = fold(body)
            if anchor in folded:
                carriers += 1
                if fold(phrase) not in folded:
                    problems.append(
                        f"{name}: {phrase!r} has drifted from the shared text"
                    )
        if not carriers:
            problems.append(f"{phrase!r} is carried by no file, so nothing is verbatim")
    return problems


def check_forbidden(directory, forbidden):
    """One message per (role file, phrase) that the file carries but must not."""
    problems = []
    for name, phrases in sorted(forbidden.items()):
        path = directory / name
        if not path.is_file():
            problems.append(f"{name}: role file missing")
            continue
        _, body = split_role_file(path.read_text(encoding="utf-8"))
        for phrase in phrases:
            if fold(phrase) in fold(body):
                problems.append(f"{name}: body must not carry {phrase!r}")
    return problems


def check_front_matter(directory):
    """R5: name equals file name; a model and a tools line (except the stated exceptions)."""
    problems = []
    for path in sorted(directory.glob("*.md")):
        front, _ = split_role_file(path.read_text(encoding="utf-8"))
        if front is None:
            problems.append(f"{path.name}: no front matter")
            continue
        fields = {}
        for line in front:
            m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
            if m:
                fields[m.group(1)] = m.group(2).strip()
        if fields.get("name") != path.stem:
            problems.append(
                f"{path.name}: name is {fields.get('name')!r}, expected {path.stem!r}"
            )
        for key in ("model", "tools"):
            if key in FRONT_EXCEPTIONS.get(path.name, set()):
                continue
            if not fields.get(key):
                problems.append(f"{path.name}: no {key} line")
    return problems


# --- the table itself ---


def test_table_is_not_empty():
    assert REQUIRED, "REQUIRED is empty: fill it from the ACE's call and the scope"
    for name, phrases in REQUIRED.items():
        assert phrases, f"{name}: no required phrases; an empty row checks nothing"


def test_table_names_exactly_the_five_role_files():
    assert set(REQUIRED) == {
        "python-developer.md",
        "test-engineer.md",
        "build-engineer.md",
        "pm.md",
        "reviewer.md",
    }


# --- R4 on the real files ---


@pytest.mark.parametrize("name", sorted(REQUIRED))
def test_role_file_carries_its_rules(name):
    problems = check_phrases(AGENTS, {name: REQUIRED[name]})
    assert not problems, "\n".join(problems)


def test_shared_lines_are_verbatim():
    assert not check_verbatim(AGENTS, REQUIRED, VERBATIM)


# --- R4 planted twins: the check fails with the file's name; its clean twin passes ---


def _write(directory, name, body):
    (directory / name).write_text(
        f"---\nname: {Path(name).stem}\nmodel: sonnet\ntools: Read\n---\n\n{body}\n",
        encoding="utf-8",
    )


def test_planted_file_without_the_rules_is_named(tmp_path):
    _write(tmp_path, "planted.md", "Nothing about rules.")
    problems = check_phrases(tmp_path, {"planted.md": [B_UV, K]})
    assert len(problems) == 2
    assert all(p.startswith("planted.md:") for p in problems)


def test_clean_twin_carries_the_rules(tmp_path):
    _write(tmp_path, "clean.md", f"{B_UV}\n{K}")
    assert check_phrases(tmp_path, {"clean.md": [B_UV, K]}) == []


def test_phrase_in_front_matter_only_does_not_count(tmp_path):
    (tmp_path / "fm.md").write_text(
        f"---\nname: fm\ndescription: {K}\n---\n\nbody\n", encoding="utf-8"
    )
    assert check_phrases(tmp_path, {"fm.md": [K]})


def test_reviewer_must_not_carry_the_edit_line():
    assert check_forbidden(AGENTS, FORBIDDEN) == []


def test_planted_forbidden_phrase_is_named(tmp_path):
    _write(tmp_path, "reviewer.md", f"{B_UV}\n{B_EDIT}")
    problems = check_forbidden(tmp_path, FORBIDDEN)
    assert len(problems) == 1 and problems[0].startswith("reviewer.md:")


def test_clean_twin_has_no_forbidden_phrase(tmp_path):
    _write(tmp_path, "reviewer.md", B_UV)
    assert check_forbidden(tmp_path, FORBIDDEN) == []


def test_missing_role_file_is_named(tmp_path):
    assert check_phrases(tmp_path, {"gone.md": ["x"]}) == ["gone.md: role file missing"]


def test_drifted_line_is_caught(tmp_path):
    _write(tmp_path, "a.md", B_UV)
    _write(tmp_path, "b.md", B_UV.replace(", not even with `--version`", ""))
    table = {"a.md": [B_UV], "b.md": [B_UV]}
    problems = check_verbatim(tmp_path, table, [B_UV])
    assert len(problems) == 1 and problems[0].startswith("b.md:")


def test_same_line_is_verbatim(tmp_path):
    _write(tmp_path, "a.md", B_UV)
    _write(tmp_path, "b.md", f"Tier 0: {B_UV} Then more text.")
    table = {"a.md": [B_UV], "b.md": [B_UV]}
    assert check_verbatim(tmp_path, table, [B_UV]) == []


# --- R5: front matter shape ---


def test_every_role_file_is_well_formed():
    problems = check_front_matter(AGENTS)
    assert not problems, "\n".join(problems)


def test_planted_file_with_no_name_fails_with_its_name(tmp_path):
    (tmp_path / "half.md").write_text(
        "---\nmodel: sonnet\ntools: Read\n---\n\nbody\n", encoding="utf-8"
    )
    problems = check_front_matter(tmp_path)
    assert problems and problems[0].startswith("half.md:")


def test_planted_file_with_wrong_name_model_or_tools_missing(tmp_path):
    (tmp_path / "a.md").write_text(
        "---\nname: b\nmodel: sonnet\ntools: Read\n---\n\nx\n", encoding="utf-8"
    )
    (tmp_path / "c.md").write_text(
        "---\nname: c\ntools: Read\n---\n\nx\n", encoding="utf-8"
    )
    (tmp_path / "d.md").write_text(
        "---\nname: d\nmodel: sonnet\n---\n\nx\n", encoding="utf-8"
    )
    problems = check_front_matter(tmp_path)
    assert [p.split(":")[0] for p in problems] == ["a.md", "c.md", "d.md"]


def test_pm_shape_is_excepted_and_only_pm(tmp_path):
    (tmp_path / "pm.md").write_text(
        "---\nname: pm\nmodel: sonnet\n---\n\nx\n", encoding="utf-8"
    )
    assert check_front_matter(tmp_path) == []


def test_clean_twin_front_matter_passes(tmp_path):
    _write(tmp_path, "ok.md", "x")
    assert check_front_matter(tmp_path) == []
