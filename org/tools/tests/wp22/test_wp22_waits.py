"""S0/WP22-U3 (R5): the lock wait is measured per taker, locally, in a file beside the lock; `waits` reads it.

Every test runs on a throwaway repository under `tmp_path` and a fake clock (`acquire` takes `now`, `sleep` and
`monotonic`), so nothing waits for real and the real common directory, lock and queue are never touched. The real window
of merges is measured later; here the waits are planted. Written first: without the measure every test here is red.
"""

import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from queuehelpers import (
    LOCK_NAME,
    LOCK_PY,
    TOOLS,
    Clock,
    env_for,
    make_repo,
    plant_lock,
    plant_ticket,
    records_lock,
    take,
    ticket_names,
)

WAITS_NAME = "lock-waits.jsonl"
TTL = 10


def user_dir():
    """The per-user directory the conftest points at a temporary place (the spool's own setting, its parent)."""
    return Path(os.environ["GLASSBOX_SPOOL_DIR"]).parent


def measure():
    return user_dir() / WAITS_NAME


FIELDS = {
    "n",
    "ts",
    "taker",
    "kind",
    "wait_seconds",
    "position",
    "holder",
    "outcome",
}


def acquire(repo, name="t", wait=30, clock=None, **kw):
    clock = clock or Clock()
    return records_lock.acquire(
        repo.common, repo.a, name, TTL, wait, **clock.kwargs, **kw
    )


def lines(repo):
    path = measure()
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text("utf-8").splitlines()]


def plant_waits(repo, rows):
    """Write the measure file by hand: one line per row (a dict with at least kind, wait_seconds, outcome)."""
    out = []
    for i, r in enumerate(rows, start=1):
        doc = {
            "n": i,
            "ts": "2027-01-10T12:00:00Z",
            "taker": r.get("taker", "pm"),
            "kind": r["kind"],
            "wait_seconds": r["wait_seconds"],
            "position": r.get("position", 0),
            "holder": r.get("holder"),
            "outcome": r.get("outcome", "acquired"),
        }
        out.append(json.dumps(doc))
    measure().write_text("\n".join(out) + "\n", encoding="utf-8")


def listing_without_waits(repo):
    return sorted(p.name for p in repo.common.iterdir())


# ------------------------------------------------------------------------------------------------------- the lines
def test_a_take_that_waits_behind_a_holder_writes_one_acquired_line_with_its_position_and_wait(
    tmp_path,
):
    repo = make_repo(tmp_path)
    plant_lock(repo, holder="busy-pm", age_minutes=0.1)
    plant_ticket(repo, 1, name="ahead", rand="aaaaaaaaaaaa")
    clock = Clock()
    held_for = 0.6  # three polls of 0.2 s on the fake clock

    def on_sleep(n):
        if n == 1:
            (repo.common / ticket_names(repo)[0]).unlink()  # the one ahead leaves
        if n == 3:
            repo.lock_file.unlink()  # the holder releases

    clock.on_sleep = on_sleep
    acquire(repo, "merge-gate", clock=clock)
    (line,) = lines(repo)
    assert set(line) == FIELDS
    assert line["outcome"] == "acquired" and line["kind"] == "merge-gate"
    assert line["taker"] == "merge-gate" and line["position"] == 1
    assert line["holder"] == "busy-pm"
    assert line["wait_seconds"] >= held_for - 1e-6
    assert line["n"] == 1


def test_a_taker_that_gives_up_by_timeout_writes_a_gave_up_line_and_its_ticket_is_gone(
    tmp_path,
):
    repo = make_repo(tmp_path)
    plant_lock(repo, holder="busy-pm", age_minutes=0.1)
    clock = Clock()
    with pytest.raises(records_lock.Held):
        acquire(repo, "append --as S0", wait=1.0, clock=clock)
    (line,) = lines(repo)
    assert line["outcome"] == "gave-up" and line["kind"] == "append"
    assert line["holder"] == "busy-pm" and line["position"] == 0
    assert line["wait_seconds"] >= 1.0 - 1e-6
    assert ticket_names(repo) == []


