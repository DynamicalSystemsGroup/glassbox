"""S0/WP24-U11: the watchdog's read helpers (`open_alarms`, the alarms and channel loops of `missing_from_ace`, and
`moving()` over the worklog) skip a line that is not a dict or whose ts is missing, unparseable or not a string, and the
rest of each check still runs. 3 files (alarms, channel, worklog) times 6 lines, each beside a valid missing auditor
exception and an over-full queue."""

from datetime import timedelta

import pytest
from conftest import NOW, ci_run, iso, real_limits, write_fake_gh

AUDIT = int(real_limits()["cadence"]["register_audit"].split()[1])
QUEUE_MAX = real_limits()["gates"]["queue_max_hours"]
MARK = "U11-PLANTED-MARKER"
COULD_NOT_RUN = "could not run on the records as they stand"


def ago(hours):
    return iso(NOW - timedelta(hours=hours))


def valid_alarm(aid, hours_old=6):
    return {
        "ts": ago(hours_old),
        "id": aid,
        "raised_by": "S1",
        "scope": "S1",
        "trigger": "other",
        "text": "a valid stale alarm",
        "state": "open",
    }


def valid_post(hours_old=3):
    return {
        "ts": ago(hours_old),
        "from": "S2",
        "to": ["ACE"],
        "topic": "blocker",
        "text": "a valid blocker post",
    }


def valid_worklog(hours_old=0.5):
    return {"ts": ago(hours_old), "agent": "S1", "text": "a valid worklog line"}


# the six lines planted in each of the three files; each is shaped so that every loop that reads it reaches its ts
LINES = {
    "bare-string": MARK + "-bare",
    "no-ts": {
        "id": "A-S1-7",
        "state": "open",
        "trigger": "other",
        "from": "S1",
        "to": ["ACE"],
        "topic": "blocker",
        "text": MARK,
    },
    "bad-ts": {
        "ts": MARK + "-bad-ts",
        "id": "A-S1-8",
        "state": "open",
        "trigger": "other",
        "from": "S1",
        "to": ["ACE"],
        "topic": "blocker",
        "text": MARK,
    },
    "no-ts-blocker-post": {
        "from": "S1",
        "to": ["ACE"],
        "topic": "blocker",
        "text": MARK,
    },
    "no-ts-open-alarm": {
        "id": "A-S1-9",
        "state": "open",
        "trigger": "other",
        "text": MARK,
    },
    "valid-control": None,  # a valid record of the file's own kind
}
CONTROL = {
    "alarms": lambda: valid_alarm("A-S1-2", 5),
    "channel": lambda: valid_post(2),
    "worklog": lambda: valid_worklog(0.4),
}


def exception_line():
    return {
        "ts": ago(3),
        "subsystem": "S0",
        "package": "S0/WP1a",
        "decision": "audit-exception",
        "by": "office",
        "reviewers": [],
        "evidence": [],
        "corrects": "2027-01-01T00:00Z",
        "note": "triage held back",
    }


def pm_approval():
    return {
        "ts": ago(AUDIT + 1),
        "subsystem": "S3",
        "package": "S3/WP1",
        "decision": "approved",
        "by": "PM",
        "reviewers": [],
        "evidence": [],
        "note": "",
    }


def plant(fx, fake_gh_on_path, file, line):
    """The scenario: the planted line first in `file`, then the valid records every check reads."""
    fx.jsonl(file, LINES[line] if line != "valid-control" else CONTROL[file]())
    # valid records, after the planted line, in each file
    fx.jsonl("alarms", valid_alarm("A-S1-1"))
    fx.jsonl("channel", valid_post())
    fx.jsonl("worklog", valid_worklog())
    fx.jsonl("register", exception_line())
    fx.jsonl("register", pm_approval())
    fx.ace_items([fx.ace_item(1, QUEUE_MAX + 1, "queue")])
    # CI on dev red for longer than dev_red_hours
    write_fake_gh(
        fake_gh_on_path,
        [
            ci_run(2, "b" * 40, "failure", NOW - timedelta(hours=3)),
            ci_run(1, "a" * 40, "success", NOW - timedelta(hours=9)),
        ],
    )


CASES = [(f, ln) for f in ("alarms", "channel", "worklog") for ln in LINES]


def item_texts(fx):
    """Every watchdog item the drain would leave, in both inboxes, as (file, refs, kind, text)."""
    ce, ace = fx.drained()
    out = []
    for name, doc in (("ce", ce), ("ace", ace)):
        for i in doc["items"] or []:
            if i.get("source") == "watchdog":
                out.append((name, i.get("refs", []), i.get("kind"), i["text"]))
    return out


def real(items, check, file):
    found = [t for f, refs, _k, t in items if f == file and "watchdog:" + check in refs]
    assert len(found) == 1, f"{check} is not queued exactly once: {found}"
    assert COULD_NOT_RUN not in found[0], f"{check} fell back to could-not-run"
    return found[0]


@pytest.mark.parametrize("file, line", CASES)
def test_a_malformed_line_costs_no_check_and_no_exception_copy(
    fx, fake_gh_on_path, capsys, file, line
):
    """A pass certifies: with one of six lines (a bare string, no ts, a bad ts, a no-ts blocker post, a no-ts open alarm, a valid control) planted in the alarms, channel or worklog file, the run exits 0, copies the valid missing auditor exception to the ACE's inbox, raises alarm-stale, ci-red, audit-missed, gate-pm-silent, inbox-incomplete and inbox-stale each as itself (none as 'could not run'), and stderr carries nothing of the planted line."""
    plant(fx, fake_gh_on_path, file, line)
    assert fx.run() == 0
    err = capsys.readouterr().err
    assert MARK not in err
    assert err.strip() == ""
    items = item_texts(fx)
    # no check fell back to the fixed phrase because of the planted line
    assert not [t for *_rest, t in items if COULD_NOT_RUN in t]
    assert "older than" in real(items, "alarm-stale", "ce")
    assert "A-S1-1" in real(items, "alarm-stale", "ce")
    assert "PM approval(s) older than" in real(items, "audit-missed", "ce")
    assert "no commit has touched" in real(items, "gate-pm-silent", "ce")
    assert "queue pile older than" in real(items, "inbox-stale", "ce")
    assert "CI on dev is red" in real(items, "ci-red", "ace")
    incomplete = real(items, "inbox-incomplete", "ce")
    assert "register audit exception" in incomplete
    assert "alarm A-S1-1" in incomplete
    assert MARK not in incomplete
    # the valid missing auditor exception is copied to the ACE's inbox
    copies = [t for f, _r, k, t in items if f == "ace" and k == "audit-exception"]
    assert len(copies) == 1
    assert "triage held back" in copies[0]
    # the valid post is read beside the planted line, whichever file it sits in
    assert "blocker post of" in incomplete
    if file == "alarms" and line == "valid-control":
        assert "alarm A-S1-2" in incomplete
    assert fx.state.read_text().strip() == iso(NOW)
