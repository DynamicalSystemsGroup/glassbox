"""S0/WP2b-R3: a stale lock is reclaimed, loudly and atomically; a live one never is.

Stale means older than the time to live (built-in 10 minutes, `time_boxes.merge_lock_ttl_minutes` in the worktree's
ops/limits.yaml when present, `--ttl` over both) or held by a process on this host that no longer exists. Locks are
planted by hand (`plant_lock`) with a chosen age, process and host. The age is measured against the taker's own time to
live, not the holder's `expires_at` (which the plant sets to ten minutes after acquisition regardless), so the `--ttl`
and limits cases pin that reading of "older than the lock's time to live".
"""

import json
import socket

import pytest
from wp2bhelpers import (
    LOCK_PY,
    PENDING_LOCK,
    alive,
    dead_pid,
    make_repo,
    plant_lock,
    put_limits,
    race,
    status,
    take,
    taken,
)

pytestmark = PENDING_LOCK


def _reclaimed(repo, res, old):
    new = taken(res)
    assert new["token"] != old["token"] and new["holder"] != old["holder"]
    assert json.loads(repo.lock_file.read_text(encoding="utf-8")) == new
    assert old["holder"] in res.err, (
        f"the reclaim is reported on stderr with the old record:\n{res.err!r}"
    )
    assert old["token"] in res.err or old["acquired_at"] in res.err, (
        f"the report carries the previous holder's record:\n{res.err!r}"
    )


def _refused(repo, res, old):
    assert res.code == 3, f"expected a refusal (3), got {res.code}:\n{res.text}"
    assert old["holder"] in res.text
    assert json.loads(repo.lock_file.read_text(encoding="utf-8")) == old, (
        "a live lock is never touched"
    )


def test_a_lock_whose_process_has_exited_is_reclaimed(tmp_path):
    """(a) young by the clock, dead by the process table."""
    repo = make_repo(tmp_path)
    pid = dead_pid()
    assert not alive(pid)
    old = plant_lock(repo, holder="crashed-pm", age_minutes=1, pid=pid)
    _reclaimed(repo, take(repo.a, "next-pm"), old)


def test_a_lock_older_than_the_ttl_with_a_living_process_is_reclaimed(tmp_path):
    """(b) alive by the process table, past its time to live by the clock."""
    repo = make_repo(tmp_path)
    old = plant_lock(repo, holder="slow-pm", age_minutes=11)
    assert alive(old["pid"])
    _reclaimed(repo, take(repo.a, "next-pm"), old)


def test_a_lock_younger_than_the_ttl_with_a_living_process_is_refused(tmp_path):
    """(c) a slow merge is not broken under its holder before the time to live."""
    repo = make_repo(tmp_path)
    old = plant_lock(repo, holder="busy-pm", age_minutes=2)
    assert alive(old["pid"])
    _refused(repo, take(repo.a, "next-pm"), old)


def test_two_takers_racing_over_a_stale_lock_leave_exactly_one_winner(tmp_path):
    """(d) both see the stale file; only one atomic rename of it succeeds, and the loser is refused."""
    repo = make_repo(tmp_path)
    pid = dead_pid()
    for rnd in range(20):
        old = plant_lock(repo, holder=f"crashed-{rnd}", age_minutes=1, pid=pid)
        jobs = [
            (repo.a, ["take", "--as", "pm-a"]),
            (repo.b, ["take", "--as", "pm-b"]),
        ]
        a, b = race(LOCK_PY, jobs)
        codes = sorted([a.code, b.code])
        assert codes == [0, 3], f"round {rnd}: exit codes {codes}\n{a.text}\n{b.text}"
        win = taken(a if a.code == 0 else b)
        assert win["holder"] in ("pm-a", "pm-b") and win["token"] != old["token"]
        assert json.loads(repo.lock_file.read_text(encoding="utf-8")) == win
        lost = b if a.code == 0 else a
        assert win["holder"] in lost.text, (
            f"the loser's refusal names the winner:\n{lost.text}"
        )
        repo.lock_file.unlink()


