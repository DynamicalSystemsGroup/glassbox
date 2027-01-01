"""Role-file rules of S0/WP3 R4 and R5, written before the role files change (S0/WP3-U2).

R4: the roles that hold a shell tool and write files state, in their own body, the uv invocation, that no bare
`python`, `python3` or `pip` is run, that a file is changed with the Edit or Write tool and not by a shell
substitution or heredoc, and that a check is reported by its exit status. The pm.md states the first two. The text is
the same wherever it appears. The ACE also asked that builders and the reviewer state: kill only by a pid you started,
never pkill, killall or -f patterns.

R5: every role file's front matter has `name` equal to its file name, a `model` and a `tools` line; pm.md's known
shape (no `tools` line) is the one stated exception.

ONE table, REQUIRED, maps a role file to the phrases its body must carry (matched case-insensitively, whitespace
folded). Where the rows come from:

* From the scope (R4 and the ACE's request), fixed now: the uv invocation line, the bare python3/pip ban, the
  Edit or Write rule (`edit or write tool`, `heredoc`), the exit-status line, and the pid-kill rule.
* Awaiting the ACE's call on D1's change table: the exact wording. The phrases below are the scope's key words. When
  the call fixes different words, the PM or U3 edits this table (and only this table) to the approved words. The
  exit-status rows are dropped for all files only if U1 finds the records do not support finding (f).

An empty table, a missing file, or a file with no phrases fails loudly rather than passing by having nothing to check.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
AGENTS = ROOT / ".claude" / "agents"

INVOCATION = "UV_PYTHON_PREFERENCE=only-managed uv run"
KILL = "kill only by a pid you started"

_UV = [INVOCATION, "python3", "pip"]
_BUILDER = _UV + [
    "edit or write tool",
    "heredoc",
    "exit status",
    KILL,
    "pkill",
    "killall",
]

# role file -> phrases its body must carry. See the module docstring for which rows are fixed and which await the call.
REQUIRED = {
    "python-developer.md": _BUILDER,
    "test-engineer.md": _BUILDER,
    "build-engineer.md": _BUILDER,
    "pm.md": _UV,  # the PM's own shell: the first two only
    "reviewer.md": [KILL, "pkill", "killall"],
}

# Phrases whose carrying line must be identical in every file that has it ("a change is made once and copied verbatim").
VERBATIM = [INVOCATION, KILL]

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
    """One message per phrase whose carrying line differs between files."""
    problems = []
    for phrase in phrases:
        seen = {}
        for name in sorted(table):
            path = directory / name
            if not path.is_file():
                continue
            _, body = split_role_file(path.read_text(encoding="utf-8"))
            for line in body.splitlines():
                if fold(phrase) in fold(line):
                    seen.setdefault(line.strip(), []).append(name)
                    break
        if not seen:
            problems.append(f"{phrase!r} is carried by no file, so nothing is verbatim")
        if len(seen) > 1:
            problems.append(f"{phrase!r} is not verbatim across files: {seen}")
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
    problems = check_phrases(tmp_path, {"planted.md": [INVOCATION, KILL]})
    assert len(problems) == 2
    assert all(p.startswith("planted.md:") for p in problems)


def test_clean_twin_carries_the_rules(tmp_path):
    _write(tmp_path, "clean.md", f"Run {INVOCATION} ...\n{KILL}; never pkill.")
    assert check_phrases(tmp_path, {"clean.md": [INVOCATION, KILL, "pkill"]}) == []


def test_phrase_in_front_matter_only_does_not_count(tmp_path):
    (tmp_path / "fm.md").write_text(
        f"---\nname: fm\ndescription: {KILL}\n---\n\nbody\n", encoding="utf-8"
    )
    assert check_phrases(tmp_path, {"fm.md": [KILL]})


def test_missing_role_file_is_named(tmp_path):
    assert check_phrases(tmp_path, {"gone.md": ["x"]}) == ["gone.md: role file missing"]


def test_drifted_line_is_caught(tmp_path):
    _write(tmp_path, "a.md", f"Use {INVOCATION} always.")
    _write(tmp_path, "b.md", f"Use {INVOCATION} sometimes.")
    table = {"a.md": [INVOCATION], "b.md": [INVOCATION]}
    assert check_verbatim(tmp_path, table, [INVOCATION])


def test_same_line_is_verbatim(tmp_path):
    _write(tmp_path, "a.md", f"Use {INVOCATION} always.")
    _write(tmp_path, "b.md", f"Use {INVOCATION} always.")
    table = {"a.md": [INVOCATION], "b.md": [INVOCATION]}
    assert check_verbatim(tmp_path, table, [INVOCATION]) == []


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
