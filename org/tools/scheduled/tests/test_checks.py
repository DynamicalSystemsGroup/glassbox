"""Every check of org/signals.yaml's watchdog fires on its fixture and does not on its negative fixture (R9)."""

import pytest
from conftest import NOW, iso, real_limits, validator


def limit(section, key):
    """A value of the real ops/limits.yaml: the tests plant ages relative to it, so a retune cannot break them."""
    return real_limits()[section][key]


def audit_hours():
    return int(limit("cadence", "register_audit").split()[1])


def raised(fx, check):
    return fx.ce_items(check)


def assert_entry(item, check):
    assert item["source"] == "watchdog"
    assert item["kind"] == "escalation"
    assert item["state"] == "open"
    assert check in item["text"]
    assert item["id"].startswith("IN-CE-")


def test_baseline_raises_nothing_and_stamps(fx):
    assert fx.run() == 0
    assert fx.ce_items() == []
    assert fx.notified() == []
    assert fx.state.read_text().strip() == iso(NOW)


def test_written_inbox_validates_against_the_schema(fx):
    fx.ace_items([fx.ace_item(1, limit("gates", "queue_max_hours") + 1, "queue")])
    fx.commit("S0/records: ace inbox", hours_ago=47)
    assert fx.run() == 0
    assert fx.ce()["items"] == []  # the run itself writes no tracked file
    assert len(fx.ce_items()) >= 1  # inbox-stale, queued as a request
    assert list(validator("inbox.schema.yaml").iter_errors(fx.drained()[0])) == []


# inbox-stale ----------------------------------------------------------------
def test_inbox_stale_fires(fx):
    fx.ace_items([fx.ace_item(1, limit("gates", "queue_max_hours") + 1, "queue")])
    assert fx.run() == 0
    items = raised(fx, "inbox-stale")
    assert len(items) == 1
    assert_entry(items[0], "inbox-stale")
    assert len(fx.notified()) == 1


@pytest.mark.parametrize(
    "item",
    [
        {"hours_old": "young", "pile": "queue"},  # under queue_max_hours
        {"hours_old": 30, "pile": "office"},  # old but not in the queue pile
        {"hours_old": 30, "pile": "queue", "state": "done"},  # old but closed
    ],
)
def test_inbox_stale_does_not_fire(fx, item):
    kw = dict(item)
    hours = kw.pop("hours_old")
    if hours == "young":
        hours = limit("gates", "queue_max_hours") / 2
    fx.ace_items([fx.ace_item(1, hours, kw.pop("pile"), **kw)])
    assert fx.run() == 0
    assert raised(fx, "inbox-stale") == []
    assert fx.notified() == []


# alarm-stale ----------------------------------------------------------------
def test_alarm_stale_fires(fx):
    old = limit("alarms", "alarm_open_hours") + 1
    fx.alarm("A-S1-1", old)
    fx.ace_items(
        [fx.ace_item(1, old, "office", refs=["A-S1-1"])]
    )  # known to the inbox, but still in the office pile
    assert fx.run() == 0
    items = raised(fx, "alarm-stale")
    assert len(items) == 1
    assert_entry(items[0], "alarm-stale")
    assert raised(fx, "inbox-incomplete") == []


@pytest.mark.parametrize("case", ["young", "closed", "reached"])
def test_alarm_stale_does_not_fire(fx, case):
    old = limit("alarms", "alarm_open_hours") + 1
    if case == "young":
        young = limit("alarms", "alarm_open_hours") / 2
        fx.alarm("A-S1-1", young)
        fx.ace_items([fx.ace_item(1, young, "now", refs=["A-S1-1"])])
    elif case == "closed":
        fx.alarm("A-S1-1", old)
        fx.alarm("A-S1-2", 0.5, state="closed", closes="A-S1-1")
    else:
        fx.alarm("A-S1-1", old)
        fx.ace_items([fx.ace_item(1, old, "now", refs=["A-S1-1"])])
    assert fx.run() == 0
    assert raised(fx, "alarm-stale") == []


# gate-pm-silent ---------------------------------------------------------------
def test_gate_pm_silent_fires(fx):
    fx.moving(hours_ago=0.5)  # work is moving; ACE.yaml untouched for 48 h
    assert fx.run() == 0
    items = raised(fx, "gate-pm-silent")
    assert len(items) == 1
    assert_entry(items[0], "gate-pm-silent")


def test_gate_pm_silent_does_not_fire_when_gate_pm_active(fx):
    fx.moving(hours_ago=0.5)
    fx.ace_items([fx.ace_item(1, 1, "now")])
    fx.commit(
        "S0/records: triage", hours_ago=1, author="gate-pm"
    )  # within gate_pm_silent_hours (2)
    assert fx.run() == 0
    assert raised(fx, "gate-pm-silent") == []


def test_gate_pm_silent_does_not_fire_when_nothing_moves(fx):
    fx.moving(hours_ago=limit("gates", "moving_hours") + 1)  # older than moving_hours
    assert fx.run() == 0
    assert raised(fx, "gate-pm-silent") == []


