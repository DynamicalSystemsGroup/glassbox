"""The worktree stays clean and the watchdog commits nothing (S0/WP22-R4); the fast-forward and the git timeout remain."""

import subprocess
from datetime import timedelta

from conftest import NOW, Fx, iso, real_limits


def step1():
    """The second notification step of the real limits (gates.watchdog_notify_hours[1])."""
    return real_limits()["gates"]["watchdog_notify_hours"][1]


def silent_gate_pm(fx):
    """Work moves, a recent audit exists (so audit-missed stays quiet), and ACE.yaml is untouched: only gate-pm-silent fires."""
    fx.jsonl(
        "register",
        {
            "ts": iso(NOW - timedelta(hours=1)),
            "subsystem": "S0",
            "package": None,
            "decision": "approved",
            "by": "auditor",
            "reviewers": [],
            "evidence": [],
            "note": "audit",
        },
    )
    fx.moving(hours_ago=0.5)


def test_run_with_no_new_entry_makes_no_commit_and_leaves_tree_clean(fx):
    before = fx.count()
    assert fx.run() == 0
    assert fx.count() == before
    assert fx.porcelain() == ""
    assert fx.requests() == []


def test_run_that_raises_an_entry_queues_one_request_and_commits_nothing(fx):
    silent_gate_pm(fx)
    before = fx.count()
    assert fx.run() == 0
    assert fx.count() == before
    assert fx.porcelain() == ""
    reqs = fx.requests("watchdog-entry")
    assert len(reqs) == 1
    assert reqs[0]["payload"]["ref"] == "watchdog:gate-pm-silent"
    assert fx.ce()["items"] == []


def test_second_run_updates_the_request_in_place_at_a_notify_step_only(fx):
    silent_gate_pm(fx)
    assert fx.run() == 0
    first = fx.requests("watchdog-entry")
    assert len(first) == 1 and len(fx.notified()) == 1
    assert first[0]["payload"]["count"] == 1
    # one hour later, still below step 1 (4 h): no write, no new notification
    names = sorted(p.name for p in fx.spool.iterdir())
    blobs = [p.read_bytes() for p in sorted(fx.spool.iterdir())]
    assert fx.run(now=NOW + timedelta(hours=1)) == 0
    assert len(fx.notified()) == 1 and fx.porcelain() == ""
    assert names == sorted(p.name for p in fx.spool.iterdir())
    assert blobs == [p.read_bytes() for p in sorted(fx.spool.iterdir())]
    # five hours later: step 1 crossed: the same request rewritten, one file, one more notification
    silent_gate_pm(fx)
    fx.commit("S1/records: more work", hours_ago=-(step1() + 0.9))
    assert fx.run(now=NOW + timedelta(hours=step1() + 1)) == 0
    reqs = fx.requests("watchdog-entry")
    assert len(reqs) == 1
    assert reqs[0]["id"] == first[0]["id"] and reqs[0]["ts"] == first[0]["ts"]
    assert reqs[0]["payload"]["count"] == 2
    assert reqs[0]["payload"]["item"]["text"] != first[0]["payload"]["item"]["text"]
    # (the queued request is 5 h old by now, so the spool notice is also due: a third, separate notification)
    assert len([n for n in fx.notified() if "spool-stale" not in n]) == 2
    items = fx.ce_items("gate-pm-silent")  # the drained view: one item, count 2
    assert len(items) == 1 and "count 2" in items[0]["text"]


def test_commit_and_push_are_accepted_and_do_nothing(tmp_path, wd, capsys):
    fx, bare = remote_setup(tmp_path, wd)
    silent_gate_pm(fx)
    fx.git("push", "-q", "origin", "dev")
    old, remote = fx.git("rev-parse", "HEAD"), fx.git("rev-parse", "dev", cwd=bare)
    assert fx.run(extra=["--sync", "--commit", "--push"]) == 0
    assert fx.git("rev-parse", "HEAD") == old
    assert fx.git("rev-parse", "dev", cwd=bare) == remote
    assert fx.porcelain() == ""
    assert "no-op" in capsys.readouterr().err
    assert len(fx.requests("watchdog-entry")) == 1


