"""The watchdog's merge lock goes through records_lock (S0/WP2b-R12): it releases only a lock it still holds.

Every test uses a throwaway git repository; the lock lives in its common directory. No sleeping for a ttl: the other
taker passes a tiny --ttl of its own (a lock is stale by the TAKER's ttl), after a short pause.
"""

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

SCHEDULED = Path(__file__).resolve().parents[1]
RECORDS_LOCK = SCHEDULED.parent / "records_lock.py"


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "scratch"
    root.mkdir()
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


def lock_file(repo):
    return repo / ".git" / "glassbox-merge.lock"


def tool(repo, *args):
    return subprocess.run(
        [sys.executable, str(RECORDS_LOCK), *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def test_a_normal_run_takes_the_lock_and_releases_it(repo, wd):
    with wd.merge_lock(repo, 5):
        rec = json.loads(lock_file(repo).read_text())
        assert rec["token"]
        assert rec["holder"].startswith("watchdog")
    assert not lock_file(repo).exists()


def test_a_lock_reclaimed_while_the_watchdog_holds_it_is_not_deleted_by_it(repo, wd):
    with wd.merge_lock(repo, 5):
        time.sleep(0.1)
        taken = tool(repo, "take", "--as", "pm-b", "--ttl", "0.0001")
        assert taken.returncode == 0, taken.stderr
        token = json.loads(taken.stdout)["token"]
    # the watchdog has finished: the new holder's lock must still be there
    assert lock_file(repo).exists()
    assert json.loads(lock_file(repo).read_text())["token"] == token
    assert tool(repo, "release", "--token", token).returncode == 0


def test_the_watchdog_waits_for_a_lock_another_party_holds_and_gets_it_after(repo, wd):
    taken = tool(repo, "take", "--as", "pm-a")
    assert taken.returncode == 0, taken.stderr
    token = json.loads(taken.stdout)["token"]
    t = threading.Timer(0.6, lambda: tool(repo, "release", "--token", token))
    t.start()
    try:
        start = time.monotonic()
        with wd.merge_lock(repo, 30):
            assert time.monotonic() - start >= 0.5
            assert json.loads(lock_file(repo).read_text())["token"] != token
    finally:
        t.join()
    assert not lock_file(repo).exists()


def test_the_watchdog_times_out_on_a_lock_that_stays_held(repo, wd):
    taken = tool(repo, "take", "--as", "pm-a")
    assert taken.returncode == 0, taken.stderr
    start = time.monotonic()
    with pytest.raises(wd.WatchdogError, match="held"), wd.merge_lock(repo, 0.6):
        pytest.fail("the lock must not be taken")
    assert time.monotonic() - start >= 0.5
    assert json.loads(lock_file(repo).read_text())["holder"] == "pm-a"


def test_a_leftover_directory_is_refused_as_a_legacy_lock_without_a_traceback(repo, wd):
    lock_file(repo).mkdir()
    with pytest.raises(wd.WatchdogError, match="legacy"), wd.merge_lock(repo, 0.4):
        pytest.fail("the lock must not be taken")
    assert lock_file(repo).is_dir()  # never removed


def test_a_leftover_directory_fails_the_run_cleanly_from_the_command_line(
    tmp_path, wd, capfd
):
    # the same through the watchdog's own main: a message, a non-zero exit, no traceback
    from test_git import remote_setup, silent_gate_pm

    fx, _bare = remote_setup(tmp_path, wd)
    silent_gate_pm(fx)
    fx.git("push", "-q", "origin", "dev")
    (fx.root / ".git" / "glassbox-merge.lock").mkdir()
    assert fx.run(extra=["--sync", "--commit", "--push", "--lock-timeout", "0"]) != 0
    out = capfd.readouterr()
    assert "Traceback" not in out.out + out.err
    assert "legacy" in out.out + out.err
    assert (fx.root / ".git" / "glassbox-merge.lock").is_dir()


def _planted(repo):
    marker = repo / "planted-ran"
    for name in ("git", "ps"):
        p = repo / name
        p.write_text(f"#!/bin/sh\necho {name} >> '{marker}'\nexit 1\n")
        p.chmod(0o755)
    return marker


@pytest.mark.parametrize("git_value", ["git", "/nonexistent/dir/git"])
def test_the_tool_path_has_no_relative_or_empty_entry_and_runs_nothing_planted(
    repo, wd, monkeypatch, git_value
):
    marker = _planted(repo)
    monkeypatch.setattr(wd, "GIT", git_value)
    monkeypatch.setenv("PATH", "")
    for entry in wd.tool_path().split(":"):
        assert entry
        assert Path(entry).is_absolute()
    with wd.merge_lock(repo, 5):
        assert lock_file(repo).exists()
    assert not marker.exists()
    assert not lock_file(repo).exists()


def test_the_inherited_relative_and_empty_path_entries_are_not_passed_on(
    repo, wd, monkeypatch
):
    monkeypatch.setenv("PATH", ".::relative/bin:/usr/local/bin")
    entries = wd.tool_path().split(":")
    assert all(e and Path(e).is_absolute() for e in entries)
    assert "/usr/local/bin" in entries


def test_a_failing_release_does_not_mask_the_original_error(
    repo, wd, monkeypatch, capsys
):
    real = wd.lock_tool

    def flaky(root, *args):
        if args[0] == "release":
            raise wd.WatchdogError("the merge lock tool could not run: boom")
        return real(root, *args)

    monkeypatch.setattr(wd, "lock_tool", flaky)
    with pytest.raises(RuntimeError, match="the real failure"), wd.merge_lock(repo, 5):
        raise RuntimeError("the real failure")
    assert "not released" in capsys.readouterr().err
    # the lock lingers until its ttl (the tool could not be reached to release it): clean it for the test
    tool(repo, "release", "--token", json.loads(lock_file(repo).read_text())["token"])


# ---- the run waits for a merge-gate hold, up to LOCK_WAIT_SECONDS (named constant, injected small here) -------------
def _held_run(tmp_path, wd, monkeypatch, release_after):
    """A run that must publish (so it needs the lock) while another taker holds it; release_after None = never."""
    from test_git import remote_setup, silent_gate_pm

    monkeypatch.setattr(wd, "LOCK_WAIT_SECONDS", 4)
    fx, _bare = remote_setup(tmp_path, wd)
    silent_gate_pm(fx)
    fx.git("push", "-q", "origin", "dev")
    taken = tool(fx.root, "take", "--as", "pm-gate")
    assert taken.returncode == 0, taken.stderr
    token = json.loads(taken.stdout)["token"]
    timer = None
    if release_after is not None:
        timer = threading.Timer(
            release_after, lambda: tool(fx.root, "release", "--token", token)
        )
        timer.start()
    try:
        rc = fx.run(
            extra=["--sync", "--commit", "--push"]
        )  # no --lock-timeout: the constant is the default
    finally:
        if timer:
            timer.join()
    return fx, rc


def test_the_wait_bound_is_a_named_constant_of_25_minutes(wd):
    assert wd.LOCK_WAIT_SECONDS == 1500


def test_a_lock_released_inside_the_bound_lets_the_run_finish_and_stamp(
    tmp_path, wd, monkeypatch
):
    fx, rc = _held_run(tmp_path, wd, monkeypatch, release_after=1.0)
    assert rc == 0
    assert fx.state.exists()
    assert fx.ce_items("gate-pm-silent")
    assert not lock_file(fx.root).exists()


def test_a_lock_not_released_inside_the_bound_fails_logs_and_alarms_as_before(
    tmp_path, wd, monkeypatch
):
    fx, rc = _held_run(tmp_path, wd, monkeypatch, release_after=None)
    assert rc != 0
    assert not fx.state.exists()
    log = (fx.state.parent / "watchdog-failures.log").read_text()
    assert "the merge lock is held" in log
    assert any("the merge lock is held" in n for n in fx.notified())
    assert json.loads(lock_file(fx.root).read_text())["holder"] == "pm-gate"
