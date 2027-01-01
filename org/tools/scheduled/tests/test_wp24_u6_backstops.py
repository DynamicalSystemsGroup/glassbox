"""S0/WP24-R5: each clock warning's backstop fires, in the watchdog, in the cases the warning covers.

The pairing is read from the rule files (`CLOCK_RULES`), so remapping a warning to a check that does not fire for its cases
turns a test here red. A case is a throwaway records repository (the conftest's `fx`) holding what the old rule flagged; the
watchdog runs on it, and the check the rule file names must queue an entry.
"""

import sys
from datetime import timedelta

import pytest
from conftest import NOW, REPO, iso, real_limits

TOOLS = REPO / "org" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from recordslib.discovery import discover_rules


def clock_rules():
    out = {}
    for mod in discover_rules():
        out.update(getattr(mod, "CLOCK_RULES", {}))
    return out


def ago(hours):
    return iso(NOW - timedelta(hours=hours))


LAT = real_limits()["gates"]["latency_target_hours"]
ALARM_OPEN = real_limits()["alarms"]["alarm_open_hours"]
AUDIT = int(real_limits()["cadence"]["register_audit"].split()[1])


def raised(fx, rule):
    """The watchdog's entries for the check the rule file names as the backstop of `rule`."""
    assert fx.run() == 0
    return fx.ce_items(clock_rules()[rule])


def alarm(fx, trigger="dev-red", hours_old=LAT + 1, aid="A-S1-1"):
    fx.jsonl(
        "alarms",
        {
            "ts": ago(hours_old),
            "id": aid,
            "raised_by": "S1",
            "scope": "S1",
            "text": "t",
            "state": "open",
            "trigger": trigger,
        },
    )


def escalation(fx, hours_old):
    fx.jsonl(
        "channel",
        {
            "ts": ago(hours_old),
            "from": "S1",
            "to": ["ACE"],
            "topic": "blocker",
            "text": "stuck",
        },
    )
    return ago(hours_old)


# ---- inbox-missing: an open alarm or PM escalation with no item after the latency target


def test_an_alarm_with_no_item_after_the_target_raises_the_inbox_missing_backstop(fx):
    """A pass certifies: the check named for `inbox-missing` queues an entry for an open alarm with no inbox item older than the target."""
    alarm(fx)
    assert len(raised(fx, "inbox-missing")) == 1


def test_an_escalation_with_no_item_after_the_target_raises_the_inbox_missing_backstop(
    fx,
):
    """A pass certifies: the same, for a PM escalation (a blocker post to the ACE) with no inbox item."""
    escalation(fx, LAT + 1)
    assert len(raised(fx, "inbox-missing")) == 1


# ---- register-pm-unaudited: a PM approval with no register audit in the audit window


def test_a_pm_approval_with_no_audit_in_the_window_raises_the_register_backstop(fx):
    """A pass certifies: with work moving, the check named for `register-pm-unaudited` queues an entry for a PM approval older than the audit cadence with no audit."""
    fx.jsonl(
        "register",
        {
            "ts": ago(AUDIT + 1),
            "subsystem": "S3",
            "package": "S3/WP1",
            "decision": "approved",
            "by": "PM",
            "reviewers": [],
            "evidence": [],
            "note": "",
        },
    )
    fx.moving(hours_ago=0.5)
    assert len(raised(fx, "register-pm-unaudited")) == 1


def pm_approval(fx, ts):
    fx.jsonl(
        "register",
        {
            "ts": ts,
            "subsystem": "S3",
            "package": "S3/WP1",
            "decision": "approved",
            "by": "PM",
            "reviewers": [],
            "evidence": [],
            "note": "",
        },
    )


def audit_entry(fx, hours_old, corrects):
    fx.jsonl(
        "register",
        {
            "ts": ago(hours_old),
            "subsystem": "S3",
            "package": None,
            "decision": "audit-held",
            "by": "auditor",
            "reviewers": ["register-auditor"],
            "evidence": [],
            "corrects": corrects,
            "note": "",
        },
    )


def test_an_audit_of_another_entry_in_the_window_does_not_silence_the_backstop(fx):
    """A pass certifies: a recent audit entry that cites a different approval does not stop `register-pm-unaudited`'s backstop firing for an uncited PM approval older than the cadence."""
    pm_approval(fx, ago(AUDIT + 1))
    audit_entry(fx, 1, corrects=ago(AUDIT + 5))
    fx.moving(hours_ago=0.5)
    assert len(raised(fx, "register-pm-unaudited")) == 1


def test_an_audit_entry_citing_the_approval_silences_the_backstop(fx):
    """A pass certifies: a recent audit entry whose `corrects` is the approval's `ts` leaves that approval audited, so the backstop does not fire."""
    ts = ago(AUDIT + 1)
    pm_approval(fx, ts)
    audit_entry(fx, 1, corrects=ts)
    fx.moving(hours_ago=0.5)
    assert raised(fx, "register-pm-unaudited") == []


def test_a_pm_approval_younger_than_the_cadence_does_not_fire_the_backstop(fx):
    """A pass certifies: an approval inside the cadence is not yet unaudited, even beside an audit entry citing another."""
    pm_approval(fx, ago(AUDIT - 1))
    audit_entry(fx, 1, corrects=ago(AUDIT + 5))
    fx.moving(hours_ago=0.5)
    assert raised(fx, "register-pm-unaudited") == []


# ---- inbox-late: an item present but made later than the latency target


def test_a_late_item_in_the_office_pile_raises_the_inbox_late_backstop_once_the_alarm_is_old(
    fx,
):
    """A pass certifies: the check named for `inbox-late` queues an entry for an office-triaged alarm, open past alarm_open_hours, whose item came later than the target and sits in the office pile."""
    alarm(fx, hours_old=ALARM_OPEN + 1)
    fx.ace_items(
        [
            fx.ace_item(
                1, ALARM_OPEN + 1 - 2 * LAT, "office", refs=["A-S1-1"], kind="alarm"
            )
        ]
    )
    assert len(raised(fx, "inbox-late")) == 1


GAP = (
    "no existing watchdog check fires for this case of `inbox-late`: S0/WP24-U6 reports it to the ACE "
    "(a new check is a new requirement)"
)


@pytest.mark.xfail(strict=True, reason=GAP)
def test_a_late_item_in_the_now_pile_raises_some_watchdog_check(fx):
    """Wanted: a now-triaged alarm whose item is in the now pile but came later than the target raises a watchdog entry."""
    alarm(fx, trigger="trust-breach", hours_old=ALARM_OPEN + 1)
    fx.ace_items(
        [fx.ace_item(1, ALARM_OPEN + 1 - 2 * LAT, "now", refs=["A-S1-1"], kind="alarm")]
    )
    assert fx.run() == 0
    assert fx.ce_items() != []


@pytest.mark.xfail(strict=True, reason=GAP)
def test_a_late_item_for_an_escalation_raises_some_watchdog_check(fx):
    """Wanted: a blocker post whose item came later than the target (true for as long as the post exists) raises a watchdog entry."""
    ts = escalation(fx, 30)
    fx.ace_items([fx.ace_item(1, 30 - 2 * LAT, "office", refs=[ts], kind="escalation")])
    assert fx.run() == 0
    assert fx.ce_items() != []
