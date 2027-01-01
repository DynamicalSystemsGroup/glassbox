"""Register rules: gates, self-approval, the audit window, the gate and record fields (S0/WP2a R7)."""

import copy

import pytest
import yaml
from rhelpers import (
    ROOT,
    audit_hours,
    before_now,
    check,
    jl,
    make_tree,
    plan,
    put,
    reg,
    rule,
)


def run(tmp_path, entries, plans=()):
    tree = make_tree(tmp_path)
    put(tree, "ops/logs/register.jsonl", jl(*entries))
    for sub, *wps in plans:
        put(tree, f"ops/work-packages/{sub}/plan.yaml", plan(sub, *wps))
    return check(tree)


def test_real_tree_gates_carry_decisions():
    gates = yaml.safe_load((ROOT / "org/gates.yaml").read_text())["gates"]
    by_id = {g["id"]: g for g in gates}
    assert "approved" in by_id["work-package-approval"]["decisions"]
    assert by_id["work-package-acceptance"]["decisions"] == ["accepted", "returned"]
    assert by_id["contract"]["decisions"] == ["contract-decided"]
    assert by_id["team-addition"]["decisions"] == ["team-addition"]
    assert by_id["subsystem-scope-revision"]["decisions"] == ["scope-revised"]
    assert by_id["rules-and-library"]["decisions"] == ["call"]


def test_gates_schema_takes_decisions_and_refuses_unknown_ones():
    import jsonschema

    schema = yaml.safe_load((ROOT / "org/schemas/gates.schema.yaml").read_text())
    data = yaml.safe_load((ROOT / "org/gates.yaml").read_text())
    good = copy.deepcopy(data)
    good["gates"][0]["decisions"] = ["approved"]
    jsonschema.validate(good, schema)
    bad = copy.deepcopy(data)
    bad["gates"][0]["decisions"] = ["approved-ish"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, schema)


def test_office_approving_a_t4_passes(tmp_path):
    code, lines = run(tmp_path, [reg()])
    assert (code, lines) == (0, [])


def test_office_cannot_approve_s0_own_work(tmp_path):
    code, lines = run(tmp_path, [reg(subsystem="S0", package="S0/WP9", by="office")])
    assert code == 1
    assert rule(lines, "register-by-gate")


def test_ace_approving_s0_own_work_passes(tmp_path):
    code, lines = run(tmp_path, [reg(subsystem="S0", package="S0/WP9", by="ACE")])
    assert (code, lines) == (0, [])


def test_call_by_office_is_refused(tmp_path):
    _, lines = run(tmp_path, [reg(decision="call", by="office", package=None)])
    assert rule(lines, "register-by-gate")


def test_call_by_ace_passes(tmp_path):
    e = reg(decision="call", by="ACE", package=None, not_escalated_because="x")
    assert run(tmp_path, [e]) == (0, [])


def test_auditor_on_an_approval_is_refused(tmp_path):
    _, lines = run(tmp_path, [reg(by="auditor")])
    assert rule(lines, "register-by-gate")


def test_returned_at_approval_gate_by_office_and_no_record_passes(tmp_path):
    e = reg(decision="returned", gate="approval")
    assert run(tmp_path, [e]) == (0, [])


def test_returned_without_gate_needs_a_record(tmp_path):
    _, lines = run(tmp_path, [reg(decision="returned")])
    assert any(ln.startswith("schema ops/logs/register.jsonl:1") for ln in lines)


def test_accepted_with_package_needs_a_record(tmp_path):
    _, lines = run(tmp_path, [reg(decision="accepted")])
    assert any(ln.startswith("schema ops/logs/register.jsonl:1") for ln in lines)


def test_record_named_must_exist(tmp_path):
    e = reg(decision="accepted", record="ops/records/S3/WP1.yaml")
    _, lines = run(tmp_path, [e])
    assert rule(lines, "register-record-missing")


def test_gate_field_only_on_returned(tmp_path):
    _, lines = run(tmp_path, [reg(gate="approval")])
    assert rule(lines, "register-gate-field")


def test_pm_approving_t4_in_own_subsystem_passes_when_audited(tmp_path):
    entries = [
        reg(by="PM", ts="2027-01-04T10:00:00Z"),
        reg(
            decision="audit-exception",
            by="office",
            package=None,
            corrects="2027-01-04T10:00:00Z",
            ts="2027-01-04T11:00:00Z",
        ),
    ]
    assert run(tmp_path, entries, [("S3", ("S3/WP1", "T4", 1))]) == (0, [])


def test_pm_approving_t3_is_refused(tmp_path):
    entries = [reg(by="PM", ts="2027-01-05T11:30:00Z")]
    _, lines = run(tmp_path, entries, [("S3", ("S3/WP1", "T3", 1))])
    assert rule(lines, "register-pm-tier")


def test_pm_approving_another_subsystems_package_is_refused(tmp_path):
    entries = [reg(by="PM", package="S4/WP1", ts="2027-01-05T11:30:00Z")]
    _, lines = run(tmp_path, entries, [("S4", ("S4/WP1", "T4", 1))])
    assert rule(lines, "register-pm-tier")


def test_pm_with_unknown_package_type_is_refused(tmp_path):
    entries = [reg(by="PM", ts="2027-01-05T11:30:00Z")]
    _, lines = run(tmp_path, entries)
    assert rule(lines, "register-pm-tier")


