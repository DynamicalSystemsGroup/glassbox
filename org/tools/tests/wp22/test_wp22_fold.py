"""S0/WP22-U3 (R5, R7): the merge gate folds the local waits into `ops/logs/lock-waits.jsonl` through the spool.

The fold is made by the gate's drain from the measure file's lines above the last folded `n` (recorded in the log's last
line), queued as a `lock-wait-summary` request and applied through `records.py append`'s own library path, in process,
with the gate's lock token. Every test runs on a throwaway repository under `tmp_path` and a HOME under it; the real lock,
spool, measure file and logs are never touched. Written first: without the fold and the log's shared files every test is red.
"""

import glob
import importlib.util
import io
import json
import math
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path

import yaml
from queuehelpers import TOOLS, make_repo, plant_lock

ROOT = TOOLS.parents[1]
LOG = "ops/logs/lock-waits.jsonl"
WAITS_NAME = "lock-waits.jsonl"  # in the per-user directory, beside the spool
TOKEN = "planted-gate-token"
DATA = (
    "org/records.yaml",
    "org/gates.yaml",
    "org/signals.yaml",
    "org/lifecycle.yaml",
    "ops/limits.yaml",
)
KIND = "lock-wait-summary"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def gate_module():
    if str(TOOLS) not in sys.path:
        sys.path.insert(0, str(TOOLS))
    return load("merge_gate_under_test", TOOLS / "merge_gate.py")


def copy_records_tree(top):
    for rel in DATA:
        dst = Path(top) / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, dst)
    shutil.copytree(ROOT / "org" / "schemas", Path(top) / "org" / "schemas")


class Setup:
    def __init__(self, tmp_path):
        self.repo = make_repo(tmp_path)
        self.top = self.repo.a
        copy_records_tree(self.top)
        plant_lock(self.repo, holder="merge-gate", token=TOKEN, age_minutes=0.1)
        self.spool = Path(tmp_path).resolve() / "home" / ".glassbox" / "spool"
        self.gate = gate_module()
        self.waits = self.spool.parent / WAITS_NAME
        self.waits.parent.mkdir(parents=True, exist_ok=True)

    def plant(self, rows, start=1):
        """Append measure lines n = start.. as the helper would have written them."""
        with open(self.waits, "a", encoding="utf-8") as f:
            for i, r in enumerate(rows, start=start):
                doc = {
                    "n": i,
                    "ts": r.get("ts", "2027-01-10T12:00:00Z"),
                    "taker": r.get("taker", "pm"),
                    "kind": r["kind"],
                    "wait_seconds": r["wait_seconds"],
                    "position": r.get("position", 0),
                    "holder": r.get("holder"),
                    "outcome": r.get("outcome", "acquired"),
                }
                f.write(json.dumps(doc) + "\n")

    def fold(self, now=None, delete=True):
        """One drain; as the gate does after its push, the applied request files are then deleted (`delete`)."""
        changed, applied = self.gate.fold_waits(self.top, TOKEN, self.spool, now=now)
        if delete and applied:
            load("spool_for_delete", TOOLS / "recordslib" / "spool.py").delete(
                self.spool, applied
            )
        return changed, applied

    def log(self):
        p = self.top / LOG
        if not p.exists():
            return []
        return [json.loads(x) for x in p.read_text("utf-8").splitlines()]

    def requests(self):
        return (
            sorted(self.spool.glob(f"*-{KIND}-*.json")) if self.spool.exists() else []
        )


SIX = [
    {"kind": "merge-gate", "wait_seconds": 1.0, "ts": "2027-01-10T12:00:01Z"},
    {"kind": "merge-gate", "wait_seconds": 3.0, "ts": "2027-01-10T12:00:02Z"},
    {"kind": "merge-gate", "wait_seconds": 8.0, "ts": "2027-01-10T12:00:03Z"},
    {"kind": "append", "wait_seconds": 0.5, "ts": "2027-01-10T12:00:04Z"},
    {"kind": "append", "wait_seconds": 2.5, "ts": "2027-01-10T12:00:05Z"},
    {
        "kind": "append",
        "wait_seconds": 30.0,
        "outcome": "gave-up",
        "ts": "2027-01-10T12:00:06Z",
    },
]


