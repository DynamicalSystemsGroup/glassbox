"""S0/WP22-U1 (R1, R2, R6): the merge lock's queue: arrival order, a leaver takes its own ticket, nothing wedges it.

The order, ttl, staleness and skew tests run on a fake clock (`acquire` takes `now`, `sleep` and `monotonic`), so none
waits for real; the process-level tests read the order of events, never elapsed time. Each test runs on a throwaway
repository under `tmp_path`. Written first: without `acquire` and the tickets every test here is red.
"""

import ast
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime, timedelta

import pytest
from queuehelpers import (
    HANG_GUARD,
    LOCK_NAME,
    LOCK_PY,
    TICKET_PREFIX,
    TOOLS,
    Clock,
    env_for,
    make_repo,
    plant_lock,
    plant_ticket,
    records_lock,
    take,
    ticket_names,
    ts,
    wait_for,
)

TTL = 10  # minutes; as a test's own choice, never the limits file's value


def acquire(repo, name="t", wait=30, ttl=TTL, clock=None, **kw):
    clock = clock or Clock()
    return records_lock.acquire(
        repo.common, repo.a, name, ttl, wait, **clock.kwargs, **kw
    )


def start_take(repo, name, *extra):
    return subprocess.Popen(
        [
            sys.executable,
            str(LOCK_PY),
            "take",
            "--as",
            name,
            "--ttl",
            str(TTL),
            *map(str, extra),
        ],
        cwd=str(repo.a),
        env=env_for(repo.main.parent),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def ticket_docs(repo):
    docs = []
    for n in ticket_names(repo):
        try:
            docs.append(json.loads((repo.common / n).read_text("utf-8")))
        except (OSError, ValueError):
            pass  # between the listing and the read, or not yet whole
    return docs


def ticket_refreshed(repo):
    """True when a ticket's `seen_at` has moved off its `arrived_at`: its owner polled at least once, holding it."""
    return any(d.get("seen_at") != d.get("arrived_at") for d in ticket_docs(repo))


def reap(*procs):
    for p in procs:
        if p.poll() is None:
            p.kill()
        p.communicate()


# ------------------------------------------------------------------------------------------------------- R1 the queue
def test_a_single_taker_takes_the_lock_at_once_with_no_ticket_and_no_sleep(tmp_path):
    repo = make_repo(tmp_path)
    before = sorted(p.name for p in repo.common.iterdir())
    clock = Clock()
    rec = acquire(repo, "solo", clock=clock)
    assert rec["holder"] == "solo" and {"token", "pid", "host"} <= set(rec)
    assert clock.sleeps == [], "no poll and no sleep before the first try"
    assert ticket_names(repo) == [], "its ticket lived for the one call"
    assert sorted(p.name for p in repo.common.iterdir()) == sorted(
        [*before, LOCK_NAME]
    ), "the lock file is as today, nothing else"


def test_arrival_gives_the_largest_sequence_plus_one_and_the_queue_is_served_in_order(
    tmp_path,
):
    repo = make_repo(tmp_path)
    plant_ticket(repo, 1, name="first", rand="aaaaaaaaaaaa")
    plant_ticket(repo, 2, name="second", rand="bbbbbbbbbbbb")
    clock = Clock()
    seen = {}

    def on_sleep(n):
        names = ticket_names(repo)
        if n == 1:
            seen["queue"] = names
            (repo.common / names[0]).unlink()  # the first ahead leaves
        elif n == 2:
            (repo.common / names[0]).unlink()  # the second ahead leaves

    clock.on_sleep = on_sleep
    rec = acquire(repo, "third", clock=clock)
    assert [re.match(r".*q-(\d{8})-", n).group(1) for n in seen["queue"]] == [
        "00000001",
        "00000002",
        "00000003",
    ], f"the sequence number is the largest plus one: {seen}"
    assert len(clock.sleeps) == 2 and rec["holder"] == "third"
    assert ticket_names(repo) == []


def test_a_ticket_is_the_scopes_file_with_one_json_line(tmp_path):
    repo = make_repo(tmp_path)
    plant_lock(repo)
    clock = Clock()
    snap = {}

    def on_sleep(n):
        snap["names"] = ticket_names(repo)
        snap["text"] = (repo.common / snap["names"][0]).read_text(encoding="utf-8")
        repo.lock_file.unlink()

    clock.on_sleep = on_sleep
    acquire(repo, "waiter", clock=clock)
    (name,) = snap["names"]
    assert re.fullmatch(rf"{re.escape(TICKET_PREFIX)}\d{{8}}-[0-9a-f]+", name)
    rec = json.loads(snap["text"])
    assert snap["text"].count("\n") == 1
    assert set(rec) == {"name", "pid", "host", "worktree", "arrived_at", "seen_at"}
    assert rec["name"] == "waiter" and rec["pid"] == os.getpid()


def test_take_without_wait_against_a_held_lock_exits_3_naming_the_holder_and_leaves_no_ticket(
    tmp_path,
):
    repo = make_repo(tmp_path)
    plant_lock(repo, holder="busy-pm", age_minutes=0.1)
    before = sorted(p.name for p in repo.common.iterdir())
    r = take(repo.a, "other", "--ttl", TTL)
    assert r.code == 3, r.text
    assert "busy-pm" in r.err
    assert sorted(p.name for p in repo.common.iterdir()) == before
    assert ticket_names(repo) == []


def test_take_without_wait_refuses_when_someone_is_ahead_naming_the_number(tmp_path):
    repo = make_repo(tmp_path)
    plant_ticket(repo, 1, name="ahead-1", rand="aaaaaaaaaaaa")
    plant_ticket(repo, 2, name="ahead-2", rand="bbbbbbbbbbbb")
    before = ticket_names(repo)
    r = take(repo.a, "other", "--ttl", TTL)
    assert r.code == 3, f"the lock is free but two are ahead: {r.text}"
    assert re.search(r"\b2 ahead\b", r.err), r.err
    assert ticket_names(repo) == before, "it leaves no ticket of its own"
    assert not repo.lock_file.exists()


# ----------------------------------------------------------------------------------------------------- one helper
def _calls(tree, func):
    node = next(
        n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == func
    )
    out = set()
    for c in ast.walk(node):
        if isinstance(c, ast.Call):
            f = c.func
            out.add(f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", ""))
    return out


def test_append_does_not_loop_over_attempt_itself_and_both_callers_use_one_helper():
    append_tree = ast.parse((TOOLS / "recordslib" / "append.py").read_text("utf-8"))
    mine = _calls(append_tree, "_take")
    assert "acquire" in mine, f"_take must call the one helper: {sorted(mine)}"
    assert not mine & {"attempt", "sleep", "monotonic"}, (
        f"_take must not loop over attempt itself: {sorted(mine)}"
    )
    lock_tree = ast.parse(LOCK_PY.read_text("utf-8"))
    taker = _calls(lock_tree, "cmd_take")
    assert "acquire" in taker and not taker & {"attempt", "sleep"}, sorted(taker)


# ------------------------------------------------------------------------------------------------- R2 a leaver leaves
def test_the_head_gives_up_its_ticket_is_removed_and_the_next_is_served_within_one_poll(
    tmp_path,
):
    repo = make_repo(tmp_path)
    plant_lock(repo)
    before = sorted(p.name for p in repo.common.iterdir())
    with pytest.raises(records_lock.Held):
        acquire(repo, "head", wait=0.5)
    assert sorted(p.name for p in repo.common.iterdir()) == before, (
        "a taker that gives up leaves no ticket and no .tmp- debris"
    )
    # the second, polling behind a head that has just left: the lock is free, so one poll serves it
    repo.lock_file.unlink()
    head = plant_ticket(repo, 1, name="head", rand="cccccccccccc")
    clock = Clock()
    clock.on_sleep = lambda n: (
        head.unlink()
    )  # the head's exit, seen at the second's next poll
    rec = acquire(repo, "second", ttl=TTL, clock=clock)
    assert rec["holder"] == "second"
    assert len(clock.sleeps) == 1, "served at the first poll after the head left"


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGHUP])
def test_a_head_interrupted_by_a_signal_removes_its_ticket(tmp_path, sig):
    repo = make_repo(tmp_path)
    plant_lock(repo)
    p = start_take(repo, "head", "--wait", 30)
    try:
        assert wait_for(lambda: len(ticket_names(repo)) == 1, 20), (
            "the waiting taker must hold a ticket"
        )
        # The ticket exists from the rename in `_new_ticket`, a few bytecodes before the taker has it in hand to
        # remove: a signal in that gap (a loaded machine stalls the taker there) leaves it. The first refresh of
        # the ticket (`seen_at` moves off `arrived_at`) is written only once the taker holds it: wait for that.
        assert wait_for(lambda: ticket_refreshed(repo), 20), (
            f"the waiting taker never refreshed its ticket: {ticket_docs(repo)}"
        )
        p.send_signal(sig)
        p.communicate(timeout=HANG_GUARD)
    finally:
        reap(p)
    assert p.returncode == 128 + sig
    assert ticket_names(repo) == []
    assert sorted(x.name for x in repo.common.iterdir() if "tmp-" in x.name) == []


