"""S0/WP24-R5: a finding that only elapsed time makes true is a warning; it never makes `check` exit non-zero.

Trees are built and checked by the corpus runner (corpus_runner.py), so each test plants a case and reads what `check`
printed and how it exited. The clock is moved forward by one hour, one day and thirty days.
"""

import io
import json
import sys
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, timedelta
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
for p in (TOOLS, TOOLS / "tests" / "corpus"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from corpus_runner import NOW, execute, load_cases  # noqa: E402
from recordslib.cutoff import parse_ts  # noqa: E402
from recordslib.discovery import discover_rules  # noqa: E402

CLOCK_RULES = ("inbox-missing", "inbox-late", "register-pm-unaudited")
MOVES = [timedelta(hours=1), timedelta(days=1), timedelta(days=30)]

RAISED = {
    "ts": "2027-01-05T09:00:00Z",
    "id": "A-S3-1",
    "raised_by": "S3",
    "trigger": "dev-red",
    "scope": "S3",
    "text": "t",
    "state": "open",
}
ITEM = {
    "id": "IN-ACE-1",
    "ts": "2027-01-05T11:00:00Z",
    "source": "S0",
    "kind": "alarm",
    "text": "t",
    "refs": ["A-S3-1"],
    "pile": "office",
    "state": "open",
}
PM_APPROVAL = {
    "ts": "2027-01-05T05:00:00Z",
    "subsystem": "S3",
    "package": "S3/WP1",
    "decision": "approved",
    "by": "PM",
    "reviewers": [],
    "evidence": [],
    "note": "",
}
PLAN_T4 = {
    "subsystem": "S3",
    "work_packages": [
        {"id": "S3/WP1", "type": "T4", "purpose": "p", "state": "approved", "phase": 1}
    ],
}

NO_ITEM = {"ops/logs/alarms.jsonl": [RAISED]}
LATE_ITEM = {
    "ops/logs/alarms.jsonl": [RAISED],
    "ops/inbox/ACE.yaml": {
        "owner": "ACE",
        "items": [ITEM],
    },  # two hours after the alarm; the target is one
}
UNAUDITED = {
    "ops/logs/register.jsonl": [PM_APPROVAL],
    "ops/work-packages/S3/plan.yaml": PLAN_T4,
}
WARNED = {
    "inbox-missing": NO_ITEM,
    "inbox-late": LATE_ITEM,
    "register-pm-unaudited": UNAUDITED,
}


def case(tree, now=NOW, **kw):
    c = {"data": "all", "tree": tree, "now": now}
    c["limits"] = {"cadence.register_audit": "every 6 hours"}
    c.update(kw)
    return c


def later(delta):
    return (parse_ts(NOW) + delta).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(tmp_path, tree, now=NOW, **kw):
    """(exit code, standard output lines, standard error) of `check` on a planted tree."""
    code, lines, err, _ = execute(case(tree, now, **kw), tmp_path)
    return code, lines, err


def mine(lines, rule):
    return [ln for ln in lines if ln.startswith(f"warning {rule} ")]


# ---- each clock rule is a warning at every later --now


@pytest.mark.parametrize("delta", MOVES, ids=["1h", "1d", "30d"])
@pytest.mark.parametrize("rule", CLOCK_RULES)
def test_a_clock_finding_is_a_warning_and_check_exits_0(tmp_path, rule, delta):
    code, lines, err = run(tmp_path, WARNED[rule], later(delta))
    assert code == 0, (lines, err)
    assert len(mine(lines, rule)) == 1, lines
    assert [ln for ln in lines if not ln.startswith("warning ")] == []


def test_the_warning_is_printed_with_its_place_and_counted_in_the_summary(tmp_path):
    code, lines, err = run(tmp_path, NO_ITEM)
    assert code == 0
    assert lines[0].startswith("warning inbox-missing ops/logs/alarms.jsonl:1: ")
    assert "checked: 0 finding(s), 1 warning(s), 0 superseded" in err


def test_a_clean_tree_summary_is_unchanged(tmp_path):
    code, lines, err = run(tmp_path, {})
    assert (code, lines) == (0, [])
    assert "checked: 0 finding(s), 0 superseded" in err


# ---- a defect the tree alone shows still fails, beside a warning


def test_a_wrong_pile_still_exits_1_beside_a_late_item_warning(tmp_path):
    tree = dict(LATE_ITEM)
    tree["ops/logs/alarms.jsonl"] = [
        dict(RAISED, trigger="trust-breach")
    ]  # triaged now, the item is in office
    code, lines, _ = run(tmp_path, tree)
    assert code == 1
    assert [ln for ln in lines if ln.startswith("inbox-pile ")]
    assert mine(lines, "inbox-late")


def test_a_record_outside_the_catalogue_still_exits_1_beside_a_missing_item_warning(
    tmp_path,
):
    tree = dict(NO_ITEM)
    tree["ops/stray/notes.txt"] = "x"
    code, lines, _ = run(tmp_path, tree)
    assert code == 1
    assert [ln for ln in lines if ln.startswith("record-unknown ")]
    assert mine(lines, "inbox-missing")


def test_a_record_out_of_its_schema_still_exits_1_beside_a_warning(tmp_path):
    tree = dict(NO_ITEM)
    tree["ops/logs/alarms.jsonl"] = [RAISED, {"ts": "2027-01-05T09:30:00Z"}]
    code, lines, _ = run(tmp_path, tree)
    assert code == 1
    assert mine(lines, "inbox-missing")


@pytest.mark.parametrize("delta", [timedelta(0)] + MOVES)
def test_a_line_from_the_future_is_still_an_error(tmp_path, delta):
    future = {
        "ts": later(delta + timedelta(minutes=3)),
        "subsystem": "S0",
        "package": "S0/WP90",
        "unit": "",
        "type": "T8",
        "event": "proposed",
        "est": None,
        "realized": None,
        "actor": "S0",
        "note": "",
    }
    code, lines, _ = run(tmp_path, {"ops/logs/worklog.jsonl": [future]}, later(delta))
    assert code == 1
    assert [ln for ln in lines if ln.startswith("ts-in-future ")]


# ---- append does not refuse a line because of a warning


def test_the_records_the_rules_return_carry_the_warning_only_when_asked(tmp_path):
    from corpus_runner import build
    from recordslib.check import run_check

    root, _, _ = build(case(NO_ITEM), tmp_path)
    now = parse_ts(NOW)
    assert run_check(root, now)[0] == []
    asked = run_check(root, now, include_warnings=True)[0]
    assert [(f.rule, f.warning) for f in asked] == [("inbox-missing", True)]


def test_append_does_not_refuse_a_line_that_only_adds_a_warning(tmp_path):
    from corpus_runner import build
    from recordslib import append

    root, _, _ = build(case({"ops/logs/alarms.jsonl": []}), tmp_path)
    line = (json.dumps(RAISED) + "\n").encode()
    assert (
        append._added_findings(root, "ops/logs/alarms.jsonl", b"", line, parse_ts(NOW))
        == []
    )


# ---- the same exit status on every later --now, the real tree and every corpus tree


def _exit(case_, tmp_path, now):
    c = dict(case_, now=now)
    if c.get("real"):
        from recordslib.cli import main

        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main(["check", "--root", str(ROOT), "--now", now])
    return execute(c, tmp_path)[0]


def test_the_real_tree_has_the_same_exit_status_30_days_later(tmp_path):
    here = _exit({"real": True}, tmp_path, NOW)
    assert _exit({"real": True}, tmp_path, later(timedelta(days=30))) == here


CASES = load_cases()
# a planted line dated after the clock, or a commit time the clock is compared with, is not a tree "older than now"
FUTURE = {"ts-in-future"}


@pytest.mark.parametrize("c", CASES, ids=lambda c: c["name"])
def test_a_corpus_tree_has_the_same_exit_status_30_days_later(tmp_path, c):
    if c.get("real") or (c["defect"] and c["rule"] in FUTURE):
        pytest.skip(
            "the real tree has its own test; a line from the future is the clock's other side"
        )
    now = c.get("now", NOW)
    same = _exit(c, tmp_path / "a", now)
    moved = _exit(
        c,
        tmp_path / "b",
        (parse_ts(now) + timedelta(days=30))
        .astimezone(UTC)
        .strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    assert moved == same, (
        f"{c['name']}: exit {same} at {now}, {moved} thirty days later"
    )


# ---- each warning names a backstop that exists in org/signals.yaml


def clock_rules():
    """{rule id: backstop check id} as the rule modules declare it."""
    out = {}
    for mod in discover_rules():
        out.update(getattr(mod, "CLOCK_RULES", {}))
    return out


def watchdog_checks():
    doc = yaml.safe_load((ROOT / "org" / "signals.yaml").read_text(encoding="utf-8"))
    return {c["id"] for c in doc["watchdog"]["checks"]}


def backstops_missing(clock, checks):
    """The clock rules whose backstop is not among the watchdog's checks."""
    return sorted(rule for rule, backstop in clock.items() if backstop not in checks)


def test_the_three_clock_rules_are_declared_in_their_rule_files():
    assert sorted(clock_rules()) == sorted(CLOCK_RULES)


def test_each_clock_rule_names_the_watchdog_check_that_backs_it_up():
    assert clock_rules() == {
        "inbox-missing": "inbox-incomplete",
        "inbox-late": "alarm-stale",
        "register-pm-unaudited": "audit-missed",
    }


def test_each_backstop_is_a_check_of_org_signals_yaml():
    assert backstops_missing(clock_rules(), watchdog_checks()) == []


def test_the_backstop_test_fails_when_the_signals_entry_is_gone():
    without = watchdog_checks() - {"audit-missed"}
    assert backstops_missing(clock_rules(), without) == ["register-pm-unaudited"]
    assert backstops_missing({"x": "nowhere"}, watchdog_checks()) == ["x"]
