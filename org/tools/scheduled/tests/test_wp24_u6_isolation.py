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
    "not-a-dict": "a bare string where a record should be",
}


def real_audit_missed(fx):
    """The one `audit-missed` entry, asserted to be the check's own finding and not the 'could not run' fallback that
    `run_checks` writes when a check raises (which carries the same check id)."""
    items = fx.ce_items("audit-missed")
    assert len(items) == 1
    assert "PM approval(s) older than" in items[0]["text"]
    assert "could not run" not in items[0]["text"]
    return items[0]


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
    real_audit_missed(fx)


def test_an_offset_format_ts_is_skipped_silently_a_known_blind_spot(fx):
    """Pinned, not widened: a PM approval whose `ts` is `2027-01-01T00:00:00+00:00` is not read by the watchdog's parse_ts,
    so it is never reported unaudited. The register schema (`utc`, ending in Z) forbids that form, and `records.py check`
    refuses it; that, not the watchdog, is what keeps it out of the register."""
    fx.jsonl("register", approval("2027-01-01T00:00:00+00:00"))
    recent_unrelated_audit(fx)
    fx.moving(hours_ago=0.5)
    assert fx.run() == 0
    assert fx.ce_items("audit-missed") == []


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


# ---- the copy of a missing auditor exception survives a malformed register line

BAD_EXCEPTIONS = {
    "no-ts": {"by": "office", "decision": "audit-exception"},
    "yesterday": {"by": "office", "decision": "audit-exception", "ts": "yesterday"},
    "ts-5": {"by": "office", "decision": "audit-exception", "ts": 5},
    "not-a-dict": "a bare string where a record should be",
}


@pytest.mark.parametrize("line", BAD_EXCEPTIONS)
def test_a_malformed_register_line_does_not_cost_the_exception_copy_or_the_notices(
    fx, line
):
    """A pass certifies: with an audit-exception line that has no ts, an unreadable ts or a non-string ts, or a line that is not a record at all, the run exits 0, still copies a valid missing auditor exception to the ACE's inbox, raises `inbox-incomplete` and notifies for another check."""
    fx.jsonl("register", BAD_EXCEPTIONS[line])
    ts = ago(3)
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
    fx.ace_items([fx.ace_item(1, QUEUE_MAX + 1, "queue")])
    assert fx.run() == 0
    assert len(fx.ce_items("inbox-incomplete")) == 1
    assert [
        i["kind"] for i in fx.drained()[1]["items"] if i["source"] == "watchdog"
    ] == ["audit-exception"]
    assert len(fx.notified()) >= 1


# ---- the wrap around the copies: what it does when the guard does not help

PHRASE = "watchdog: could not read the records for the missing-from-ACE copies"
SECRET = "SECRET-REGISTER-TEXT"

# lines the alarms and channel loops of `missing_from_ace` cannot read (they are not guarded, by design of this unit)
UNREADABLE = {
    "alarms-bare-string": ("alarms", SECRET),
    "channel-bare-string": ("channel", SECRET),
    "open-alarm-without-ts": (
        "alarms",
        {"id": "A-S1-9", "state": "open", "trigger": "dev-red", "text": SECRET},
    ),
    "blocker-post-without-ts": (
        "channel",
        {"from": "S1", "to": ["ACE"], "topic": "blocker", "text": SECRET},
    ),
}


@pytest.mark.parametrize("case", UNREADABLE)
def test_the_wrap_alone_keeps_the_run_alive_and_says_only_the_fixed_phrase(
    fx, capsys, case
):
    """A pass certifies: when a line the guard does not cover makes `missing_from_ace` raise, the run still exits 0 and stamps the heartbeat, and stderr carries the fixed phrase and nothing of the bad line or of the exception."""
    log, line = UNREADABLE[case]
    fx.jsonl(log, line)
    assert fx.run() == 0
    err = capsys.readouterr().err
    assert (
        err.strip() == PHRASE
    )  # the fixed phrase and nothing else: no exception, no line
    assert SECRET not in err
    assert fx.state.read_text().strip() == iso(NOW)
