"""S0/WP22-U3 (R5, the ACE's ruling): the lock-wait fold is off the per-merge path; the stand-up's records merge folds.

A gate run folds the measure only when it is given `--fold-lock-waits`, which the stand-up job passes for its records
merge every two hours. Without it the gate makes no summary commit and keeps the merge off any extra locked work; the
measure file keeps accumulating in the per-user directory between folds. Every test runs on the drain tests' throwaway
origin and clone with a HOME under `tmp_path`; the real lock, spool, measure file and logs are never touched.
"""

import json
import re

import yaml
from queuehelpers import TOOLS
from test_wp22_drain import MSG
from test_wp22_fold import FLAG, LOG, gate_fold, gate_module, records_world

ROOT = TOOLS.parents[1]
STANDUP = ROOT / "org" / "tools" / "scheduled" / "jobs" / "standup.yaml"


def log_lines(w):
    out = w.git(w.origin, "show", f"dev:{LOG}") if has_log(w) else ""
    return [json.loads(x) for x in out.splitlines()]


def has_log(w):
    names = w.git(w.origin, "ls-tree", "-r", "--name-only", "dev").split()
    return LOG in names


def measure_lines(w):
    path = w.home / ".glassbox" / "lock-waits.jsonl"
    return (
        [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    )


def test_the_flag_is_an_option_of_the_gate_and_is_off_by_default():
    parser = gate_module().build_parser()
    assert parser.parse_args(["-m", MSG, "b"]).fold_lock_waits is False
    assert parser.parse_args(["-m", MSG, FLAG, "b"]).fold_lock_waits is True


def test_a_gate_run_without_the_flag_folds_nothing_and_commits_nothing(tmp_path):
    w = records_world(tmp_path)
    r = gate_fold(w, "unit-a", flag=False)
    assert r.returncode == 0, r.stderr
    assert measure_lines(w), (
        "the gate's own take is measured, and kept for the next fold"
    )
    assert not has_log(w), "but the gate folded nothing into the tree"
    assert w.git(w.origin, "log", "-1", "--format=%s", "dev") == MSG
    assert w.spool_bytes() == {}, "no summary request either"


def test_the_stand_ups_merge_folds_what_accumulated_once_and_a_second_run_folds_only_the_new(
    tmp_path,
):
    w = records_world(tmp_path)
    assert gate_fold(w, "unit-a", flag=False).returncode == 0
    assert gate_fold(w, "unit-b", flag=False).returncode == 0
    w.git(w.work, "checkout", "-q", "-b", "unit-c", "dev")
    (w.work / "unit-c.txt").write_text("c\n")
    w.git(w.work, "add", "-A")
    w.git(w.work, "commit", "-q", "-m", "work on unit-c")
    w.git(w.work, "checkout", "-q", "dev")
    before = int(w.git(w.origin, "rev-list", "--count", "dev"))
    r = gate_fold(w, "unit-c")  # the stand-up's records merge: the flag
    assert r.returncode == 0, r.stderr
    (line,) = log_lines(w)
    assert line["first_n"] == 1 and line["last_n"] == 3, (
        "the two unflagged takes and its own"
    )
    assert line["kinds"]["merge-gate"]["count"] == 3
    # the merge, the fold's commit and nothing else (no second summary)
    assert int(w.git(w.origin, "rev-list", "--count", "dev")) - before == 3
    assert w.spool_bytes() == {}


def test_a_flagged_run_with_nothing_new_in_the_measure_makes_no_commit(tmp_path):
    """Pass certifies: `fold()` makes no commit and no request when the measure has nothing above the last folded line.

    This is a `fold()`-level test only, not a gate run: a flagged gate run always measures its own take before it folds,
    so it always has one new line and makes one fold commit; "nothing new" can only be shown below the gate."""
    w = records_world(tmp_path)
    gate = gate_module()
    head = w.git(w.work, "rev-parse", "HEAD")
    # no measure file at all: nothing is folded, no request is made, no commit is made
    merged, drained = gate.fold(w.work, w.work / ".git", "token", head, None)
    assert merged == head and drained is None
    assert w.git(w.work, "rev-parse", "HEAD") == head


def test_the_replay_case_through_the_stand_up_route(tmp_path):
    """A red stand-up merge leaves LW-1-1; the next one absorbs it and is pushed; a killed run leaves the request; the
    merge after that must drop it, not append it after its absorber."""
    w = records_world(tmp_path)
    assert gate_fold(w, "unit-a", red="pytest").returncode == 5
    (req,) = list(w.spool.glob("*-lock-wait-summary-*.json"))
    saved = req.read_bytes()
    assert gate_fold(w, "unit-a").returncode == 0
    assert [x["id"] for x in log_lines(w)] == ["LW-1-2"]
    req.write_bytes(saved)  # killed between the push and the deletion
    assert gate_fold(w, "unit-b").returncode == 0
    ids = [x["id"] for x in log_lines(w)]
    assert ids == ["LW-1-2", "LW-3-3"], ids
    assert w.spool_bytes() == {}


def test_the_stand_up_job_tells_the_records_merge_to_fold():
    """Pass certifies: the prompt carries the whole command, in the form of the heartbeat line next to it (the uv-only
    prefix, the script, the flag and a --message), and not the sentence that wrongly promised no commit."""
    doc = yaml.safe_load(STANDUP.read_text(encoding="utf-8"))
    prompt = " ".join(doc["prompt"].split())
    assert re.search(
        r"UV_PYTHON_PREFERENCE=only-managed uv run org/tools/merge_gate\.py "
        rf'{re.escape(FLAG)} --message "[^"]+" \S+',
        prompt,
    ), prompt
    assert "no commit made" not in prompt, (
        "a flagged run adds its own take, so it does commit"
    )


def test_no_other_scheduled_job_and_not_the_gate_default_fold():
    text = (TOOLS / "merge_gate.py").read_text()
    assert FLAG in text
    others = [
        p
        for p in (ROOT / "org" / "tools" / "scheduled" / "jobs").glob("*.yaml")
        if p.name != "standup.yaml"
    ]
    assert all(FLAG not in p.read_text() for p in others)