def test_an_immediate_take_writes_position_0_and_no_holder(tmp_path):
    repo = make_repo(tmp_path)
    acquire(repo, "someone")
    (line,) = lines(repo)
    assert line["position"] == 0 and line["holder"] is None
    assert line["outcome"] == "acquired" and line["kind"] == "other"
    assert line["wait_seconds"] >= 0


def test_take_without_wait_refused_at_once_is_a_gave_up_line_of_zero_wait(tmp_path):
    repo = make_repo(tmp_path)
    plant_lock(repo, holder="busy-pm", age_minutes=0.1)
    r = take(repo.a, "merge-gate", "--ttl", TTL)
    assert r.code == 3, r.text
    (line,) = lines(repo)
    assert line["outcome"] == "gave-up" and line["kind"] == "merge-gate"
    assert 0 <= line["wait_seconds"] < 5


@pytest.mark.parametrize(
    "name, kind",
    [
        ("merge-gate", "merge-gate"),
        ("append --as S0-gate", "append"),
        ("append", "append"),
        ("S0-pm", "other"),
        ("watchdog", "other"),
    ],
)
def test_the_kind_comes_from_the_name_the_caller_gives(tmp_path, name, kind):
    repo = make_repo(tmp_path)
    acquire(repo, name)
    (line,) = lines(repo)
    assert line["kind"] == kind and line["taker"] == name


def test_ts_is_utc_and_not_later_than_the_clock_plus_5_seconds(tmp_path):
    repo = make_repo(tmp_path)
    clock = Clock()
    acquire(repo, "merge-gate", clock=clock)
    (line,) = lines(repo)
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", line["ts"])
    got = records_lock.parse_ts(line["ts"])
    assert got is not None and got.tzinfo is not None
    assert got <= clock.now() + timedelta(seconds=5)
    assert got >= clock.start - timedelta(seconds=5)


def test_the_sequence_number_is_one_more_than_the_last_lines(tmp_path):
    repo = make_repo(tmp_path)
    plant_waits(repo, [{"kind": "other", "wait_seconds": 0.0}] * 3)
    rec = acquire(repo, "one")
    repo.lock_file.unlink()
    assert rec["holder"] == "one"
    acquire(repo, "two")
    assert [x["n"] for x in lines(repo)] == [1, 2, 3, 4, 5]


def test_an_unwritable_measure_file_leaves_the_take_succeeding_with_a_note_on_stderr(
    tmp_path, capsys
):
    repo = make_repo(tmp_path)
    measure().mkdir()  # the name cannot be opened as a file
    rec = acquire(repo, "merge-gate")
    assert rec["holder"] == "merge-gate" and repo.lock_file.exists()
    err = capsys.readouterr().err
    assert "merge-lock" in err and "wait" in err.lower(), err
    assert ticket_names(repo) == []


def test_a_planted_file_of_10500_lines_is_cut_to_10000_with_n_continuing(tmp_path):
    repo = make_repo(tmp_path)
    plant_waits(repo, [{"kind": "other", "wait_seconds": 0.0}] * 10500)
    acquire(repo, "merge-gate")
    got = lines(repo)
    assert len(got) == 10000
    assert got[-1]["n"] == 10501 and got[-1]["taker"] == "merge-gate"
    assert got[0]["n"] == 10501 - 9999
    assert [x["n"] for x in got] == list(range(got[0]["n"], 10502))


def test_nothing_tracked_is_written_by_a_taker(tmp_path):
    repo = make_repo(tmp_path)
    r = take(repo.a, "merge-gate", "--ttl", TTL)
    assert r.code == 0, r.text
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=str(repo.a),
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert status == ""
    assert measure().is_file()
    assert (
        repo.common.name == ".git"
    )  # the file is in the per-user directory, never in a tree


# ------------------------------------------------------------------------------- where the measure file lives
def test_the_measure_file_lands_in_the_per_user_directory_and_not_in_the_common_directory(
    tmp_path,
):
    repo = make_repo(tmp_path)
    before = listing_without_waits(repo)
    r = take(repo.a, "merge-gate", "--ttl", TTL)
    assert r.code == 0, r.text
    assert measure().is_file() and len(lines(repo)) == 1
    assert measure().parent == Path(os.environ["GLASSBOX_SPOOL_DIR"]).parent
    assert sorted(set(listing_without_waits(repo)) - set(before)) == [LOCK_NAME]
    assert not list(tmp_path.resolve().rglob("*waits*")), (
        "no copy in a tree or the repository"
    )
    assert not list(repo.common.glob("*lock-waits*"))


