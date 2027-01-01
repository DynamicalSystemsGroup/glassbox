"""S0/WP22-U1 (R1, R6): the ACE's three-loopers test, arrival order, and the night replayed for gates and appenders.

Separate processes take, hold 0.2 s, release and at once take again. The tests assert ORDER (the order in which holders
acquired, read from a file each holder appends to while it holds the lock), never elapsed time; a 60 s hang guard turns
a deadlock into a failure. Each test runs on a throwaway repository under `tmp_path` and a HOME under `tmp_path`; the
real common directory and `~/.glassbox` are compared before and after the module.

Without the queue a later taker loses between holds, so these are red on the old lock (the late taker is refused when
its wait runs out, or waits past many holds).
"""

import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from queuehelpers import (
    HANG_GUARD,
    LOCK_NAME,
    LOCK_PY,
    TICKET_PREFIX,
    TOOLS,
    env_for,
    git,
    make_repo,
    take,
    taken,
    ticket_names,
    wait_for,
)

ROOT = Path(__file__).resolve().parents[4]
HOLD = 0.2
LATE_WAIT = 25  # a bound on the late taker, so a starved one is a failure in seconds, not a hang

# One driver for every process: `loop` takers keep taking until the stop file exists; `late` and `once` take once.
# kind `gate`: records_lock.acquire (or, before it exists, the old loop over attempt: what `take --wait` did);
# kind `append`: recordslib.append._take, as `append --wait` calls it; kind `cli`: `records_lock.py take --wait`.
DRIVER = textwrap.dedent(
    """
    import json, os, subprocess, sys, time
    tools, lockpy, order, stop, mode, kind, name, hold, late_wait = sys.argv[1:10]
    hold, late_wait = float(hold), float(late_wait)
    sys.path.insert(0, tools)
    import records_lock
    from recordslib import append

    top, common = records_lock.locate(os.getcwd())

    def note(text):
        fd = os.open(order, os.O_WRONLY | os.O_APPEND | os.O_CREAT)
        os.write(fd, (text + "\\n").encode())
        os.close(fd)

    def old_acquire(wait):
        deadline = time.monotonic() + wait
        while True:
            rec, seen = records_lock.attempt(common, top, name, 10.0)
            if rec is not None:
                return rec
            if time.monotonic() >= deadline:
                raise SystemExit("late taker starved: refused when its wait ran out")
            time.sleep(0.2)

    def take(wait):
        if kind == "append":
            return append._take(records_lock, common, top, append.Who(name), wait)
        if kind == "cli":
            r = subprocess.run(
                [sys.executable, lockpy, "take", "--as", name, "--ttl", "10", "--wait", str(wait)],
                capture_output=True, text=True,
            )
            if r.returncode != 0:
                raise SystemExit("cli take refused: " + r.stderr)
            return json.loads(r.stdout)
        if hasattr(records_lock, "acquire"):
            return records_lock.acquire(common, top, name, 10.0, wait)
        return old_acquire(wait)

    def release(rec):
        append._release(records_lock, common, rec["token"])

    # strict first in first out, seen from the holder: the helper's own ticket is noted as it is made, and on taking
    # the lock no ticket with a lower sequence number may still be in the queue (someone older would be overtaken)
    last = {}
    if hasattr(records_lock, "_new_ticket") and kind != "cli":
        _orig = records_lock._new_ticket

        def _noting(*a, **k):
            last["ticket"] = _orig(*a, **k)
            return last["ticket"]

        records_lock._new_ticket = _noting

    def fifo():
        if "ticket" not in last:
            return
        mine = int(last["ticket"].split(".q-")[1][:8])
        older = [
            n for n in os.listdir(common)
            if ".q-" in n and int(n.split(".q-")[1][:8]) < mine
        ]
        if older:
            note("FIFO-VIOLATION " + name + " overtook " + ",".join(sorted(older)))

    if mode == "loop":
        while True:
            rec = take(120)
            note("ACQ " + name)
            fifo()
            time.sleep(hold)
            note("REL " + name)
            release(rec)
            if os.path.exists(stop):
                break
    else:
        note("ARRIVE " + name)
        rec = take(late_wait if mode == "late" else 120)
        note("ACQ " + name)
        fifo()
        time.sleep(hold)
        note("REL " + name)
        release(rec)
    """
)