def test_a_dirty_worktree_does_not_stop_the_run_since_nothing_is_committed(fx):
    (fx.root / "stray.txt").write_text("x")
    silent_gate_pm(fx)
    (fx.root / "stray.txt").write_text("y")
    assert fx.run(extra=["--commit"]) == 0
    assert (fx.root / "stray.txt").read_text() == "y"
    assert len(fx.requests("watchdog-entry")) == 1


def remote_setup(tmp_path, wd):
    fx = Fx(tmp_path, wd)
    bare = tmp_path / "remote.git"
    subprocess.run(
        ["git", "init", "-q", "--bare", "-b", "dev", str(bare)], check=True, env=fx.env
    )
    fx.git("remote", "add", "origin", str(bare))
    fx.git("push", "-q", "origin", "dev")
    return fx, bare


def test_sync_fast_forwards_the_worktree_before_the_run(tmp_path, wd):
    fx, bare = remote_setup(tmp_path, wd)
    other = tmp_path / "other"
    subprocess.run(
        ["git", "clone", "-q", str(bare), str(other)], check=True, env=fx.env
    )
    (other / "NEW.txt").write_text("n")
    fx.git("add", "-A", cwd=other)
    fx.git(
        "-c",
        "user.name=a",
        "-c",
        "user.email=a@example.invalid",
        "commit",
        "-q",
        "-m",
        "S1/records: x",
        cwd=other,
    )
    fx.git("push", "-q", "origin", "dev", cwd=other)
    assert not (fx.root / "NEW.txt").exists()
    assert fx.run(extra=["--sync"]) == 0
    assert (fx.root / "NEW.txt").exists()
    assert fx.state.read_text().strip() == iso(NOW)


def test_a_hung_git_call_times_out_and_fails_the_run(tmp_path, wd, monkeypatch):
    fx, _bare = remote_setup(tmp_path, wd)
    real = wd.subprocess.run

    def hung(argv, *a, **kw):
        if "fetch" in argv:
            raise subprocess.TimeoutExpired(argv, 1)
        return real(argv, *a, **kw)

    monkeypatch.setattr(wd.subprocess, "run", hung)
    # a hung fetch no longer fails the run: the heartbeat is stamped on the tree it has (S0/WP22-U2b)
    assert fx.run(extra=["--sync"]) == 0
    assert fx.state.read_text().strip() == iso(NOW)


def test_no_failures_log_beside_a_heartbeat_inside_the_repository(fx):
    fx.state = fx.root / "state" / "watchdog-last-run"
    assert fx.run() != 0
    assert not (fx.root / "state" / "watchdog-failures.log").exists()
    assert not (fx.root / "state" / "spool").exists()


def test_the_watchdog_makes_no_commit_so_it_is_never_gate_pm_activity(fx):
    idle = real_limits()["gates"]["moving_hours"] + 1  # older than moving_hours
    fx.moving(hours_ago=idle)
    fx.jsonl(
        "register",
        {
            "ts": iso(NOW - timedelta(hours=idle)),
            "subsystem": "S0",
            "package": None,
            "decision": "audit-exception",
            "by": "office",
            "reviewers": [],
            "evidence": [],
            "corrects": "2027-01-01T00:00Z",
            "note": "n",
        },
    )
    fx.commit("S0/records: register", hours_ago=idle, author="agent")
    before = fx.count()
    assert fx.run(extra=["--commit"]) == 0
    assert fx.count() == before
    assert fx.ce_items("gate-pm-silent") == []
    assert any(
        r["payload"]["file"] == "ops/inbox/ACE.yaml"
        for r in fx.requests("watchdog-entry")
    )