def test_s0_delivery_may_approve_t1_in_phase_1_only(tmp_path):
    base = {
        "by": "PM",
        "subsystem": "S0",
        "package": "S0/WP20",
        "ts": "2027-01-05T11:30:00Z",
    }
    _, ok = run(tmp_path / "a", [reg(**base)], [("S0", ("S0/WP20", "T1", 1))])
    assert not rule(ok, "register-pm-tier")
    _, no = run(tmp_path / "b", [reg(**base)], [("S0", ("S0/WP20", "T1", 0))])
    assert rule(no, "register-pm-tier")


def test_phase_addition_is_not_for_other_subsystems(tmp_path):
    base = {
        "by": "PM",
        "subsystem": "S3",
        "package": "S3/WP2",
        "ts": "2027-01-05T11:30:00Z",
    }
    _, lines = run(tmp_path, [reg(**base)], [("S3", ("S3/WP2", "T1", 1))])
    assert rule(lines, "register-pm-tier")


# One hour older than the audit cadence read from ops/limits.yaml, so the tests hold whatever the ACE tunes it to.
OLD_TS = before_now(audit_hours() + 1)
AUDIT_TS = before_now(
    audit_hours()
)  # the auditor's line: after the PM line, before NOW


def test_unaudited_pm_approval_older_than_cadence_is_reported(tmp_path):
    entries = [reg(by="PM", ts=OLD_TS)]
    _, lines = run(tmp_path, entries, [("S3", ("S3/WP1", "T4", 1))])
    assert rule(lines, "register-pm-unaudited")


def test_unaudited_pm_approval_younger_than_cadence_passes(tmp_path):
    entries = [reg(by="PM", ts=before_now(audit_hours() - 1))]  # inside the cadence
    code, lines = run(tmp_path, entries, [("S3", ("S3/WP1", "T4", 1))])
    assert (code, lines) == (0, [])


def test_an_auditor_confirmation_closes_the_audit(tmp_path):
    entries = [
        reg(by="PM", ts=OLD_TS),
        reg(
            decision="audit-exception",
            by="auditor",
            package=None,
            corrects=OLD_TS,
            ts=AUDIT_TS,
        ),
    ]
    _, lines = run(tmp_path, entries, [("S3", ("S3/WP1", "T4", 1))])
    assert not rule(lines, "register-pm-unaudited")


def test_entries_before_the_cutoff_are_exempt(tmp_path):
    e = reg(by="auditor", ts="2026-12-31T01:00Z")
    assert run(tmp_path, [e]) == (0, [])


# --- auditors write their own register lines (IN-ACE-34) ---

PM_TS = OLD_TS  # one hour past the audit cadence
S3_PLAN = [("S3", ("S3/WP1", "T4", 1))]


def aud(decision="audit-exception", by="auditor", **kw):
    e = reg(
        decision=decision,
        by=by,
        package=None,
        ts=AUDIT_TS,
        evidence=["ops/records/S3/WP1.yaml"],
        note="audited: the approval stands",
    )
    e["corrects"] = PM_TS
    e.update(kw)
    return e


def schema_lines(lines):
    return [ln for ln in lines if ln.startswith("schema ops/logs/register.jsonl")]


@pytest.mark.parametrize("decision", ["audit-exception", "audit-held"])
def test_auditor_audit_entry_with_corrects_passes(tmp_path, decision):
    code, lines = run(tmp_path, [aud(decision)])
    assert (code, lines) == (0, [])


@pytest.mark.parametrize("decision", ["audit-exception", "audit-held"])
@pytest.mark.parametrize("missing", ["corrects", "evidence", "note"])
def test_auditor_audit_entry_without_a_required_field_is_refused(
    tmp_path, decision, missing
):
    e = aud(decision)
    if missing == "corrects":
        del e["corrects"]
    else:
        e[missing] = [] if missing == "evidence" else ""
    code, lines = run(tmp_path, [e])
    assert code == 1
    assert schema_lines(lines)


@pytest.mark.parametrize(
    "decision,extra",
    [
        ("approved", {}),
        ("call", {"not_escalated_because": "x"}),
        ("accepted", {"record": "ops/records/S3/WP1.yaml"}),
    ],
)
def test_auditor_on_any_other_decision_is_refused(tmp_path, decision, extra):
    code, lines = run(tmp_path, [aud(decision, package="S3/WP1", **extra)])
    assert code == 1
    assert schema_lines(lines) or rule(lines, "register-by-gate")


def test_pm_audit_held_is_refused(tmp_path):
    code, lines = run(tmp_path, [aud("audit-held", by="PM")])
    assert code == 1
    assert schema_lines(lines)


@pytest.mark.parametrize("by", ["office", "ACE"])
def test_office_and_ace_audit_held_are_refused(tmp_path, by):
    code, lines = run(tmp_path, [aud("audit-held", by=by)])
    assert code == 1
    assert schema_lines(lines)


def test_office_audit_exception_with_corrects_still_passes(tmp_path):
    code, lines = run(tmp_path, [aud(by="office", evidence=[], note="")])
    assert (code, lines) == (0, [])


def test_an_auditor_audit_held_closes_the_pm_audit(tmp_path):
    entries = [reg(by="PM", ts=PM_TS), aud("audit-held")]
    code, lines = run(tmp_path, entries, S3_PLAN)
    assert (code, lines) == (0, [])


def test_pm_approval_without_audit_held_is_reported_unaudited(tmp_path):
    _, lines = run(tmp_path, [reg(by="PM", ts=PM_TS)], S3_PLAN)
    found = rule(lines, "register-pm-unaudited")
    assert found and "audit-held" in found[0]


def test_real_register_checks_clean():
    from recordslib.cli import main

    assert main(["check", "--root", str(ROOT)]) == 0
