"""The clean worktree and commit rules (R13), on temp git repos with a bare remote."""

import subprocess
from datetime import timedelta

from conftest import NOW, Fx, iso, real_limits

AUTHOR = "glassbox-watchdog"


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
    assert fx.run(extra=["--commit"]) == 0
    assert fx.count() == before
    assert fx.porcelain() == ""


def test_run_that_raises_an_entry_makes_exactly_one_commit(fx):
    silent_gate_pm(fx)
    before = fx.count()
    assert fx.run(extra=["--commit"]) == 0
    assert fx.count() == before + 1
    assert fx.porcelain() == ""
    assert fx.git("log", "-1", "--format=%an") == AUTHOR
    assert (
        fx.git("show", "--name-only", "--format=", "HEAD")
        == "ops/inbox/chief-engineer.yaml"
    )
    assert fx.git("log", "-1", "--format=%s").startswith("S0/records:")


def test_second_run_updates_in_place_at_a_notify_step_only(fx):
    silent_gate_pm(fx)
    assert fx.run(extra=["--commit"]) == 0
    first = fx.ce_items("gate-pm-silent")
    assert len(first) == 1 and len(fx.notified()) == 1
    n = fx.count()
    # one hour later, still below step 1 (4 h): same entry, no write, no commit, no new notification
    assert fx.run(now=NOW + timedelta(hours=1), extra=["--commit"]) == 0
    assert fx.count() == n and len(fx.notified()) == 1 and fx.porcelain() == ""
    # five hours later: step 1 crossed: the same entry updated in place, one commit, one more notification
    silent_gate_pm(fx)  # keep work moving (earlier fixture commit is now old)
    fx.commit("S1/records: more work", hours_ago=-4.9)
    n = fx.count()
    assert fx.run(now=NOW + timedelta(hours=5), extra=["--commit"]) == 0
    items = fx.ce_items("gate-pm-silent")
    assert len(items) == 1
    assert items[0]["id"] == first[0]["id"] and items[0]["ts"] == first[0]["ts"]
    assert items[0]["text"] != first[0]["text"] and "count 2" in items[0]["text"]
    assert fx.count() == n + 1
    assert len(fx.notified()) == 2


def test_dirty_worktree_is_refused_with_commit(fx):
    (fx.root / "stray.txt").write_text("x")
    silent_gate_pm(fx)
    (fx.root / "stray.txt").write_text("y")
    before = fx.count()
    assert fx.run(extra=["--commit"]) != 0
    assert fx.count() == before
    assert len(fx.notified()) == 1


def test_watchdog_commits_count_neither_as_gate_pm_activity_nor_as_movement(fx):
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
    assert (
        fx.run(extra=["--commit"]) == 0
    )  # copies the exception into ACE.yaml: its own commit touches ACE.yaml
    assert fx.git("log", "-1", "--format=%an", "--", "ops/inbox/ACE.yaml") == AUTHOR
    assert fx.ce_items("gate-pm-silent") == []
    # an hour on, only its own commit is recent: still not moving
    assert fx.run(now=NOW + timedelta(hours=1), extra=["--commit"]) == 0
    assert fx.ce_items("gate-pm-silent") == []
    # someone else commits: work moves, and its own ACE.yaml commit is not the gate PM's activity
    fx.commit("S1/records: more", hours_ago=-1.4, author="agent")
    assert fx.run(now=NOW + timedelta(hours=1.5), extra=["--commit"]) == 0
    assert len(fx.ce_items("gate-pm-silent")) == 1


def remote_setup(tmp_path, wd):
    fx = Fx(tmp_path, wd)
    bare = tmp_path / "remote.git"
    subprocess.run(
        ["git", "init", "-q", "--bare", "-b", "dev", str(bare)], check=True, env=fx.env
    )
    fx.git("remote", "add", "origin", str(bare))
    fx.git("push", "-q", "origin", "dev")
    return fx, bare


def test_commit_is_pushed_under_the_merge_lock_without_force(tmp_path, wd):
    fx, bare = remote_setup(tmp_path, wd)
    silent_gate_pm(fx)
    fx.git("push", "-q", "origin", "dev")
    old = fx.git("rev-parse", "HEAD")
    assert fx.run(extra=["--sync", "--commit", "--push"]) == 0
    new = fx.git("rev-parse", "HEAD")
    assert new != old
    assert fx.git("rev-parse", "dev", cwd=bare) == new
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", old, new], cwd=bare, check=True
    )  # fast-forward, not forced
    lock = fx.git("rev-parse", "--git-common-dir")
    assert not (fx.root / lock / "glassbox-merge.lock").exists()
    assert fx.git("log", "-1", "--format=%an") == AUTHOR


