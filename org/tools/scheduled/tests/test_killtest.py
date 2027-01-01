"""The kill test on a fixture with lowered thresholds, and the three stamp cases (R9, R10)."""

from datetime import timedelta

from conftest import NOW, iso

MIN = 1 / 60


def lowered(fx):
    fx.write_limits(
        **{"gates.gate_pm_silent_hours": 5 * MIN, "gates.moving_hours": 10 * MIN}
    )
    # a recent register audit, so that audit-missed (which also needs work moving) stays out of the kill test's way
    fx.jsonl(
        "register",
        {
            "ts": iso(NOW),
            "subsystem": "S0",
            "package": None,
            "decision": "approved",
            "by": "auditor",
            "reviewers": [],
            "evidence": [],
            "note": "audit",
        },
    )
    fx.commit("fixture: lowered limits", hours_ago=48 * 1.0)


def test_case_a_stamps_alone_keep_the_gate_pm_alive(fx):
    lowered(fx)
    fx.moving(hours_ago=9 * MIN)  # someone else keeps work moving
    fx.stamp(hours_ago=4 * MIN)  # the gate PM's stamp, inside the 5 minute threshold
    assert fx.run() == 0
    assert fx.ce_items("gate-pm-silent") == []
    assert fx.notified() == []
    # control run: stamps continue, still no entry
    fx.moving(hours_ago=-4 * MIN)
    fx.stamp(hours_ago=-3 * MIN)
    assert fx.run(now=NOW + timedelta(minutes=5)) == 0
    assert fx.ce_items("gate-pm-silent") == []


def test_case_b_stamps_stop_while_work_moves(fx):
    lowered(fx)
    fx.stamp(hours_ago=7 * MIN)  # T0: the gate PM's last commit touching ACE.yaml
    fx.moving(hours_ago=1 * MIN)
    assert fx.run() == 0
    items = fx.ce_items("gate-pm-silent")
    assert len(items) == 1
    e = items[0]
    assert (e["source"], e["kind"], e["state"]) == ("watchdog", "escalation", "open")
    assert "gate-pm-silent" in e["text"]
    assert len(fx.notified()) == 1  # at once (step 0)
    assert (
        fx.run(now=NOW + timedelta(minutes=1)) == 0
    )  # the next interval: no second notification before step 1
    assert len(fx.notified()) == 1 and len(fx.ce_items("gate-pm-silent")) == 1


def test_case_b_entry_appears_no_later_than_threshold_plus_one_interval(fx):
    lowered(fx)
    fx.stamp(hours_ago=0)  # T0 = NOW
    fx.moving(hours_ago=0)
    assert fx.run(now=NOW + timedelta(minutes=4)) == 0  # before the threshold
    assert fx.ce_items("gate-pm-silent") == []
    fx.commit("S1/records: more work", hours_ago=-5.5 * MIN)
    assert (
        fx.run(now=NOW + timedelta(minutes=6)) == 0
    )  # threshold (5) plus a run inside one interval
    assert len(fx.ce_items("gate-pm-silent")) == 1


def test_case_c_known_limitation_a_stamp_by_someone_else_masks_the_silence(fx):
    lowered(fx)
    fx.stamp(hours_ago=7 * MIN)
    fx.moving(hours_ago=1 * MIN)
    # another actor commits a stamp: commits carry no role, so it reads as the gate PM's. Not detected, by design.
    fx.stamp(hours_ago=1 * MIN, author="someone-else")
    assert fx.run() == 0
    assert fx.ce_items("gate-pm-silent") == []


def test_planted_failure_in_the_fixture_alarms(fx):
    lowered(fx)
    assert fx.run() == 0
    before = fx.state.read_text()
    (fx.root / "ops" / "limits.yaml").write_text("gates: {\n")
    assert fx.run(now=NOW + timedelta(minutes=1)) != 0
    assert fx.state.read_text() == before
    assert len(fx.ce_items("watchdog-failed")) == 1
    assert len(fx.notified()) == 1