def validator():
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012

    schemas, reg = {}, Registry()
    for f in glob.glob(str(ROOT / "org" / "schemas" / "*.yaml")):
        d = yaml.safe_load(Path(f).read_text())
        schemas[os.path.basename(f)] = d
        reg = reg.with_resource(
            os.path.basename(f), Resource.from_contents(d, DRAFT202012)
        )
    return Draft202012Validator(schemas["lock-waits.schema.yaml"], registry=reg)


# ---------------------------------------------------------------------------------------------------- the fold
def test_a_drain_over_six_planted_lines_writes_one_summary_line_equal_to_the_hand_computation(
    tmp_path,
):
    s = Setup(tmp_path)
    s.plant(SIX)
    changed, applied = s.fold(delete=False)
    assert changed == [LOG]
    (line,) = s.log()
    assert line["id"] == "LW-1-6" and line["first_n"] == 1 and line["last_n"] == 6
    assert line["from_ts"] == "2027-01-10T12:00:01Z"
    assert line["to_ts"] == "2027-01-10T12:00:06Z"
    assert line["kinds"] == {
        "merge-gate": {
            "count": 3,
            "median_seconds": 3.0,
            "max_seconds": 8.0,
            "gave_up": 0,
        },
        "append": {
            "count": 3,
            "median_seconds": 2.5,
            "max_seconds": 30.0,
            "gave_up": 1,
        },
    }
    assert list(validator().iter_errors(line)) == []
    assert len(applied) == 1 and applied[0].endswith(".json")
    assert KIND in applied[0]
    # the request was queued in the spool, and the gate deletes it after the push
    assert [p.name for p in s.requests()] == applied


def test_the_summary_is_a_request_with_the_kind_its_id_and_the_gate_clock(tmp_path):
    s = Setup(tmp_path)
    s.plant(SIX)
    t = datetime.now(UTC).replace(microsecond=0)
    s.fold(now=lambda: t, delete=False)
    (req,) = s.requests()
    doc = json.loads(req.read_text("utf-8"))
    assert doc["v"] == 1 and doc["kind"] == KIND and doc["id"] == "LW-1-6"
    assert doc["ts"] == t.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert s.log()[0]["ts"] == doc["ts"], "the line's ts is the gate's clock"
    assert doc["payload"]["first_n"] == 1 and doc["payload"]["last_n"] == 6


def test_a_second_drain_writes_nothing_and_no_empty_line(tmp_path):
    s = Setup(tmp_path)
    s.plant(SIX)
    s.fold()
    before = (s.top / LOG).read_bytes()
    changed, applied = s.fold()
    assert changed == [] and applied == []
    assert (s.top / LOG).read_bytes() == before


def test_a_drain_after_two_new_lines_folds_exactly_those_two(tmp_path):
    s = Setup(tmp_path)
    s.plant(SIX)
    s.fold()
    s.plant(
        [
            {"kind": "other", "wait_seconds": 0.0, "ts": "2027-01-10T13:00:00Z"},
            {"kind": "other", "wait_seconds": 2.0, "ts": "2027-01-10T13:00:05Z"},
        ],
        start=7,
    )
    s.fold()
    first, second = s.log()
    assert first["last_n"] == 6
    assert second["first_n"] == 7 and second["last_n"] == 8
    assert second["id"] == "LW-7-8"
    assert second["kinds"] == {
        "other": {"count": 2, "median_seconds": 1.0, "max_seconds": 2.0, "gave_up": 0}
    }