def test_held_merge_lock_fails_the_run_without_committing_a_push(tmp_path, wd):
    fx, bare = remote_setup(tmp_path, wd)
    silent_gate_pm(fx)
    fx.git("push", "-q", "origin", "dev")
    (fx.root / ".git" / "glassbox-merge.lock").write_text("held by a PM\n")
    remote_before = fx.git("rev-parse", "dev", cwd=bare)
    assert fx.run(extra=["--sync", "--commit", "--push", "--lock-timeout", "0"]) != 0
    assert fx.git("rev-parse", "dev", cwd=bare) == remote_before
    assert (fx.root / ".git" / "glassbox-merge.lock").read_text() == "held by a PM\n"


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


def foreign_ce_edit(fx, bare, tmp_path):
    """Another agent pushes an edit to the chief engineer's inbox that the watchdog's worktree has not fetched."""
    other = tmp_path / "other"
    subprocess.run(
        ["git", "clone", "-q", str(bare), str(other)], check=True, env=fx.env
    )
    f = other / "ops" / "inbox" / "chief-engineer.yaml"
    f.write_text("# fixture\nowner: chief-engineer\nitems: []\n# foreign edit\n")
    fx.git("add", "-A", cwd=other)
    fx.git(
        "-c",
        "user.name=a",
        "-c",
        "user.email=a@example.invalid",
        "commit",
        "-q",
        "-m",
        "S1/records: foreign",
        cwd=other,
    )
    fx.git("push", "-q", "origin", "dev", cwd=other)
    return fx.git("rev-parse", "HEAD", cwd=other)


def test_conflicting_upstream_edit_keeps_the_foreign_commit_and_leaves_no_rebase(
    tmp_path, wd
):
    fx, bare = remote_setup(tmp_path, wd)
    silent_gate_pm(fx)
    fx.git("push", "-q", "origin", "dev")
    foreign = foreign_ce_edit(fx, bare, tmp_path)
    assert (
        fx.run(extra=["--commit", "--push"]) != 0
    )  # no --sync: the worktree is behind, the push is rejected
    gitdir = fx.root / fx.git("rev-parse", "--git-dir")
    assert (
        not (gitdir / "rebase-merge").exists()
        and not (gitdir / "rebase-apply").exists()
    )
    assert fx.git("rev-parse", "dev", cwd=bare) != ""
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", foreign, "dev"], cwd=bare, check=True
    )  # not dropped upstream
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", foreign, "HEAD"], cwd=fx.root, check=True
    )  # nor locally
    assert fx.porcelain() == ""
    failed = fx.ce_items("watchdog-failed")
    assert len(failed) == 1  # the failure entry could still be written
    assert (
        "# foreign edit"
        in (fx.root / "ops" / "inbox" / "chief-engineer.yaml").read_text()
    )


def test_hung_git_call_times_out_and_fails_the_run(tmp_path, wd, monkeypatch):
    fx, bare = remote_setup(tmp_path, wd)
    silent_gate_pm(fx)
    fx.git("push", "-q", "origin", "dev")
    hook = bare / "hooks" / "pre-receive"  # slow only for the watchdog's push
    hook.write_text("#!/bin/sh\nsleep 30\n")
    hook.chmod(0o755)
    monkeypatch.setattr(wd, "GIT_TIMEOUT", 1)
    assert fx.run(extra=["--commit", "--push"]) != 0
    assert any("timed out" in n[1] for n in [l.split("|", 1) for l in fx.notified()])


def test_no_failures_log_beside_a_heartbeat_inside_the_repository(fx):
    fx.state = fx.root / "state" / "watchdog-last-run"
    assert fx.run() != 0
    assert not (fx.root / "state" / "watchdog-failures.log").exists()


def test_the_watchdogs_commit_carries_the_clock_it_was_given(fx):
    """With --now the commit is dated by it, so the tests do not depend on the real date."""
    silent_gate_pm(fx)
    assert fx.run(extra=["--commit"]) == 0
    assert fx.git("log", "-1", "--format=%an") == AUTHOR
    assert fx.git("log", "-1", "--format=%ct") == str(int(NOW.timestamp()))
    assert fx.git("log", "-1", "--format=%at") == str(int(NOW.timestamp()))
