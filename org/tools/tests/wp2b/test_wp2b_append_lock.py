"""S0/WP2b-U6 (R10): `append` runs under the merge gate's own lock, and says briefly what it cannot check.

Every tree here is a throwaway git repository (the lock lives in its git common directory); nothing touches the real
repository's lock or its ops/logs. The concurrent test runs two real `append` processes.
"""

import json
import os
import signal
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


# ------------------------------------------------------------------------------------------------ review round 1
SLOW = """
import sys, time
sys.path.insert(0, {tools!r})
from recordslib import append
flag = {flag!r}
def slow(*a, **k):
    open(flag, "w").write("holding")
    time.sleep(60)
append._added_findings = slow
sys.exit(append.main(sys.argv[1:]))
"""


def _until(path, proc, seconds=60):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if path.exists():
            return
        if proc.poll() is not None:
            pytest.fail(f"the child ended first: {proc.communicate()}")
        time.sleep(0.05)
    pytest.fail(f"{path} never appeared")


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGHUP])
def test_a_signal_while_holding_releases_the_lock(tree, tmp_path, sig):
    flag = tmp_path / "holding.flag"
    code = SLOW.format(tools=str(TOOLS), flag=str(flag))
    p = subprocess.Popen(
        [
            sys.executable,
            "-c",
            code,
            WORKLOG,
            json.dumps(STARTED),
            "--as",
            "S3",
            "--root",
            str(tree),
            "--now",
            NOW,
        ],
        env=clean_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        _until(flag, p)
        assert lock_file(tree).exists()  # held mid-check
        p.send_signal(sig)
        rc = p.wait(timeout=60)
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
    assert rc == 128 + int(sig), rc
    assert not lock_file(tree).exists()
    assert len(lines(tree)) == 1


def test_git_missing_on_a_real_checkout_refuses_instead_of_skipping_the_lock(
    tree, tmp_path
):
    take(tree, "other-pm")
    empty = tmp_path / "nobin"
    empty.mkdir()
    env = {**clean_env(), "PATH": str(empty)}
    r = subprocess.run(
        argv(tree, STARTED, "--wait", "0"),
        check=False,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r.returncode == 2, (r.returncode, r.stderr)
    assert "cannot locate the merge lock" in r.stderr
    assert len(lines(tree)) == 1


def test_a_root_in_no_repository_appends_unlocked(tmp_path):
    tree = make_tree(tmp_path / "plain")
    put(tree, WORKLOG, jl(PLANNED))
    code, _, err = run(tree, WORKLOG, STARTED, "S3")
    assert code == 0, err
    assert len(lines(tree)) == 2


def test_a_git_entry_above_the_root_without_a_working_git_is_refused(
    tmp_path,
):
    outer = tmp_path / "outer"
    outer.mkdir()
    (outer / ".git").write_text(
        "gitdir: /nonexistent\n"
    )  # a .git file: a broken repository
    tree = make_tree(outer / "inner")
    put(tree, WORKLOG, jl(PLANNED))
    code, _, err = run(tree, WORKLOG, STARTED, "S3")
    assert code == 2, err
    assert "cannot locate the merge lock" in err
    assert len(lines(tree)) == 1


@pytest.mark.parametrize("wait", ["-1", "inf", "nan", "-inf"])
def test_a_bad_wait_is_exit_2_even_with_an_invalid_line(tree, wait):
    code, _, err = run(
        tree, WORKLOG, {**STARTED, "event": "bogus"}, "S3", "--wait", wait
    )
    assert code == 2, err
    assert "--wait" in err
    assert len(lines(tree)) == 1


def test_a_legacy_directory_at_the_lock_name_is_refused_in_one_line(tree):
    lock_file(tree).mkdir()
    code, _, err = run(tree, WORKLOG, STARTED, "S3", "--wait", "0")
    assert code == 2, err
    assert "Traceback" not in err and len(err.strip().splitlines()) == 1, err
    assert lock_file(tree).is_dir()
    assert len(lines(tree)) == 1
