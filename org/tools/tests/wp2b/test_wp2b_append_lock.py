"""S0/WP2b-U6 (R10): `append` runs under the merge gate's own lock, and says briefly what it cannot check.

Every tree here is a throwaway git repository (the lock lives in its git common directory); nothing touches the real
repository's lock or its ops/logs. The concurrent test runs two real `append` processes.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
from wp2bhelpers import LOCK_NAME, ROOT, TOOLS, clean_env, git, take

sys.path.insert(0, str(TOOLS / "tests" / "append"))
from ahelpers import NOW, WORKLOG, WORKLOG_LINE, jl, make_tree, put, run

RECORDS = TOOLS / "records.py"
UNIT = "S3/WP2-U1"
PLANNED = {
    **WORKLOG_LINE,
    "unit": UNIT,
    "event": "planned",
    "ts": "2027-01-04T09:00:00Z",
}
STARTED = {
    **WORKLOG_LINE,
    "unit": UNIT,
    "event": "started",
    "est": None,
    "ts": "2027-01-04T10:00:00Z",
}


@pytest.fixture
def tree(tmp_path):
    tree = make_tree(tmp_path / "tree")
    put(tree, WORKLOG, jl(PLANNED))
    git(tree, "init", "-q")
    return tree


def lock_file(tree):
    return tree / ".git" / LOCK_NAME


def argv(tree, line, *extra):
    return [
        sys.executable,
        str(RECORDS),
        "append",
        WORKLOG,
        json.dumps(line),
        "--as",
        "S3",
        "--root",
        str(tree),
        "--now",
        NOW,
        *extra,
    ]


def spawn(tree, line, *extra):
    return subprocess.Popen(
        argv(tree, line, *extra),
        env=clean_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def lines(tree):
    return [x for x in (tree / WORKLOG).read_text().splitlines() if x]


def test_two_concurrent_appends_of_an_illegal_move_write_exactly_one_line(tree):
    # a second `started` for a unit is illegal once the first is in: both must not pass the check on the same read
    procs = [spawn(tree, STARTED), spawn(tree, STARTED)]
    results = [(p.wait(timeout=120), *p.communicate()) for p in procs]
    codes = sorted(r[0] for r in results)
    assert len(lines(tree)) == 2, lines(tree)  # the planned line and one started
    assert codes == [0, 1], results
    refused = next(r for r in results if r[0] == 1)
    assert "worklog-illegal-move" in refused[2]
    assert not lock_file(tree).exists()


def test_the_lock_is_released_after_a_refusal(tree):
    code, _, err = run(tree, WORKLOG, {**STARTED, "event": "bogus"}, "S3")
    assert code == 1, err  # a schema refusal
    assert not lock_file(tree).exists()
    put(tree, WORKLOG, jl(PLANNED, STARTED))
    code, _, err = run(tree, WORKLOG, {**STARTED, "ts": "2027-01-04T11:00:00Z"}, "S3")
    assert code == 1 and "worklog-illegal-move" in err  # a check refusal
    assert not lock_file(tree).exists()


def test_the_lock_is_released_after_an_exception(tree, monkeypatch):
    from recordslib import append

    def boom(*_a, **_k):
        raise RuntimeError("planted")

    monkeypatch.setattr(append, "_added_findings", boom)
    with pytest.raises(RuntimeError):
        run(tree, WORKLOG, STARTED, "S3")
    assert not lock_file(tree).exists()
    assert len(lines(tree)) == 1


def test_a_lock_held_by_another_makes_append_wait_then_refuse_naming_the_holder(tree):
    held = json.loads(take(tree, "other-pm").out)
    t0 = time.monotonic()
    p = spawn(tree, STARTED, "--wait", "1")
    code, (_out, err) = p.wait(timeout=60), p.communicate()
    assert code == 2, err
    assert time.monotonic() - t0 >= 1
    assert "other-pm" in err and "wait" in err.lower(), err
    assert len(lines(tree)) == 1
    assert json.loads(lock_file(tree).read_text())["token"] == held["token"]


def test_a_caller_passing_its_own_token_appends_while_holding_it(tree):
    held = json.loads(take(tree, "S0").out)
    p = spawn(tree, STARTED, "--lock-token", held["token"], "--wait", "1")
    code, (_out, err) = p.wait(timeout=60), p.communicate()
    assert code == 0, err
    assert len(lines(tree)) == 2
    # still the caller's lock: append neither took it again nor released it
    assert json.loads(lock_file(tree).read_text())["token"] == held["token"]


def test_a_token_that_is_not_the_holders_is_refused(tree):
    take(tree, "other-pm")
    p = spawn(tree, STARTED, "--lock-token", "not-the-token", "--wait", "1")
    code, (_out, err) = p.wait(timeout=60), p.communicate()
    assert code == 2, err
    assert "other-pm" in err
    assert len(lines(tree)) == 1


def _hide(tree, names):
    paths = []
    for n in names:
        p = put(tree, f"docs/{n}", "words\n")
        p.chmod(0o000)
        paths.append(p)
    if os.geteuid() == 0 or os.access(paths[0], os.R_OK):
        for p in paths:
            p.chmod(0o644)
        pytest.skip("this user can read a mode-000 file")
    return paths


def test_an_unreadable_file_is_named_briefly_not_as_a_raw_error_list(tree):
    paths = _hide(tree, ["glossary.md"])
    try:
        code, _, err = run(tree, WORKLOG, STARTED, "S3")
    finally:
        for p in paths:
            p.chmod(0o644)
    assert code == 2, err
    assert "cannot run check: " in err and "glossary.md unreadable" in err
    assert "[(" not in err and "Permission denied" not in err and "Error(" not in err
    assert "more" not in err  # one file: nothing to summarise
    assert len(lines(tree)) == 1


def test_several_unreadable_files_are_summarised(tree):
    paths = _hide(tree, ["one.md", "two.md", "three.md"])
    try:
        code, _, err = run(tree, WORKLOG, STARTED, "S3")
    finally:
        for p in paths:
            p.chmod(0o644)
    assert code == 2, err
    assert "unreadable" in err and "and 2 more" in err
    assert "[(" not in err and "Permission denied" not in err
    assert len(err.strip().splitlines()) == 1, err


def test_the_real_repository_is_not_the_scratch_tree(tree):
    assert not str(tree).startswith(str(ROOT))
    assert (tree / ".git").is_dir() and Path(tree / ".git") != ROOT / ".git"
