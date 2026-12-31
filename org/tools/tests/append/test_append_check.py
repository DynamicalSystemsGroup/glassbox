"""`append` refuses a line that `check` would flag (S0/WP2c R12): only a finding the new line adds blocks it."""

import json

import pytest
from ahelpers import NOW, WORKLOG, WORKLOG_LINE, check, jl, make_tree, put, run

U1 = "S3/WP2-U1"
U2 = "S3/WP2-U2"


def line(event, unit=U1, ts="2027-01-04T10:00:00Z", **kw):
    base = {**WORKLOG_LINE, "unit": unit, "event": event, "ts": ts}
    if event != "planned":
        base["est"] = None
    if event == "done":
        base["realized"] = 3
    return {**base, **kw}


@pytest.fixture
def tree(tmp_path):
    tree = make_tree(tmp_path)
    put(
        tree,
        WORKLOG,
        jl(
            line("planned", ts="2027-01-04T09:00:00Z"),
            line("started", ts="2027-01-04T10:00:00Z"),
        ),
    )
    assert check(tree)[0] == 0, check(tree)
    return tree


def unchanged(tree, text):
    assert (tree / WORKLOG).read_text() == text


def test_dangling_corrects_is_refused_and_writes_nothing(tree):
    text = (tree / WORKLOG).read_text()
    bad = line("started", ts="2027-01-04T11:00:00Z", corrects="2027-01-04T10:30:00Z")
    code, _, err = run(tree, WORKLOG, bad, "S3")
    assert code == 1
    assert "worklog-corrects-dangling" in err
    assert "worklog-illegal-move" in err
    unchanged(tree, text)


def test_illegal_move_is_refused_and_writes_nothing(tree):
    text = (tree / WORKLOG).read_text()
    code, _, err = run(tree, WORKLOG, line("started", ts="2027-01-04T11:00:00Z"), "S3")
    assert code == 1
    assert "worklog-illegal-move" in err
    assert f"{WORKLOG}:3" in err
    unchanged(tree, text)


def test_valid_append_is_accepted_and_adds_exactly_one_line(tree):
    text = (tree / WORKLOG).read_text()
    code, _, err = run(tree, WORKLOG, line("done", ts="2027-01-04T11:00:00Z"), "S3")
    assert code == 0, err
    new = (tree / WORKLOG).read_text()
    assert new.startswith(text) and new.count("\n") == text.count("\n") + 1
    assert json.loads(new.splitlines()[-1])["event"] == "done"
    assert check(tree)[0] == 0


def test_an_existing_unrelated_finding_does_not_block_a_valid_append(tree):
    # U2 is started with no earlier planned line: a finding already in the file
    put(
        tree,
        WORKLOG,
        (tree / WORKLOG).read_text()
        + jl(line("started", unit=U2, ts="2027-01-04T10:30:00Z")),
    )
    assert check(tree)[0] != 0
    text = (tree / WORKLOG).read_text()
    code, _, err = run(tree, WORKLOG, line("done", ts="2027-01-04T11:00:00Z"), "S3")
    assert code == 0, err
    assert (tree / WORKLOG).read_text().count("\n") == text.count("\n") + 1
    _, still = check(tree)
    assert still and all(f"{WORKLOG}:3" in f or "U2" in f for f in still)