@pytest.mark.parametrize("exc", [OSError("disk"), KeyboardInterrupt(), ValueError("x")])
def test_a_head_whose_acquire_raises_or_is_interrupted_removes_its_ticket(
    tmp_path, monkeypatch, exc
):
    repo = make_repo(tmp_path)

    def boom(*a, **k):
        raise exc

    monkeypatch.setattr(records_lock, "attempt", boom)
    with pytest.raises(type(exc)):
        acquire(repo, "head")
    assert ticket_names(repo) == []


def test_a_killed_head_does_not_stop_the_next_taker_and_is_swept(tmp_path, capsys):
    repo = make_repo(tmp_path)
    plant_lock(repo)
    p = start_take(repo, "doomed", "--wait", 60)
    try:
        assert wait_for(lambda: len(ticket_names(repo)) == 1, 20), "no ticket"
        (stale,) = ticket_names(repo)
        p.send_signal(signal.SIGKILL)
        p.wait(timeout=HANG_GUARD)
    finally:
        reap(p)
    assert ticket_names(repo) == [stale], "a kill leaves its ticket behind"
    repo.lock_file.unlink()  # the holder releases
    clock = Clock()
    rec = acquire(repo, "next", clock=clock)
    assert rec["holder"] == "next" and clock.sleeps == [], "proceeds at once"
    assert ticket_names(repo) == []
    err = capsys.readouterr().err
    assert "stale" in err and stale in err, f"the sweep is reported on stderr: {err!r}"