def test_two_takers_racing_over_a_lock_past_its_ttl_leave_exactly_one_winner(tmp_path):
    repo = make_repo(tmp_path)
    for rnd in range(10):
        plant_lock(repo, holder=f"slow-{rnd}", age_minutes=30)
        a, b = race(
            LOCK_PY,
            [(repo.a, ["take", "--as", "pm-a"]), (repo.b, ["take", "--as", "pm-b"])],
        )
        assert sorted([a.code, b.code]) == [0, 3], f"round {rnd}\n{a.text}\n{b.text}"
        repo.lock_file.unlink()


# (e) the time to live: --ttl over the limit over the built-in. (age in minutes, limits value, --ttl, reclaimed)
TTL_CASES = [
    (6, None, None, False),  # built-in 10: 6 is young
    (15, None, None, True),  # built-in 10: 15 is old
    (6, 5, None, True),  # the limit, 5, over the built-in
    (15, 20, None, False),  # the limit, 20, over the built-in: 15 is young
    (6, 5, 8, False),  # --ttl 8 over the limit 5
    (6, 20, 3, True),  # --ttl 3 over the limit 20
    (6, None, 3, True),  # --ttl 3 over the built-in
    (15, None, 20, False),  # --ttl 20 over the built-in
]


@pytest.mark.parametrize(("age", "limit", "flag", "reclaimed"), TTL_CASES)
def test_ttl_flag_over_limits_over_built_in(tmp_path, age, limit, flag, reclaimed):
    repo = make_repo(tmp_path)
    if limit is not None:
        put_limits(repo.a, limit)
    old = plant_lock(repo, holder="holder-pm", age_minutes=age)
    extra = ["--ttl", str(flag)] if flag is not None else []
    res = take(repo.a, "next-pm", *extra)
    if reclaimed:
        _reclaimed(repo, res, old)
    else:
        _refused(repo, res, old)


def test_the_limit_is_read_from_the_takers_worktree_top_level_not_its_cwd(tmp_path):
    repo = make_repo(tmp_path)
    put_limits(repo.a, 5)
    sub = repo.a / "some" / "dir"
    sub.mkdir(parents=True)
    old = plant_lock(repo, holder="holder-pm", age_minutes=6)
    _reclaimed(repo, take(sub, "next-pm"), old)


def test_a_limits_file_without_the_key_leaves_the_built_in(tmp_path):
    repo = make_repo(tmp_path)
    (repo.a / "ops").mkdir()
    (repo.a / "ops" / "limits.yaml").write_text(
        "time_boxes:\n  unit_target_hours: 2\n", encoding="utf-8"
    )
    old = plant_lock(repo, holder="holder-pm", age_minutes=6)
    _refused(repo, take(repo.a, "next-pm"), old)


def test_the_limit_of_another_worktree_does_not_apply_here(tmp_path):
    repo = make_repo(tmp_path)
    put_limits(repo.a, 5)  # only wt-a has it
    old = plant_lock(repo, holder="holder-pm", age_minutes=6)
    _refused(repo, take(repo.b, "next-pm"), old)


def test_liveness_means_nothing_for_a_lock_from_another_host(tmp_path):
    """Only the time to live applies to a lock taken elsewhere: a pid is no evidence on this host."""
    repo = make_repo(tmp_path)
    other = "elsewhere.invalid"
    assert other != socket.gethostname()
    gone = dead_pid()
    young = plant_lock(repo, holder="far-pm", age_minutes=2, pid=gone, host=other)
    _refused(repo, take(repo.a, "next-pm"), young)
    old = plant_lock(repo, holder="far-old-pm", age_minutes=12, pid=gone, host=other)
    _reclaimed(repo, take(repo.a, "next-pm"), old)


def test_a_reclaimed_lock_shows_as_the_new_holders_everywhere(tmp_path):
    repo = make_repo(tmp_path)
    plant_lock(repo, holder="crashed-pm", age_minutes=1, pid=dead_pid())
    taken(take(repo.a, "next-pm"))
    for t in repo.trees:
        s = status(t)
        assert "next-pm" in s.out and "crashed-pm" not in s.out, s.text


def test_a_reclaim_is_one_event_so_a_second_take_is_then_refused(tmp_path):
    repo = make_repo(tmp_path)
    plant_lock(repo, holder="crashed-pm", age_minutes=1, pid=dead_pid())
    taken(take(repo.a, "next-pm"))
    again = take(repo.b, "third-pm")
    assert again.code == 3 and "next-pm" in again.text, again.text
