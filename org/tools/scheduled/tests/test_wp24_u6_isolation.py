"""S0/WP24-U6: one watchdog check that raises does not stop the others or the heartbeat; the audit-missed code reads a
malformed register line without raising; only a `by: PM` approval can be an unaudited one."""

from datetime import timedelta

import pytest
from conftest import NOW, iso, real_limits

AUDIT = int(real_limits()["cadence"]["register_audit"].split()[1])
QUEUE_MAX = real_limits()["gates"]["queue_max_hours"]


def ago(hours):
    return iso(NOW - timedelta(hours=hours))


def approval(ts, by="PM", decision="approved"):
    return {
        "ts": ts,
        "subsystem": "S3",
        "package": "S3/WP1",
        "decision": decision,
        "by": by,
        "reviewers": [],
        "evidence": [],
        "note": "",
    }


def recent_unrelated_audit(fx):
    """An audit that ran an hour ago and cites some other entry: the 'no audit ran' branch stays quiet."""
    fx.jsonl(
        "register",
        {
            "ts": ago(1),
            "subsystem": "S3",
            "package": None,
            "decision": "audit-held",
            "by": "auditor",
            "reviewers": ["register-auditor"],
            "evidence": [],
            "corrects": ago(AUDIT + 30),
            "note": "",
        },
    )


MALFORMED = {
    "no-ts": {"by": "PM", "decision": "approved"},
    "unparseable-ts": {"by": "PM", "decision": "approved", "ts": "yesterday"},
    "corrects-a-list": {
        "by": "auditor",
        "decision": "audit-held",
        "ts": "2027-01-10T10:00:00Z",
        "corrects": ["a", "b"],
    },
    "auditor-without-ts": {"by": "auditor", "decision": "audit-held"},
}


# ---- the audit-missed code tolerates a malformed register line


@pytest.mark.parametrize("line", MALFORMED)
def test_a_malformed_register_line_is_skipped_and_the_valid_approval_still_fires(
    fx, line
):
    """A pass certifies: a register line with no ts, an unparseable ts or a list `corrects` does not stop `audit-missed` reading the rest, and an uncited PM approval older than the cadence still raises it."""
    fx.jsonl("register", MALFORMED[line])
    fx.jsonl("register", approval(ago(AUDIT + 1)))
    recent_unrelated_audit(fx)
    fx.moving(hours_ago=0.5)
    assert fx.run() == 0
    assert len(fx.ce_items("audit-missed")) == 1


# ---- one raising check does not stop the run


@pytest.mark.parametrize("line", MALFORMED)
def test_a_malformed_register_line_never_stops_the_other_checks_or_the_heartbeat(
    fx, line
):
    """A pass certifies: with a malformed register line in the tree the run exits 0, stamps the heartbeat, and another check (inbox-stale) still queues its entry."""
    fx.jsonl("register", MALFORMED[line])
    fx.ace_items([fx.ace_item(1, QUEUE_MAX + 1, "queue")])
    fx.moving(hours_ago=0.5)
    assert fx.run() == 0
    assert fx.state.read_text().strip() == iso(NOW)
    assert len(fx.ce_items("inbox-stale")) == 1


def test_a_check_that_raises_becomes_one_fixed_finding_and_the_rest_run(fx, wd):
    """A pass certifies: a check that raises queues one entry naming it, without the exception text; the other checks queue theirs and the heartbeat is stamped."""

    def check_boom(r):
        raise RuntimeError("SECRET register content")

    wd.CHECKS.insert(0, check_boom)
    try:
        fx.ace_items([fx.ace_item(1, QUEUE_MAX + 1, "queue")])
        assert fx.run() == 0
    finally:
        wd.CHECKS.remove(check_boom)
    assert fx.state.read_text().strip() == iso(NOW)
    boom = fx.ce_items("boom")
    assert len(boom) == 1
    assert "SECRET" not in boom[0]["text"]
    assert "boom" in boom[0]["text"]
    assert len(fx.ce_items("inbox-stale")) == 1


# ---- only a by: PM approved entry can be unaudited


@pytest.mark.parametrize(
    "by, decision",
    [("ACE", "approved"), ("office", "approved"), ("PM", "accepted")],
)
def test_only_a_pm_approval_fires_the_unaudited_condition(fx, by, decision):
    """A pass certifies: an old approval made by the ACE or by office, or a PM decision that is not `approved`, with no audit citing it does not raise `audit-missed`."""
    fx.jsonl("register", approval(ago(AUDIT + 1), by=by, decision=decision))
    recent_unrelated_audit(fx)
    fx.moving(hours_ago=0.5)
    assert fx.run() == 0
    assert fx.ce_items("audit-missed") == []