def test_two_worktrees_of_one_user_share_one_measure(tmp_path):
    repo = make_repo(tmp_path)
    acquire(repo, "merge-gate")
    repo.lock_file.unlink()
    records_lock.acquire(
        repo.common, repo.b, "append --as S0", TTL, 1, **Clock().kwargs
    )
    assert [x["n"] for x in lines(repo)] == [1, 2]


def test_the_tests_point_the_directory_at_a_temporary_place_and_the_real_one_is_untouched(
    tmp_path,
):
    real = Path(os.path.expanduser("~")) / ".glassbox" / WAITS_NAME
    real_common = Path(
        subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=str(TOOLS),
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    )
    before = real.read_bytes() if real.exists() else None
    assert measure() != real and real.parent not in measure().parents
    repo = make_repo(tmp_path)
    acquire(repo, "merge-gate")
    take(repo.b, "merge-gate", "--ttl", TTL)
    after = real.read_bytes() if real.exists() else None
    assert after == before, "the real per-user measure file is not touched"
    assert not (real_common / WAITS_NAME).exists(), "none in the real common directory"


def test_a_per_user_directory_that_cannot_be_made_is_a_note_and_the_take_succeeds(
    tmp_path, monkeypatch, capsys
):
    blocker = tmp_path / "a-file"
    blocker.write_text("x")
    monkeypatch.setenv("GLASSBOX_SPOOL_DIR", str(blocker / "sub" / "spool"))
    repo = make_repo(tmp_path)
    rec = acquire(repo, "merge-gate")
    assert rec["holder"] == "merge-gate"
    assert "wait measure" in capsys.readouterr().err
    assert ticket_names(repo) == []


def test_a_missing_per_user_directory_is_made(tmp_path, monkeypatch):
    monkeypatch.setenv("GLASSBOX_SPOOL_DIR", str(tmp_path / "fresh" / "dir" / "spool"))
    repo = make_repo(tmp_path)
    acquire(repo, "merge-gate")
    assert (tmp_path / "fresh" / "dir" / WAITS_NAME).is_file()


def test_a_gave_up_leaves_the_common_directory_as_it_was_and_its_line_only_in_the_user_directory(
    tmp_path,
):
    repo = make_repo(tmp_path)
    plant_lock(repo)
    before = listing_without_waits(repo)
    user_before = sorted(p.name for p in user_dir().iterdir())
    with pytest.raises(records_lock.Held):
        acquire(repo, "head", wait=0.5)
    assert listing_without_waits(repo) == before, "no ticket, no temporary, no measure"
    assert user_before == [] or user_before == [WAITS_NAME]
    assert sorted(p.name for p in user_dir().iterdir()) == [WAITS_NAME]
    assert [x["outcome"] for x in lines(repo)] == ["gave-up"]


# ------------------------------------------------------------------------------------- the review's fix round
def test_n_continues_across_the_cut_in_two_takes_around_it(tmp_path):
    repo = make_repo(tmp_path)
    plant_waits(repo, [{"kind": "other", "wait_seconds": 0.0}] * 10500)
    acquire(repo, "merge-gate")
    repo.lock_file.unlink()
    acquire(repo, "append --as S0")
    got = lines(repo)
    assert len(got) == 10000
    assert [x["n"] for x in got[-2:]] == [10501, 10502]
    assert [x["n"] for x in got] == list(range(10503 - 10000, 10503))