def test_the_request_is_applied_by_its_id_so_a_replay_writes_one_line(tmp_path):
    s = Setup(tmp_path)
    s.plant(SIX)
    s.fold(delete=False)
    (req,) = s.requests()
    # the push succeeded but the run was killed before the deletion: the file is still in the spool at the next drain
    changed, applied = s.fold()
    assert len(s.log()) == 1 and changed == []
    assert applied == [req.name], (
        "an applied request is deleted, whichever drain saw it"
    )


def test_a_summary_with_a_future_ts_is_refused_by_append_and_is_left_for_the_next_drain(
    tmp_path,
):
    s = Setup(tmp_path)
    s.plant(SIX)
    ahead = datetime.now(UTC).replace(microsecond=0) + timedelta(minutes=10)
    err = io.StringIO()
    with redirect_stderr(err), redirect_stdout(io.StringIO()):
        changed, applied = s.fold(now=lambda: ahead)
    assert changed == [] and applied == []
    assert s.log() == []
    (req,) = s.requests()
    assert "ts" in err.getvalue(), "the refusal is said on stderr"
    # a later drain, the clock having caught up, applies it and nothing is lost or repeated
    doc = json.loads(req.read_text("utf-8"))
    doc["ts"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    req.write_text(json.dumps(doc), encoding="utf-8")
    changed, applied = s.fold()
    assert changed == [LOG] and applied == [req.name]
    (line,) = s.log()
    assert line["last_n"] == 6
    assert s.fold() == ([], [])


def test_a_tree_without_the_records_catalogue_is_left_alone(tmp_path):
    s = Setup(tmp_path)
    (s.top / "org" / "records.yaml").unlink()
    s.plant(SIX)
    assert s.fold() == ([], [])
    assert s.requests() == []


def test_a_request_append_cannot_take_is_rejected_and_the_merge_goes_on(tmp_path):
    s = Setup(tmp_path)
    s.plant(SIX)
    (s.top / "org" / "schemas" / "lock-waits.schema.yaml").write_text(
        "type: object\nrequired: [nothing-here]\n", encoding="utf-8"
    )
    err = io.StringIO()
    with redirect_stderr(err), redirect_stdout(io.StringIO()):
        changed, applied = s.fold()
    assert changed == [] and applied == [] and s.log() == []
    rejected = s.spool / "rejected"
    assert any(p.name.endswith(".reason") for p in rejected.iterdir())
    assert err.getvalue()


def test_a_request_of_the_gates_kind_is_never_a_request_for_the_watchdog_to_apply():
    sp = load("spool_under_test", TOOLS / "recordslib" / "spool.py")
    assert sp.LOCK_WAIT == KIND
    assert sp.lock_wait_request([], "2027-01-10T12:00:00Z") is None
    rid, payload = sp.lock_wait_request(
        [
            {
                "n": 4,
                "ts": "2027-01-10T12:00:00Z",
                "kind": "other",
                "wait_seconds": 1.5,
                "outcome": "acquired",
            },
            {
                "n": 5,
                "ts": "2027-01-10T12:00:09Z",
                "kind": "other",
                "wait_seconds": 0.5,
                "outcome": "gave-up",
            },
        ],
        "2027-01-10T12:00:10Z",
    )
    assert rid == "LW-4-5"
    assert payload["kinds"]["other"] == {
        "count": 2,
        "median_seconds": 1.0,
        "max_seconds": 1.5,
        "gave_up": 1,
    }


# ------------------------------------------------------------------------------------------------ the shared files
def test_the_schema_refuses_a_line_lacking_id_or_with_a_negative_count():
    good = {
        "ts": "2027-01-10T12:00:10Z",
        "id": "LW-1-6",
        "first_n": 1,
        "last_n": 6,
        "from_ts": "2027-01-10T12:00:01Z",
        "to_ts": "2027-01-10T12:00:06Z",
        "kinds": {
            "merge-gate": {
                "count": 3,
                "median_seconds": 3.0,
                "max_seconds": 8.0,
                "gave_up": 0,
            }
        },
    }
    v = validator()
    assert list(v.iter_errors(good)) == []
    lacking = {k: x for k, x in good.items() if k != "id"}
    assert list(v.iter_errors(lacking)), "a line lacking `id` is refused"
    negative = json.loads(json.dumps(good))
    negative["kinds"]["merge-gate"]["count"] = -1
    assert list(v.iter_errors(negative)), "a negative count is refused"
    extra = {**good, "surprise": 1}
    assert list(v.iter_errors(extra)), "an unknown key is refused"
    badid = {**good, "id": "LW-x"}
    assert list(v.iter_errors(badid))


def test_the_catalogue_names_the_log_its_schema_its_writers_and_its_merge_rule():
    doc = yaml.safe_load((ROOT / "org" / "records.yaml").read_text("utf-8"))
    (entry,) = [r for r in doc["records"] if r["path"] == LOG]
    assert entry["kind"] == "jsonl" and entry["schema"] == "lock-waits.schema.yaml"
    assert entry["writers"] == ["S0-gate"]
    assert entry["via"] == "append" and entry["merge"] == "union"
    assert entry["batch"] == "immediate"
    assert "drain" in entry["note"]


def test_gitattributes_has_the_union_merge_line():
    lines = (ROOT / ".gitattributes").read_text("utf-8").splitlines()
    assert f"{LOG} merge=union" in lines


def test_records_check_is_clean_on_a_tree_with_the_log_present(tmp_path):
    from recordslib.cli import main

    s = Setup(tmp_path)
    s.plant(SIX)
    s.fold()
    assert (s.top / LOG).is_file()
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(["check", "--root", str(s.top), "--now", "2027-01-10T12:05:00Z"])
    findings = [x for x in out.getvalue().splitlines() if "lock-waits" in x]
    assert findings == [], out.getvalue()
    assert code in (0, 1), err.getvalue()  # the partial tree may lack other records


# ------------------------------------------------------------------------------------------------ in a gate run
FLAG = "--fold-lock-waits"  # what the stand-up's records merge passes; a gate run without it folds nothing


def gate_fold(w, *branches, red=None, flag=True):
    """The gate, as `World.gate` runs it, with the stand-up's flag (or without it: `flag=False`)."""
    from test_wp22_drain import MG, MSG

    return subprocess.run(
        [
            sys.executable,
            str(MG),
            "--checks-file",
            str(w.checks(red)),
            "--message",
            MSG,
            *([FLAG] if flag else []),
            *branches,
        ],
        cwd=str(w.work),
        env=w.env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def records_world(tmp_path):
    """The drain tests' throwaway origin and clone, with the records catalogue, its schemas and limits committed."""
    from test_wp22_drain import World

    w = World(tmp_path)
    copy_records_tree(w.work)
    w.git(w.work, "add", "-A")
    w.git(w.work, "commit", "-q", "-m", "the records tree")
    w.git(w.work, "push", "-q", "origin", "dev")
    return w


def test_a_gate_run_folds_its_own_take_into_the_pushed_log_in_a_commit_of_its_own(
    tmp_path,
):
    w = records_world(tmp_path)
    r = gate_fold(w, "unit-a")
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == w.origin_dev(), (
        "stdout is the merged head and nothing else"
    )
    log = [json.loads(x) for x in w.git(w.origin, "show", f"dev:{LOG}").splitlines()]
    (line,) = log
    assert line["id"] == "LW-1-1" and line["kinds"]["merge-gate"]["count"] == 1
    assert w.git(w.origin, "show", "--name-only", "--format=", "dev").split() == [LOG]
    assert w.git(w.origin, "log", "-1", "--format=%s", "dev").startswith("S0/records:")
    assert w.spool_bytes() == {}, "the applied request is deleted after the push"
    assert not w.lock_file.exists()
    # the second merge folds exactly the take it made itself
    assert gate_fold(w, "unit-b").returncode == 0
    second = [json.loads(x) for x in w.git(w.origin, "show", f"dev:{LOG}").splitlines()]
    assert [x["id"] for x in second] == ["LW-1-1", "LW-2-2"]


def test_a_red_merge_pushes_nothing_and_leaves_the_summary_request_in_the_spool(
    tmp_path,
):
    w = records_world(tmp_path)
    before = w.origin_dev()
    r = gate_fold(w, "unit-a", red="pytest")
    assert r.returncode == 5, r.stderr
    assert w.origin_dev() == before
    assert len(list(w.spool.glob(f"*-{KIND}-*.json"))) == 1
    ok = gate_fold(w, "unit-a")
    assert ok.returncode == 0, ok.stderr
    lines = [json.loads(x) for x in w.git(w.origin, "show", f"dev:{LOG}").splitlines()]
    # the leftover request of the red merge is absorbed: one summary line, one append call, for both takes
    assert [x["id"] for x in lines] == ["LW-1-2"]
    assert sum(x["kinds"]["merge-gate"]["count"] for x in lines) == 2
    assert w.spool_bytes() == {}


# ----------------------------------------------------------------------------------------- the review's fix round
def test_a_fold_that_raises_never_stops_the_merge(tmp_path, monkeypatch, capsys):
    from test_wp22_drain import MSG

    w = records_world(tmp_path)
    gate = gate_module()

    def boom(*a, **k):
        raise RuntimeError("the fold is broken")

    monkeypatch.setattr(gate, "fold_waits", boom)
    for k, v in w.env.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("GLASSBOX_SPOOL_DIR", raising=False)
    monkeypatch.chdir(w.work)
    code = gate.main(
        ["--checks-file", str(w.checks()), "--message", MSG, FLAG, "unit-a"]
    )
    out = capsys.readouterr()
    assert code == 0, out.err
    assert out.out.strip() == w.origin_dev()
    assert "fold" in out.err.lower()
    assert not w.lock_file.exists()


def test_poisoned_measure_lines_are_dropped_and_the_good_ones_fold_without_a_pile_up(
    tmp_path,
):
    s = Setup(tmp_path)
    good = {"kind": "append", "wait_seconds": 1.0}
    s.plant(
        [
            good,
            {"kind": "bogus-kind", "wait_seconds": 1.0},
            {"kind": "append", "wait_seconds": 1.0, "ts": "garbage"},
            {"kind": "append", "wait_seconds": -4.0},
            good,
            {"kind": "bogus-kind", "wait_seconds": 1.0},
        ]
    )
    s.fold()
    (line,) = s.log()
    assert line["kinds"] == {
        "append": {"count": 2, "median_seconds": 1.0, "max_seconds": 1.0, "gave_up": 0}
    }
    assert line["first_n"] == 1 and line["last_n"] == 5
    assert s.fold() == ([], []) and s.fold() == ([], [])
    assert not (s.spool / "rejected").exists(), "nothing was refused, nothing piles up"
    s.plant([good], start=7)
    s.fold()
    assert [x["id"] for x in s.log()] == ["LW-1-5", "LW-7-7"]


def test_a_measure_file_that_was_reset_is_folded_from_its_start_with_a_note(
    tmp_path,
):
    s = Setup(tmp_path)
    s.plant(SIX)
    s.fold()
    s.waits.unlink()  # the per-user directory was cleaned: n restarts at 1
    s.plant(
        [
            {"kind": "other", "wait_seconds": 1.0, "ts": "2027-01-10T14:00:00Z"},
            {"kind": "other", "wait_seconds": 3.0, "ts": "2027-01-10T14:00:05Z"},
        ]
    )
    err = io.StringIO()
    with redirect_stderr(err):
        changed, _ = s.fold()
    assert changed == [LOG]
    _first, second = s.log()
    assert second["id"] == "LW-1-2" and second["kinds"]["other"]["count"] == 2
    assert "reset" in err.getvalue().lower()


def test_the_fold_commit_is_made_by_the_merge_gate_identity(tmp_path):
    w = records_world(tmp_path)
    assert gate_fold(w, "unit-a").returncode == 0
    assert w.git(w.origin, "log", "-1", "--format=%an", "dev") == "glassbox-merge-gate"


def test_pending_requests_and_the_new_lines_are_folded_in_one_append_call(
    tmp_path, monkeypatch
):
    s = Setup(tmp_path)
    s.plant(SIX)
    ahead = datetime.now(UTC).replace(microsecond=0) + timedelta(minutes=10)
    with redirect_stderr(io.StringIO()):
        assert s.fold(now=lambda: ahead) == ([], [])  # refused: its request stays
    (old,) = s.requests()
    s.plant(
        [{"kind": "other", "wait_seconds": 2.0, "ts": "2027-01-10T13:00:00Z"}] * 2,
        start=7,
    )
    import recordslib.append as ra

    calls = []
    real = ra.main
    monkeypatch.setattr(ra, "main", lambda argv: (calls.append(argv), real(argv))[1])
    changed, applied = s.fold()
    assert len(calls) == 1, "one append call for the leftover request and the new lines"
    assert changed == [LOG]
    (line,) = s.log()
    assert line["id"] == "LW-1-8" and line["first_n"] == 1 and line["last_n"] == 8
    assert (
        line["kinds"]["merge-gate"]["count"] == 3
        and line["kinds"]["other"]["count"] == 2
    )
    assert old.name in applied, "the absorbed request is deleted after the push"
    assert s.fold() == ([], [])


def test_pending_requests_whose_lines_are_gone_are_applied_oldest_first(tmp_path):
    s = Setup(tmp_path)
    sp = load("spool_for_plant", TOOLS / "recordslib" / "spool.py")

    def request(first, last, ts):
        rows = [
            {
                "n": n,
                "ts": ts,
                "kind": "other",
                "wait_seconds": 1.0,
                "outcome": "acquired",
            }
            for n in range(first, last + 1)
        ]
        rid, payload = sp.lock_wait_request(rows, ts)
        return sp.write(s.spool, sp.LOCK_WAIT, rid, ts, payload)

    # past times (the tests run in real time; a request dated ahead would be refused by append's own rule)
    newer = request(4, 6, "2027-01-01T09:05:00Z")  # written first, applied second
    older = request(1, 3, "2027-01-01T09:00:00Z")
    changed, applied = s.fold()
    assert changed == [LOG]
    assert [x["id"] for x in s.log()] == ["LW-1-3", "LW-4-6"]
    assert applied == [older.name, newer.name]


# ------------------------------------------------------------------------ the second review: replay and leftovers
def _ahead():
    return datetime.now(UTC).replace(microsecond=0) + timedelta(minutes=10)


def test_a_leftover_request_already_covered_by_the_log_is_dropped_not_applied_again(
    tmp_path,
):
    """Replay safety: a killed run leaves the request its summary absorbed; the next merge must not write it again."""
    s = Setup(tmp_path)
    s.plant(SIX)
    with redirect_stderr(io.StringIO()):
        s.fold(now=_ahead)  # refused (a gate clock ahead): LW-1-6 stays in the spool
    (old,) = s.requests()
    s.plant(
        [{"kind": "other", "wait_seconds": 2.0, "ts": "2027-01-01T13:00:00Z"}] * 2,
        start=7,
    )
    s.fold(
        delete=False
    )  # absorbed into LW-1-8, pushed; the run is killed before it deletes the files
    assert [x["id"] for x in s.log()] == ["LW-1-8"]
    assert old.exists()
    changed, applied = s.fold()  # the next merge
    assert [x["id"] for x in s.log()] == ["LW-1-8"], (
        "LW-1-6 is not appended after LW-1-8"
    )
    assert changed == [] and old.name in applied, (
        "it is dropped (deleted) as already applied"
    )
    assert not old.exists()


def test_an_absorbable_request_with_no_valid_line_above_the_folded_ones_is_settled_alone(
    tmp_path,
):
    s = Setup(tmp_path)
    sp = load("spool_for_plant2", TOOLS / "recordslib" / "spool.py")
    good = {"kind": "other", "wait_seconds": 1.0, "ts": "2027-01-01T09:00:00Z"}
    s.plant([good, good, good])
    s.fold()  # LW-1-3
    rows = [
        {
            "n": n,
            "ts": "2027-01-01T09:30:00Z",
            "kind": "other",
            "wait_seconds": 1.0,
            "outcome": "acquired",
        }
        for n in (5, 6)
    ]
    rid, payload = sp.lock_wait_request(rows, "2027-01-01T09:30:00Z")
    left = sp.write(s.spool, sp.LOCK_WAIT, rid, "2027-01-01T09:30:00Z", payload)
    # the measure file holds lines 5 and 6 only as poisoned ones: nothing valid lies above n = 3
    s.plant([{"kind": "bogus", "wait_seconds": 1.0}] * 2, start=5)
    changed, applied = s.fold()
    assert [x["id"] for x in s.log()] == ["LW-1-3", "LW-5-6"]
    assert changed == [LOG] and applied == [left.name]
    assert not left.exists(), "it is not stranded in the spool"


def test_an_absorbed_request_is_kept_when_the_one_append_is_refused(tmp_path):
    s = Setup(tmp_path)
    s.plant(SIX)
    with redirect_stderr(io.StringIO()):
        s.fold(now=_ahead)
    (old,) = s.requests()
    s.plant(
        [{"kind": "other", "wait_seconds": 2.0, "ts": "2027-01-01T13:00:00Z"}] * 2,
        start=7,
    )
    with redirect_stderr(io.StringIO()):
        changed, applied = s.fold(now=_ahead)  # refused again: a future ts
    assert changed == [] and applied == [], "nothing is applied, so nothing is deleted"
    assert old.exists() and s.log() == []


def test_after_a_reset_the_next_fold_continues_from_the_reset_ranges_last_n(tmp_path):
    s = Setup(tmp_path)
    s.plant(SIX)
    s.fold()  # last_n 6
    s.waits.unlink()
    good = {"kind": "other", "wait_seconds": 1.0, "ts": "2027-01-01T14:00:00Z"}
    s.plant([good, good])
    with redirect_stderr(io.StringIO()):
        s.fold()  # the reset: LW-1-2
    s.plant([good], start=3)  # n is still below the old last_n 6
    s.fold()
    assert [x["id"] for x in s.log()] == ["LW-1-6", "LW-1-2", "LW-3-3"], (
        "the third fold takes only the new line, not lines 1 and 2 again"
    )


def test_an_undetected_reset_loses_the_new_eras_first_lines_a_documented_limit(
    tmp_path,
):
    """Pins a DOCUMENTED limit (the fold docstring): if the reset file regrows past the old last folded n before the next
    fold, the reset is not seen and lines 1 to the old last_n of the new era are not folded. A generation marker would
    be the real fix; it must make this test fail on purpose and update it."""
    s = Setup(tmp_path)
    s.plant(SIX)
    s.fold()  # last folded n is 6
    s.waits.unlink()  # the reset ...
    good = {"kind": "other", "wait_seconds": 1.0, "ts": "2027-01-01T14:00:00Z"}
    s.plant([good] * 8)  # ... and the new era passes n = 6 before any fold runs
    s.fold()
    assert [x["id"] for x in s.log()] == ["LW-1-6", "LW-7-8"], (
        "lines 1 to 6 of the new era are lost"
    )


def test_the_fold_docstring_documents_the_undetected_reset():
    doc = " ".join(gate_module().fold_waits.__doc__.lower().split())
    assert "undetected" in doc and "regrow" in doc and "measure, not a control" in doc


def test_the_fold_docstring_says_a_reset_can_drop_lines_on_an_id_collision():
    gate = gate_module()
    doc = gate.fold_waits.__doc__.lower()
    assert "reset" in doc and "collision" in doc and "generation" in doc


def test_the_median_of_an_even_count_is_the_mean_of_the_two_middle_values():
    assert math.isclose(
        (3.0 + 8.0) / 2, 5.5
    )  # the rule the summary and `waits` both state
    sp = load("spool_under_test2", TOOLS / "recordslib" / "spool.py")
    _, payload = sp.lock_wait_request(
        [
            {
                "n": i,
                "ts": "2027-01-10T12:00:00Z",
                "kind": "append",
                "wait_seconds": w,
                "outcome": "acquired",
            }
            for i, w in enumerate([1.0, 3.0, 8.0, 9.0], start=1)
        ],
        "2027-01-10T12:00:10Z",
    )
    assert payload["kinds"]["append"]["median_seconds"] == 5.5


def _tiered_world(tmp_path):
    """A records world whose origin carries a tier map with the records paths (as WP20-U3 will), and a records-only unit."""
    w = records_world(tmp_path)
    lim = w.work / "ops" / "limits.yaml"
    doc = yaml.safe_load(lim.read_text())
    doc["testing"]["merge_gate_tiers"]["records"]["paths"] = ["ops/logs/", "ops/inbox/"]
    lim.write_text(yaml.safe_dump(doc, sort_keys=False))
    w.git(w.work, "add", "-A")
    w.git(w.work, "commit", "-q", "-m", "a tier map with records paths")
    w.git(w.work, "push", "-q", "origin", "dev")
    w.git(w.work, "checkout", "-q", "-b", "unit-rec", "dev")
    (w.work / "ops" / "logs").mkdir(parents=True, exist_ok=True)
    (w.work / "ops" / "logs" / "worklog.jsonl").write_text("{}\n")
    w.git(w.work, "add", "-A")
    w.git(w.work, "commit", "-q", "-m", "a records-only unit")
    w.git(w.work, "checkout", "-q", "dev")
    return w


def test_a_flagged_records_merge_keeps_its_tier_prints_the_summary_line_and_folds_once(
    tmp_path,
):
    w = _tiered_world(tmp_path)
    r = gate_fold(w, "unit-rec")
    assert r.returncode == 0, r.stderr
    last = r.stderr.rstrip("\n").splitlines()[-1]
    assert last.startswith("merge-gate: tier=records "), r.stderr
    assert last.endswith(" exit=0")
    ran = w.log.read_text().split()
    assert ran == ["ruff-check", "ruff-format", "records-check"], (
        "the fold's own path (the lock-waits log) does not lift the tier or add checks"
    )
    subjects = w.git(w.origin, "log", "--format=%s", "dev").splitlines()
    assert sum(s.startswith("S0/records: fold the lock waits") for s in subjects) == 1
    assert len(w.git(w.origin, "show", f"dev:{LOG}").splitlines()) == 1


def test_an_unflagged_records_merge_makes_no_fold_commit_and_keeps_the_same_tier(
    tmp_path,
):
    w = _tiered_world(tmp_path)
    r = gate_fold(w, "unit-rec", flag=False)
    assert r.returncode == 0, r.stderr
    assert (
        r.stderr.rstrip("\n").splitlines()[-1].startswith("merge-gate: tier=records ")
    )
    subjects = w.git(w.origin, "log", "--format=%s", "dev").splitlines()
    assert not any(s.startswith("S0/records: fold the lock waits") for s in subjects)