# ---------------------------------------------------------------------------------------------- stale and skewed
def test_another_hosts_ticket_is_swept_when_older_than_the_ttl_and_kept_when_younger(
    tmp_path, capsys
):
    repo = make_repo(tmp_path)
    clock = Clock()
    plant_ticket(
        repo,
        1,
        name="old",
        host="some-other-host",
        pid=1,
        seen_at=ts(clock.t - timedelta(minutes=TTL + 1)),
        rand="aaaaaaaaaaaa",
    )
    assert acquire(repo, "n1", wait=0, clock=clock)["holder"] == "n1"
    assert "stale" in capsys.readouterr().err
    assert ticket_names(repo) == []
    repo.lock_file.unlink()
    young = plant_ticket(
        repo,
        1,
        name="young",
        host="some-other-host",
        pid=1,
        seen_at=ts(clock.t - timedelta(minutes=TTL - 5)),
        rand="bbbbbbbbbbbb",
    )
    with pytest.raises(records_lock.Held) as e:
        acquire(repo, "n2", wait=0, clock=clock)
    assert e.value.ahead == 1 and young.exists()


def test_a_live_waiter_older_than_the_ttl_keeps_its_place_and_is_served_before_a_later_arrival(
    tmp_path, monkeypatch
):
    repo = make_repo(tmp_path)
    monkeypatch.chdir(repo.a)
    ttl = (
        3 / 60
    )  # three seconds: waiters wait past it, refreshing, with margin for a loaded machine
    blocker = plant_ticket(repo, 1, name="blocker", rand="eeeeeeeeeeee")
    got, places = [], {}

    def refresh_blocker():  # a live head that stays ahead for four seconds, longer than the ttl
        tmp = repo.common / "blocker.scratch"
        doc = json.loads(blocker.read_text("utf-8"))
        doc["seen_at"] = ts(datetime.now(UTC))
        tmp.write_text(json.dumps(doc) + "\n")
        os.replace(tmp, blocker)

    def taker(name):
        rec = records_lock.acquire(repo.common, repo.a, name, ttl, 20)
        got.append(name)
        places[name + "-at-grant"] = ticket_names(repo)
        time.sleep(0.3)
        records_lock.main(["release", "--token", rec["token"]])

    a = threading.Thread(target=taker, args=("early",))
    a.start()
    assert wait_for(lambda: len(ticket_names(repo)) == 2, 20)
    early_ticket = next(n for n in ticket_names(repo) if n != blocker.name)
    c = threading.Thread(target=taker, args=("late",))
    c.start()
    assert wait_for(lambda: len(ticket_names(repo)) == 3, 20)
    late_ticket = next(
        n for n in ticket_names(repo) if n not in (blocker.name, early_ticket)
    )
    end = time.monotonic() + 4.0
    while time.monotonic() < end:
        refresh_blocker()
        time.sleep(0.1)
    blocker.unlink()  # the head ahead of both leaves
    a.join(HANG_GUARD)
    c.join(HANG_GUARD)
    assert got == ["early", "late"], got
    assert late_ticket in places["early-at-grant"], (
        "the later arrival's ticket, refreshed by its polls, outlived the ttl: it kept its place"
    )
    assert ticket_names(repo) == []


