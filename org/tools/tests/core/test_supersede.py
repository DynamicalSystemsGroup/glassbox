"""The supersede rules of `_superseded` (S0/WP2c R1 to R4): a correcting line hides only the line it validly corrects."""

import shutil

from conftest import ROOT, WORKLOG_LINE, jl, put, run_check

BAD = dict(WORKLOG_LINE, est=4)  # est 4 is off the schema's scale: one schema finding
LOG = "ops/logs/worklog.jsonl"
REGISTER = "ops/logs/register.jsonl"


def _rules(lines):
    return sorted((l.split()[0], l.split()[1]) for l in lines)


def _register_tree(tree):
    for rel in ("org/gates.yaml", "org/signals.yaml", "ops/limits.yaml"):
        dst = tree / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, dst)
    return tree


def _reg(decision, ts="2027-01-04T15:12:00Z", **extra):
    line = {
        "ts": ts,
        "subsystem": "S0",
        "package": None,
        "decision": decision,
        "by": "ACE",
        "reviewers": [],
        "evidence": [],
        "note": "n",
        "not_escalated_because": "x",
    }
    line.update(extra)
    return line


def test_r1_correction_dated_before_the_cutoff_cannot_supersede_a_later_line(tree):
    # the cutoff is 2026-12-31T01:32:03Z; BAD is after it, the correction before it
    fix = dict(BAD, est=3, ts="2026-12-30T10:00:00Z", corrects=BAD["ts"])
    put(tree, LOG, jl(BAD, fix))
    code, lines = run_check(tree)
    assert code == 1
    assert any(l.startswith(f"schema {LOG}:1: ") for l in lines), lines


def test_r2_corrects_naming_no_line_is_a_finding(tree):
    first = dict(WORKLOG_LINE)
    fix = dict(
        WORKLOG_LINE,
        ts="2027-01-04T16:00:00Z",
        event="started",
        est=None,
        corrects="2027-01-04T09:00:00Z",
    )
    put(tree, LOG, jl(first, fix))
    code, lines = run_check(tree)
    assert code == 1
    assert [r for r in _rules(lines) if r[0] == "worklog-corrects-dangling"] == [
        ("worklog-corrects-dangling", f"{LOG}:2:")
    ], lines


def test_r3_correction_dated_before_its_target_is_a_finding_and_supersedes_nothing(
    tree,
):
    fix = dict(BAD, est=3, ts="2027-01-04T14:00:00Z", corrects=BAD["ts"])
    put(tree, LOG, jl(BAD, fix))  # the file order is right, the date is not
    code, lines = run_check(tree)
    assert code == 1
    assert ("worklog-corrects-order", f"{LOG}:2:") in _rules(lines), lines
    assert ("schema", f"{LOG}:1:") in _rules(lines), lines  # the bad line is not hidden


def test_r4_a_correction_hides_only_the_line_it_names(tree):
    tree = _register_tree(tree)
    first = _reg("call", bogus=1)  # a schema finding of its own
    second = _reg("returned", reviewers=["code-reviewer"], evidence=["e"])
    second.pop("not_escalated_because")
    fix = _reg(
        "audit-exception",
        ts="2027-01-04T16:00:00Z",
        by="office",
        corrects=second["ts"],
    )
    put(tree, REGISTER, jl(first, second, fix))
    _code, lines = run_check(tree)
    assert ("schema", f"{REGISTER}:1:") in _rules(lines), lines


def test_r4_a_second_correction_of_a_superseded_line_does_not_fall_through(tree):
    tree = _register_tree(tree)
    first = _reg("call", bogus=1)
    second = _reg("returned", reviewers=["code-reviewer"], evidence=["e"])
    second.pop("not_escalated_because")
    fix1 = _reg(
        "audit-exception",
        ts="2027-01-04T16:00:00Z",
        by="office",
        corrects=second["ts"],
    )
    fix2 = dict(fix1, ts="2027-01-04T17:00:00Z")
    put(tree, REGISTER, jl(first, second, fix1, fix2))
    _code, lines = run_check(tree)
    assert ("schema", f"{REGISTER}:1:") in _rules(lines), lines


def _clean_register_pair(correction_ts):
    target = _reg("call")  # valid: nothing to report on its own
    fix = _reg("audit-exception", ts=correction_ts, by="office", corrects=target["ts"])
    fix.pop("not_escalated_because")
    return target, fix


def test_r3_backdated_correction_of_a_clean_register_line_is_a_finding(tree):
    tree = _register_tree(tree)
    put(tree, REGISTER, jl(*_clean_register_pair("2027-01-04T14:00:00Z")))
    code, lines = run_check(tree)
    assert code == 1
    assert _rules(lines) == [("correction-dated-before", f"{REGISTER}:2:")], lines
    assert "2027-01-04T14:00:00Z" in lines[0] and "2027-01-04T15:12:00Z" in lines[0]


def test_r3_a_correction_dated_after_its_target_has_no_such_finding(tree):
    tree = _register_tree(tree)
    put(tree, REGISTER, jl(*_clean_register_pair("2027-01-04T16:00:00Z")))
    assert run_check(tree) == (0, [])


def test_r3_the_worklog_gets_its_own_finding_only(tree):
    fix = dict(WORKLOG_LINE, ts="2027-01-04T14:00:00Z", corrects=WORKLOG_LINE["ts"])
    put(tree, LOG, jl(WORKLOG_LINE, fix))
    _code, lines = run_check(tree)
    assert _rules(lines) == [("worklog-corrects-order", f"{LOG}:2:")], lines