def test_the_line_is_written_after_the_ticket_is_removed(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    seen = {}
    real = records_lock.write_wait

    def spy(directory, line):
        seen["tickets"] = ticket_names(repo)
        seen["lock_held"] = repo.lock_file.exists()
        return real(directory, line)

    monkeypatch.setattr(records_lock, "write_wait", spy)
    acquire(repo, "merge-gate")
    assert seen["tickets"] == [], "the ticket is gone before the measure is written"
    assert seen["lock_held"], "and the lock is already ours"


def test_the_cut_fsyncs_its_temporary_file_before_the_rename(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    plant_waits(repo, [{"kind": "other", "wait_seconds": 0.0}] * 10500)
    order = []
    real_fsync, real_replace, real_write = os.fsync, os.replace, records_lock.write_wait
    started = []

    def spy(directory, line):
        started.append(1)  # only what happens inside the measure's own write counts
        return real_write(directory, line)

    monkeypatch.setattr(records_lock, "write_wait", spy)
    monkeypatch.setattr(
        records_lock.os,
        "fsync",
        lambda fd: (started and order.append("fsync"), real_fsync(fd))[1],
    )
    monkeypatch.setattr(
        records_lock.os,
        "replace",
        lambda a, b: (order.append("replace"), real_replace(a, b))[1],
    )
    acquire(repo, "merge-gate")
    assert "fsync" in order and order.index("fsync") < order.index("replace"), order


def test_a_temporary_file_left_by_a_crash_is_swept_when_old_and_kept_when_fresh(
    tmp_path,
):
    repo = make_repo(tmp_path)
    old = user_dir() / f"{WAITS_NAME}.tmp-111-aaaaaaaaaaaa"
    fresh = user_dir() / f"{WAITS_NAME}.tmp-222-bbbbbbbbbbbb"
    for p in (old, fresh):
        p.write_text("half a cut\n")
    two_days = datetime.now(UTC).timestamp() - 2 * 86400
    os.utime(old, (two_days, two_days))
    acquire(repo, "merge-gate")
    assert not old.exists() and fresh.exists()


def test_an_interrupt_while_the_measure_is_written_releases_the_lock_and_propagates(
    tmp_path, monkeypatch
):
    repo = make_repo(tmp_path)

    def boom(directory, line):
        raise KeyboardInterrupt

    monkeypatch.setattr(records_lock, "write_wait", boom)
    with pytest.raises(KeyboardInterrupt):
        acquire(repo, "merge-gate")
    assert not repo.lock_file.exists(), "a measure failure never leaves the lock held"
    assert ticket_names(repo) == []


def test_an_error_while_the_measure_is_written_is_a_note_and_the_take_stands(
    tmp_path, monkeypatch, capsys
):
    repo = make_repo(tmp_path)

    def boom(directory, line):
        raise RuntimeError("surprise")

    monkeypatch.setattr(records_lock, "write_wait", boom)
    rec = acquire(repo, "merge-gate")
    assert rec["holder"] == "merge-gate" and repo.lock_file.exists()
    assert "wait measure" in capsys.readouterr().err


@pytest.mark.parametrize("size, expected", [(20, 19.0), (30, 29.0), (21, 20.0)])
def test_p95_is_the_nearest_rank_where_floor_and_ceil_differ(tmp_path, size, expected):
    repo = make_repo(tmp_path)
    plant_waits(
        repo, [{"kind": "append", "wait_seconds": float(i)} for i in range(1, size + 1)]
    )
    r = run_waits(repo)
    assert r.returncode == 0, r.stderr
    assert f"p95 {expected} s" in r.stdout, r.stdout


# ------------------------------------------------------------------------- one setting for the per-user directory
def _spool_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "spool_for_dir", TOOLS / "recordslib" / "spool.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize(
    "env",
    [
        {},
        {"GLASSBOX_SPOOL_DIR": "/somewhere/else/spool"},
        {"GLASSBOX_SPOOL_DIR": "~/custom/spool"},
        {"GLASSBOX_SPOOL_DIR": "relative/spool"},
    ],
)
def test_the_lock_helper_and_the_spool_find_the_same_directory(env):
    sp = _spool_module()
    heartbeat = Path(os.path.expanduser("~/.glassbox/watchdog-last-run"))
    assert records_lock.measure_dir(env) == sp.resolve_dir(None, env, heartbeat).parent


def test_a_relative_setting_is_made_absolute_the_same_way_for_both():
    sp = _spool_module()
    env = {"GLASSBOX_SPOOL_DIR": "rel/spool"}
    mine = records_lock.measure_dir(env)
    assert mine.is_absolute() and mine == Path(os.path.abspath("rel"))
    heartbeat = Path("/x/.glassbox/watchdog-last-run")
    assert sp.resolve_dir(None, env, heartbeat).is_absolute()


# ----------------------------------------------------------------------------------------------------- the command
def hand(xs, q):
    """The q-quantile by hand: the median is the mean of the two middle values for an even count; p95 is the
    nearest rank, the ceil(0.95 n)-th smallest."""
    xs = sorted(xs)
    if q == 0.5:
        m = len(xs) // 2
        return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2
    import math

    return xs[math.ceil(q * len(xs)) - 1]


def run_waits(repo, *extra):
    return subprocess.run(
        [sys.executable, str(LOCK_PY), "waits", *extra],
        cwd=str(repo.a),
        env=env_for(repo.main.parent),
        capture_output=True,
        text=True,
        check=False,
    )


def test_waits_prints_per_kind_the_count_median_p95_max_and_gave_ups(tmp_path):
    repo = make_repo(tmp_path)
    gate = [0.5, 1.0, 2.0, 4.0]
    appends = [float(i) for i in range(1, 21)]  # twenty: p95 is the 19th
    rows = [{"kind": "merge-gate", "wait_seconds": w} for w in gate]
    rows += [{"kind": "append", "wait_seconds": w} for w in appends]
    rows += [
        {"kind": "append", "wait_seconds": 30.0, "outcome": "gave-up"},
        {"kind": "other", "wait_seconds": 0.0},
    ]
    plant_waits(repo, rows)
    before = measure().read_bytes()
    r = run_waits(repo)
    assert r.returncode == 0, r.stderr
    by_kind = {}
    for row in r.stdout.splitlines():
        m = re.match(
            r"(?P<kind>[a-z-]+): count (?P<count>\d+), median (?P<median>[\d.]+) s, "
            r"p95 (?P<p95>[\d.]+) s, max (?P<max>[\d.]+) s, gave-up (?P<gave>\d+)$",
            row.strip(),
        )
        assert m, f"unparsed line: {row!r}"
        by_kind[m["kind"]] = m
    assert set(by_kind) == {"merge-gate", "append", "other"}
    g = by_kind["merge-gate"]
    assert int(g["count"]) == 4 and int(g["gave"]) == 0
    assert float(g["median"]) == pytest.approx(hand(gate, 0.5), abs=1e-3)
    assert float(g["p95"]) == pytest.approx(hand(gate, 0.95), abs=1e-3)
    assert float(g["max"]) == 4.0
    a = by_kind["append"]
    allw = [*appends, 30.0]
    assert int(a["count"]) == 21 and int(a["gave"]) == 1
    assert float(a["median"]) == pytest.approx(hand(allw, 0.5), abs=1e-3)
    assert float(a["p95"]) == pytest.approx(hand(allw, 0.95), abs=1e-3)
    assert float(a["max"]) == 30.0
    assert measure().read_bytes() == before, "waits is read-only"


def test_waits_since_keeps_only_the_lines_from_that_time(tmp_path):
    repo = make_repo(tmp_path)
    t0 = datetime(2027, 1, 10, 12, 0, 0, tzinfo=UTC)
    rows = []
    for i, w in enumerate([1.0, 2.0, 3.0]):
        rows.append(
            {
                "n": i + 1,
                "ts": (t0 + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "taker": "pm",
                "kind": "append",
                "wait_seconds": w,
                "position": 0,
                "holder": None,
                "outcome": "acquired",
            }
        )
    measure().write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
    r = run_waits(repo, "--since", "2027-01-10T13:00:00Z")
    assert r.returncode == 0, r.stderr
    assert "count 2" in r.stdout and "max 3.0" in r.stdout, r.stdout
    bad = run_waits(repo, "--since", "not a time")
    assert bad.returncode == 2


def test_waits_over_no_file_says_so_and_exits_0(tmp_path):
    repo = make_repo(tmp_path)
    r = run_waits(repo)
    assert r.returncode == 0, r.stderr
    assert "no waits" in r.stdout.lower()


def test_the_tool_module_names_the_measure_file_and_keeps_the_last_10000_lines():
    assert records_lock.WAITS_NAME == WAITS_NAME
    assert records_lock.WAITS_KEEP == 10000
    assert TOOLS.name == "tools"
