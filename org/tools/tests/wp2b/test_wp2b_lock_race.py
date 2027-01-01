"""S0/WP2b-R1: `merge-lock take` is atomic. Of any number of simultaneous takers, from any worktree, exactly one wins.

The harness is a throwaway repository with two linked worktrees; the takers are separate processes released together
by a start barrier (`race` in wp2bhelpers), so the two really contend for the one lock file.
"""

import json
import subprocess
import sys
import time

from wp2bhelpers import (
    LOCK_KEYS,
    LOCK_NAME,
    LOCK_PY,
    PENDING_LOCK,
    alive,
    clean_env,
    common_listing,
    lock,
    make_repo,
    need,
    race,
    release,
    take,
    taken,
)

pytestmark = PENDING_LOCK

ROUNDS = 50  # the scope's number (S0/WP2b-R1)


def _check_round(repo, jobs, results, before):
    codes = sorted(r.code for r in results)
    detail = "\n".join(
        f"{j[1]}: exit {r.code}: {r.text.strip()}" for j, r in zip(jobs, results)
    )
    n_ok = codes.count(0)
    assert n_ok == 1, f"exactly one taker must win, got exit codes {codes}:\n{detail}"
    assert set(codes) <= {0, 3}, (
        f"a loser must exit 3 (refused, held), got {codes}:\n{detail}"
    )
    winner = next(r for r in results if r.code == 0)
    won = taken(winner)
    assert repo.lock_file.is_file(), "the lock file is missing after a win"
    after = common_listing(repo)
    new = sorted(set(after) - set(before))
    assert new == [LOCK_NAME], f"the round must leave exactly the lock file, left {new}"
    raw = repo.lock_file.read_text(encoding="utf-8")
    on_disk = json.loads(raw)  # a partial write would not parse
    assert set(on_disk) >= LOCK_KEYS, f"the lock file lacks {LOCK_KEYS - set(on_disk)}"
    assert on_disk == won, "the lock file must hold what the winner printed"
    for r in results:
        if r.code == 3:
            assert won["holder"] in r.text, f"a refusal names the holder:\n{r.text}"
    return won


def test_two_worktrees_racing_leave_exactly_one_winner_in_50_rounds(tmp_path):
    repo = make_repo(tmp_path)
    trees = {"a": repo.a, "b": repo.b}
    for rnd in range(ROUNDS):
        order = (
            "ab" if rnd % 2 == 0 else "ba"
        )  # which process is started first alternates
        before = common_listing(repo)
        jobs = [(trees[k], ["take", "--as", f"pm-{k}"]) for k in order]
        results = race(LOCK_PY, jobs)
        _check_round(repo, jobs, results, before)
        repo.lock_file.unlink()
        assert common_listing(repo) == before, "the round's reset left something behind"


def test_four_takers_from_three_worktrees_leave_exactly_one_winner(tmp_path):
    repo = make_repo(tmp_path)
    for _ in range(10):
        before = common_listing(repo)
        jobs = [
            (repo.main, ["take", "--as", "pm-main"]),
            (repo.a, ["take", "--as", "pm-a"]),
            (repo.b, ["take", "--as", "pm-b"]),
            (repo.a, ["take", "--as", "pm-a2"]),
        ]
        results = race(LOCK_PY, jobs)
        codes = sorted(r.code for r in results)
        assert codes == [0, 3, 3, 3], f"{codes}\n" + "\n".join(r.text for r in results)
        taken(next(r for r in results if r.code == 0))
        assert sorted(set(common_listing(repo)) - set(before)) == [LOCK_NAME]
        json.loads(repo.lock_file.read_text(encoding="utf-8"))
        repo.lock_file.unlink()


def test_a_second_take_is_refused_at_once_naming_holder_worktree_and_time(tmp_path):
    repo = make_repo(tmp_path)
    first = taken(take(repo.a, "pm-a"))
    second = take(repo.b, "pm-b")
    assert second.code == 3, (
        f"a held lock refuses with 3, got {second.code}:\n{second.text}"
    )
    assert second.seconds < 5, "no --wait: the refusal is at once"
    assert "pm-a" in second.text, "the refusal names the holder"
    assert repo.a.name in second.text, "the refusal names the holder's worktree"
    assert first["acquired_at"] in second.text, "the refusal says when it was taken"
    assert json.loads(repo.lock_file.read_text(encoding="utf-8")) == first, (
        "a refusal changes nothing"
    )


def test_a_lock_just_taken_is_not_stale_when_the_taking_process_has_exited(tmp_path):
    """`take` exits as soon as it has the lock; the process it records must outlive it, or every lock would look dead
    and the next taker would reclaim it (R1 against R3's dead-process rule)."""
    repo = make_repo(tmp_path)
    first = taken(take(repo.a, "pm-a"))
    assert isinstance(first["pid"], int) and alive(first["pid"]), (
        f"the recorded pid {first['pid']} is not alive after take exited: a fresh lock would be reclaimed at once"
    )
    for tree in (repo.b, repo.main):
        assert take(tree, "other").code == 3


def test_a_wait_takes_the_lock_when_it_is_released_in_time(tmp_path):
    repo = make_repo(tmp_path)
    held = taken(take(repo.a, "pm-a"))
    p = subprocess.Popen(
        [sys.executable, str(LOCK_PY), "take", "--as", "pm-b", "--wait", "30"],
        cwd=str(repo.b),
        env=clean_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        time.sleep(1.0)
        assert p.poll() is None, (
            "with --wait the taker waits, it does not refuse:\n"
            + ("".join(p.communicate()) if p.poll() is not None else "")
        )
        assert release(repo.a, held["token"]).code == 0
        out, err = p.communicate(timeout=40)
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait(timeout=10)
    assert p.returncode == 0, f"the waiter must win once released:\n{out}\n{err}"
    assert json.loads(out)["holder"] == "pm-b"


def test_a_wait_that_runs_out_refuses_with_3_after_about_that_long(tmp_path):
    repo = make_repo(tmp_path)
    taken(take(repo.a, "pm-a"))
    res = take(repo.b, "pm-b", "--wait", "2")
    assert res.code == 3, f"{res.code}\n{res.text}"
    assert 1.8 <= res.seconds < 15, f"waited {res.seconds:.2f}s for --wait 2"
    assert "pm-a" in res.text


def test_the_documented_command_line_runs_under_uv(tmp_path):
    """`uv run python org/tools/records_lock.py ...`, the form the scope names, reaches the same tool."""
    need(LOCK_PY)
    repo = make_repo(tmp_path)
    r = subprocess.run(
        [
            "uv",
            "run",
            "--project",
            str(LOCK_PY.parents[2]),
            "python",
            str(LOCK_PY),
            "status",
        ],
        cwd=str(repo.a),
        env=clean_env() | {"UV_PYTHON_PREFERENCE": "only-managed"},
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    assert "free" in r.stdout
    assert lock(["status"], repo.a).out == r.stdout