def test_worklog_write_alone_counts_as_moving(fx):
    fx.jsonl(
        "worklog",
        {
            "ts": iso(NOW - __import__("datetime").timedelta(minutes=20)),
            "subsystem": "S0",
        },
    )
    # no new commit: the worklog's own last line is the signal
    assert fx.run() == 0
    assert len(raised(fx, "gate-pm-silent")) == 1


# inbox-incomplete -------------------------------------------------------------
def test_inbox_incomplete_fires_for_an_alarm_missing_from_the_ace_inbox(fx):
    fx.alarm("A-S1-1", 2)
    assert fx.run() == 0
    items = raised(fx, "inbox-incomplete")
    assert len(items) == 1
    assert_entry(items[0], "inbox-incomplete")
    assert "A-S1-1" in items[0]["text"]


def test_inbox_incomplete_copies_a_missing_auditor_exception(fx):
    ts = iso(NOW - __import__("datetime").timedelta(hours=3))
    fx.jsonl(
        "register",
        {
            "ts": ts,
            "subsystem": "S0",
            "package": "S0/WP1a",
            "decision": "audit-exception",
            "by": "office",
            "reviewers": [],
            "evidence": [],
            "corrects": "2027-01-01T00:00Z",
            "note": "triage held back",
        },
    )
    assert fx.run() == 0
    assert len(raised(fx, "inbox-incomplete")) == 1
    assert fx.ace()["items"] == []  # nothing tracked is written: the copy is a request
    ace_items = fx.drained()[1]["items"]
    assert len(ace_items) == 1
    assert (
        ace_items[0]["kind"] == "audit-exception"
        and ace_items[0]["source"] == "watchdog"
    )
    assert ts in ace_items[0]["text"] or ts in ace_items[0].get("refs", [])
    assert list(validator("inbox.schema.yaml").iter_errors(fx.drained()[1])) == []
    # and a second run does not queue it again
    assert fx.run() == 0
    assert len(fx.drained()[1]["items"]) == 1
    assert len(fx.requests("watchdog-entry")) == 2  # the entry and the copy, one each


@pytest.mark.parametrize("case", ["young", "present"])
def test_inbox_incomplete_does_not_fire(fx, case):
    fx.alarm("A-S1-1", 0.5 if case == "young" else 3)
    if case == "present":
        fx.ace_items([fx.ace_item(1, 3, "now", refs=["A-S1-1"])])
    assert fx.run() == 0
    assert raised(fx, "inbox-incomplete") == []


# audit-missed -------------------------------------------------------------------
def audit(fx, hours_old):
    fx.jsonl(
        "register",
        {
            "ts": iso(NOW - __import__("datetime").timedelta(hours=hours_old)),
            "subsystem": "S0",
            "package": "S0/WP1a",
            "decision": "approved",
            "by": "auditor",
            "reviewers": [],
            "evidence": [],
            "note": "audit",
        },
    )


def test_audit_missed_fires(fx):
    audit(fx, audit_hours() + 1)  # one hour past the register_audit cadence
    fx.moving(0.5)
    assert fx.run() == 0
    items = raised(fx, "audit-missed")
    assert len(items) == 1
    assert_entry(items[0], "audit-missed")


@pytest.mark.parametrize("case", ["recent-audit", "not-moving"])
def test_audit_missed_does_not_fire(fx, case):
    if case == "recent-audit":
        audit(fx, audit_hours() / 2)
        fx.moving(0.5)
    else:
        audit(fx, audit_hours() + 8)
        fx.moving(10)
    assert fx.run() == 0
    assert raised(fx, "audit-missed") == []


# chief-engineer-waiting ---------------------------------------------------------
def ce_item(fx, days_old, kind, refs=None):
    doc = {
        "owner": "chief-engineer",
        "items": [
            {
                "id": "IN-CE-1",
                "ts": iso(NOW - __import__("datetime").timedelta(days=days_old)),
                "source": "ACE",
                "kind": kind,
                "text": "waits",
                "refs": refs or [],
                "state": "open",
            }
        ],
    }
    import yaml

    (fx.root / "ops" / "inbox" / "chief-engineer.yaml").write_text(
        yaml.safe_dump(doc, sort_keys=False)
    )
    fx.commit("S0/records: ce item", hours_ago=47, author="ACE")


def test_chief_engineer_waiting_fires(fx):
    ce_item(fx, 4, "gate", ["gate:phase-0-accepted"])
    assert fx.run() == 0
    items = raised(fx, "chief-engineer-waiting")
    assert len(items) == 1
    assert_entry(items[0], "chief-engineer-waiting")
    assert items[0]["id"] != "IN-CE-1"


@pytest.mark.parametrize("days_old,kind", [(2, "gate"), (10, "other")])
def test_chief_engineer_waiting_does_not_fire(fx, days_old, kind):
    ce_item(fx, days_old, kind)
    assert fx.run() == 0
    assert raised(fx, "chief-engineer-waiting") == []


def test_cadence_text_is_parsed_from_limits(wd):
    assert wd.interval_hours("hourly", {}) == 1
    assert wd.interval_hours("every 6 hours", {}) == 6
    assert wd.interval_hours("daily", {}) == 24
    assert wd.interval_hours("weekly", {}) == 168
    assert (
        wd.interval_hours("each reporting window", {"reporting_window": "daily"}) == 24
    )