def footprint(base, common, home):
    """What in `common` and under `home` carries the path `base`: a ticket whose worktree is under it, a file naming it.

    Only this test run's own mark is sought (its temporary directory), so anything else that legitimately touches the
    real queue or `~/.glassbox` meanwhile (a real gate, the watchdog) is never a failure."""
    found = []
    base = str(base)
    for p in sorted(Path(common).glob(f"{TICKET_PREFIX}*")):
        try:
            rec = json.loads(p.read_bytes())
        except (OSError, ValueError):
            continue
        if isinstance(rec, dict) and str(rec.get("worktree", "")).startswith(base):
            found.append(str(p))
    home = Path(home)
    if home.is_dir():
        needle = base.encode()
        for p in sorted(home.rglob("*")):
            try:
                if p.is_file() and needle in p.read_bytes():
                    found.append(str(p))
            except OSError:
                continue  # unreadable, or gone between the listing and the read
    return found


@pytest.fixture(scope="module", autouse=True)
def real_state_keeps_no_mark_of_this_run(tmp_path_factory):
    """S0/WP22-R6: no test of the package writes the real queue or `~/.glassbox`: none holds this run's temp path."""
    yield
    common = Path(git(ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    left = footprint(
        tmp_path_factory.getbasetemp().resolve(), common, Path.home() / ".glassbox"
    )
    assert left == [], f"a test left its mark in the real queue or ~/.glassbox: {left}"


def test_the_footprint_check_fails_when_a_test_did_leave_its_mark(tmp_path):
    common, home = tmp_path / "common", tmp_path / "home"
    (common).mkdir()
    (home / "spool").mkdir(parents=True)
    base = tmp_path / "run-base"
    other = tmp_path / "someone-elses-run"
    ticket = {
        "name": "x",
        "worktree": f"{other}/wt",
        "pid": 1,
        "host": "h",
        "seen_at": "t",
    }
    (common / f"{TICKET_PREFIX}00000001-aaaaaaaaaaaa").write_text(json.dumps(ticket))
    (home / "spool" / "other.json").write_text(f"{other}")
    (home / "binary").write_bytes(b"\xff\x00\xfe")
    assert footprint(base, common, home) == [], "what is not this run's is ignored"
    leak = {**ticket, "worktree": f"{base}/wt-a"}
    (common / f"{TICKET_PREFIX}00000002-bbbbbbbbbbbb").write_text(json.dumps(leak))
    (home / "spool" / "mine.json").write_text(f"worktree {base}/x")
    found = footprint(base, common, home)
    assert len(found) == 2 and any("00000002" in f for f in found)
    assert any(f.endswith("mine.json") for f in found)


class Crowd:
    def __init__(self, tmp_path):
        self.repo = make_repo(tmp_path)
        self.order = tmp_path / "order.txt"
        self.order.write_text("")
        self.stop = tmp_path / "stop"
        self.driver = tmp_path / "driver.py"
        self.driver.write_text(DRIVER, encoding="utf-8")
        self.procs = []
        self.env = env_for(tmp_path)

    def start(self, mode, kind, name, hold=HOLD):
        p = subprocess.Popen(
            [
                sys.executable,
                str(self.driver),
                str(TOOLS),
                str(LOCK_PY),
                str(self.order),
                str(self.stop),
                mode,
                kind,
                name,
                str(hold),
                str(LATE_WAIT),
            ],
            cwd=str(self.repo.a),
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.procs.append(p)
        return p

    def lines(self):
        return self.order.read_text().splitlines()

    def finish(self):
        self.stop.touch()
        for p in self.procs:
            if p.poll() is None:
                try:
                    p.wait(timeout=HANG_GUARD)
                except subprocess.TimeoutExpired:
                    p.kill()

    def cleanup(self):
        for p in self.procs:
            if p.poll() is None:
                p.kill()
            p.communicate()


def between(lines, name):
    """The acquisitions of others between `name`'s arrival and its own acquisition."""
    i = lines.index(f"ARRIVE {name}")
    j = lines.index(f"ACQ {name}", i)
    return [x for x in lines[i:j] if x.startswith("ACQ ")]


def wait_for_late_ticket(crowd, late):
    """(tickets ahead of the late taker, lines of the order file, owners of the tickets, the lock's holder) as its
    ticket appears; None if it never shows.

    Tickets are read first and the lines after, so an acquisition by one of those ahead is counted or was before the
    snapshot, never missed. The one taker that holds the lock at that moment has no ticket and may not yet have noted
    its `ACQ` (it notes after taking): `owners` and `holder` let the caller tell that one from a taker that overtook.
    None also when the taker was served before it could be seen (nothing ahead to measure)."""
    repo = crowd.repo

    def owner_of(n):
        try:
            rec = json.loads((repo.common / n).read_text("utf-8"))
        except (OSError, ValueError):
            return None
        return str(rec.get("name", ""))

    def mine():
        for n in ticket_names(repo):
            if (owner_of(n) or "").endswith("late"):
                return n
        return None

    def holder():
        try:
            return str(json.loads(repo.lock_file.read_text("utf-8")).get("holder", ""))
        except (OSError, ValueError):
            return ""

    box = {}

    def seen():
        box["late"] = mine()
        if box["late"]:
            box["names"] = ticket_names(repo)
            box["owners"] = [owner_of(n) or "" for n in box["names"]]
            box["lines"] = len(crowd.lines())
            box["holder"] = holder()
        return bool(box["late"]) or late.poll() is not None

    wait_for(seen, 30, every=0.005)
    if not box.get("late"):
        return None
    return (
        box["names"].index(box["late"]),
        box["lines"],
        box["owners"],
        box["holder"],
    )


def acquisitions_after_the_snapshot(lines, snap):
    """The `ACQ` lines after the snapshot and before the late taker's own, less a holder whose note was in flight.

    The taker that held the lock when the late ticket appeared is in nobody's queue, and a loaded machine can delay
    its `ACQ` note past the snapshot of the order file. It is that one, and no other, that is not counted: the first
    acquisition noted after the snapshot, by a taker with no ticket in the queue then, that the lock file showed as the
    holder, and whose every take noted before the snapshot has its `REL` note (the driver notes `REL` before it
    releases): so the take it holds is one whose `ACQ` the snapshot could not have seen. A holder with a noted `ACQ` it
    has not released already had its note in the file: a second `ACQ` by it, past the queue, is a barge and is counted,
    as is any other taker without a ticket."""
    _ahead, seen_lines, owners, holder = snap
    before = lines[:seen_lines]
    after = [x for x in lines[seen_lines:] if x.startswith("ACQ ")]
    after = after[: after.index("ACQ late")]
    if after:
        who = after[0].split(" ", 1)[1]
        in_flight = before.count(f"ACQ {who}") == before.count(f"REL {who}")
        if (
            who != "late"
            and holder.endswith(who)
            and not any(o.endswith(who) for o in owners)
            and in_flight
        ):
            after = after[1:]
    return after


def serve_a_late_taker(tmp_path, loopers, late_kind):
    crowd = Crowd(tmp_path)
    try:
        for kind, name in loopers:
            crowd.start("loop", kind, name)
        assert wait_for(lambda: len(crowd.lines()) >= 6, 30), (
            "the loopers never got going"
        )
        late = crowd.start("late", late_kind, "late")
        snap = wait_for_late_ticket(
            crowd, late
        )  # (tickets ahead at arrival, lines then)
        _out, err = late.communicate(timeout=HANG_GUARD)
        lines = crowd.lines()
        assert late.returncode == 0, f"the late taker was starved: {err.strip()}"
        # The bound counts from the moment the late taker has a ticket, the moment it is in the queue at all: what
        # the others took between its `ARRIVE` note and its ticket is start-up time (a process, for `cli`), which a
        # loaded machine stretches, and which no order of the queue covers. Served before its ticket was seen: from
        # the note, as there is nothing to anchor on.
        ahead = (
            between(lines, "late")
            if snap is None
            else acquisitions_after_the_snapshot(lines, snap)
        )
        assert len(ahead) <= len(loopers), (
            f"the late taker waited for {len(ahead)} acquisitions, more than the {len(loopers)} takers in the "
            f"queue ahead of it: {ahead}"
        )
        if (
            snap is not None
        ):  # the scope's bound: no more than the tickets ahead of it when it arrived
            queued = snap[0]
            after = ahead
            assert len(after) <= queued, (
                f"{queued} ticket(s) were ahead of the late taker at its arrival, yet {len(after)} acquisitions "
                f"came before its own: {after}"
            )
        crowd.finish()
        for p in crowd.procs:
            assert p.returncode == 0, p.communicate()[1]
        overtaken = [x for x in crowd.lines() if x.startswith("FIFO-VIOLATION")]
        assert overtaken == [], (
            f"a taker took the lock past an older ticket: {overtaken}"
        )
        assert ticket_names(crowd.repo) == [], (
            "every ticket is gone when its taker has exited"
        )
        assert not (crowd.repo.common / LOCK_NAME).exists()
    finally:
        crowd.cleanup()


@pytest.mark.parametrize("repeat", range(20))
def test_three_loopers_do_not_starve_a_late_append_taker(tmp_path, repeat):
    """The ACE's own test (S0/WP22-R1): three takers looping on the lock, and an `append --wait` caller arriving late."""
    serve_a_late_taker(
        tmp_path,
        [("gate", "looper-1"), ("gate", "looper-2"), ("gate", "looper-3")],
        "append",
    )


def test_the_night_replayed_gates_back_to_back_beside_appenders_and_a_late_gate_run(
    tmp_path,
):
    """S0/WP22-R1 validation: gates and appenders looping, then a late `merge_gate`-style `take --wait`."""
    serve_a_late_taker(
        tmp_path,
        [
            ("gate", "merge-gate-1"),
            ("gate", "merge-gate-2"),
            ("append", "auditor"),
            ("append", "python-developer"),
        ],
        "cli",
    )


def test_six_waiting_takers_are_served_in_exactly_the_order_of_their_arrival(tmp_path):
    crowd = Crowd(tmp_path)
    repo = crowd.repo
    doc = taken(take(repo.a, "holder", "--ttl", "10"))
    try:
        for k in range(6):
            crowd.start("once", "cli", f"t{k}", hold=0.05)
            wait_for(lambda k=k: len(ticket_names(repo)) >= k + 1, 5)
        tickets = sorted(ticket_names(repo))
        assert len(tickets) == 6, f"six waiters, six tickets: {tickets}"
        by_seq = [
            json.loads((repo.common / t).read_text("utf-8"))["name"] for t in tickets
        ]
        assert by_seq == [f"t{k}" for k in range(6)], (
            "the tickets' sequence numbers follow the arrival"
        )
        released = subprocess.run(
            [sys.executable, str(LOCK_PY), "release", "--token", doc["token"]],
            cwd=str(repo.a),
            env=crowd.env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert released.returncode == 0, released.stderr
        for p in crowd.procs:
            p.wait(timeout=HANG_GUARD)
        got = [x.split()[1] for x in crowd.lines() if x.startswith("ACQ ")]
        assert got == [f"t{k}" for k in range(6)], f"served out of order: {got}"
        assert ticket_names(repo) == []
    finally:
        crowd.cleanup()


# ------------------------------------------------------------- the count of acquisitions after the snapshot, itself
OWNERS = [
    "looper-2",
    "looper-3",
    "late",
]  # the tickets at the snapshot; looper-1 holds the lock, with none


def test_a_holders_note_in_flight_at_the_snapshot_is_not_counted():
    lines = ["ARRIVE late", "ACQ looper-1", "ACQ looper-2", "ACQ looper-3", "ACQ late"]
    snap = (
        2,
        1,
        OWNERS,
        "looper-1",
    )  # the snapshot saw the order file before looper-1 noted its take
    assert acquisitions_after_the_snapshot(lines, snap) == [
        "ACQ looper-2",
        "ACQ looper-3",
    ]


def test_a_second_take_in_flight_after_a_noted_release_is_not_counted():
    lines = [
        "ACQ looper-1",
        "REL looper-1",
        "ARRIVE late",
        "ACQ looper-1",
        "ACQ looper-2",
        "ACQ looper-3",
        "ACQ late",
    ]
    snap = (
        2,
        3,
        OWNERS,
        "looper-1",
    )  # released, and taken again before the late ticket: the note not yet written
    assert len(acquisitions_after_the_snapshot(lines, snap)) == 2


def test_a_holder_that_released_and_took_the_lock_again_past_the_queue_is_counted():
    """The holder's note was already in the file at the snapshot, and it has no ticket: a second take is a barge."""
    lines = [
        "ARRIVE late",
        "ACQ looper-1",
        "ACQ looper-1",
        "ACQ looper-2",
        "ACQ looper-3",
        "ACQ late",
    ]
    snap = (2, 2, OWNERS, "looper-1")
    after = acquisitions_after_the_snapshot(lines, snap)
    assert after == ["ACQ looper-1", "ACQ looper-2", "ACQ looper-3"]
    assert len(after) > snap[0], (
        "three acquisitions came before the late one, two were ahead of it"
    )


def test_a_taker_without_a_ticket_that_is_not_the_holder_is_counted():
    lines = ["ARRIVE late", "ACQ looper-1", "ACQ looper-4", "ACQ late"]
    assert len(acquisitions_after_the_snapshot(lines, (2, 2, OWNERS, "looper-1"))) == 1