def test_skewed_tickets_are_swept_and_never_reorder_the_live_ones(tmp_path, capsys):
    repo = make_repo(tmp_path)
    clock = Clock()
    plant_ticket(
        repo,
        1,
        name="future",
        seen_at=ts(clock.t + timedelta(minutes=10)),
        rand="aaaaaaaaaaaa",
    )
    plant_ticket(repo, 2, name="garbled", seen_at="not a time", rand="bbbbbbbbbbbb")
    small = plant_ticket(
        repo,
        3,
        name="stepped-back",
        seen_at=ts(clock.t + timedelta(seconds=30)),
        rand="cccccccccccc",
    )
    with pytest.raises(records_lock.Held) as e:
        acquire(repo, "n", wait=0, clock=clock)
    assert e.value.ahead == 1, "a clock step of less than a minute does not age it out"
    assert ticket_names(repo) == [small.name]
    err = capsys.readouterr().err
    assert "aaaaaaaaaaaa" in err and "bbbbbbbbbbbb" in err, err
    small.unlink()
    assert acquire(repo, "n", wait=0, clock=clock)["holder"] == "n"


def test_names_and_contents_that_are_not_the_record_are_not_swept_unless_old_regular_files(
    tmp_path,
):
    repo = make_repo(tmp_path)
    directory = repo.common / f"{TICKET_PREFIX}00000001-dddddddddddd"
    directory.mkdir()
    (directory / "keep").write_text("x")
    junk = repo.common / f"{TICKET_PREFIX}00000002-eeeeeeeeeeee"
    junk.write_text("hello\n")
    alien = repo.common / f"{TICKET_PREFIX}not-ours"
    alien.write_text("{}")
    old_alien = repo.common / f"{TICKET_PREFIX}00000003-ffffffffffff"
    old_alien.write_text("[1]")
    hour_ago = time.time() - 3 * 3600
    os.utime(old_alien, (hour_ago, hour_ago))
    os.utime(alien, (hour_ago, hour_ago))
    os.utime(directory, (hour_ago, hour_ago))
    rec = acquire(repo, "n", wait=0)
    assert rec["holder"] == "n", "none of them is a ticket, so none blocks"
    assert directory.is_dir() and (directory / "keep").exists()
    assert junk.exists() and alien.exists(), "young or not of the tool's name: kept"
    assert not old_alien.exists(), (
        "a regular file of the tool's name older than an hour"
    )


# ---------------------------------------------------------------------------------------------------- fairness, CLI
def test_a_head_that_times_out_behind_a_held_lock_serves_the_second_at_the_next_poll(
    tmp_path,
):
    repo = make_repo(tmp_path)
    plant_lock(repo)
    head = start_take(repo, "head", "--wait", 0.5)
    second = None
    try:
        assert wait_for(lambda: len(ticket_names(repo)) >= 1, 20), "no ticket"
        second = start_take(repo, "second", "--wait", 30)
        head.communicate(timeout=HANG_GUARD)
        assert head.returncode == 3
        assert wait_for(lambda: len(ticket_names(repo)) == 1, 20)
        repo.lock_file.unlink()
        out, err = second.communicate(timeout=HANG_GUARD)
    finally:
        reap(head, *([second] if second else []))
    assert second.returncode == 0, err
    assert json.loads(out)["holder"] == "second"
    assert ticket_names(repo) == []


def test_a_waiter_whose_ticket_vanishes_takes_a_new_place_at_the_back_and_is_served(
    tmp_path, capsys
):
    repo = make_repo(tmp_path)
    plant_lock(repo)
    clock = Clock()
    seen = {}

    def on_sleep(n):
        if n == 1:  # its own ticket is removed while it waits behind the held lock
            (seen["first"],) = ticket_names(repo)
            (repo.common / seen["first"]).unlink()
        elif n == 2:
            seen["then"] = ticket_names(repo)
            repo.lock_file.unlink()  # the holder releases

    clock.on_sleep = on_sleep
    rec = acquire(repo, "waiter", clock=clock)
    assert rec["holder"] == "waiter" and len(clock.sleeps) == 2
    assert len(seen["then"]) == 1 and seen["then"] != [seen["first"]], (
        "it took a new ticket"
    )
    assert "its ticket was gone" in capsys.readouterr().err
    assert ticket_names(repo) == []
