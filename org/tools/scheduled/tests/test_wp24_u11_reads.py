"""S0/WP24-U11: the watchdog's read helpers (`open_alarms`, the alarms and channel loops of `missing_from_ace`, and
`moving()` over the worklog) skip a line that is not a dict or whose ts is missing, unparseable or not a string, and the
rest of each check still runs. 3 files (alarms, channel, worklog) times 6 lines, each beside a valid missing auditor
exception and an over-full queue."""

from datetime import timedelta

import pytest
from conftest import NOW, Fx, ci_run, iso, real_limits, write_fake_gh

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
    if line == "valid-control":
        fx.jsonl(file, CONTROL[file]())
    elif line is not None:  # None: the baseline, with nothing planted
        fx.jsonl(file, LINES[line])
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
    fx, fake_gh_on_path, capsys, tmp_path, wd, file, line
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
    # the skipped line is counted and said: one fixed-phrase finding for its file, none for the valid control
    assert counts(items) == (
        {}
        if line == "valid-control"
        else {file: f"{file}: 1 unreadable line(s) skipped"}
    )
    if line != "valid-control":
        # a bad line changes no other finding: the run with nothing planted says the same, count finding apart
        (tmp_path / "base").mkdir()
        base = Fx(tmp_path / "base", wd)
        plant(base, fake_gh_on_path, file, None)
        assert base.run() == 0
        assert counts(item_texts(base)) == {}
        assert others(items) == others(item_texts(base))


def others(items):
    """The watchdog items that are not the unreadable-line findings, as a comparable sorted list."""
    return sorted(
        (f, tuple(refs), k, t) for f, refs, k, t in items if not is_count(refs)
    )


def is_count(refs):
    return any(r.startswith("watchdog:unreadable-") for r in refs)


def counts(items):
    """{file: the finding's detail} of the unreadable-line findings queued, exactly one per file, in the chief engineer's
    inbox and nowhere else; the text is the fixed phrase and nothing of the line."""
    out = {}
    for f, refs, _k, t in items:
        if is_count(refs):
            assert f == "ce"
            name = refs[0].removeprefix("watchdog:unreadable-")
            assert name not in out, f"two findings for {name}"
            assert MARK not in t
            assert t.startswith(f"watchdog unreadable-{name}: ")
            out[name] = t.split(": ", 1)[1].split("; age")[0]
    return out


def test_two_bad_lines_in_one_file_are_counted_once_each_not_once_per_reader(
    fx, fake_gh_on_path, capsys
):
    """A pass certifies: two unreadable lines in the alarms file (read by alarm-stale, ci-red and missing_from_ace alike) give one finding that says 2, and the good lines still give their findings."""
    plant(fx, fake_gh_on_path, "alarms", "bare-string")
    fx.jsonl("alarms", LINES["no-ts-open-alarm"])
    assert fx.run() == 0
    assert capsys.readouterr().err.strip() == ""
    items = item_texts(fx)
    assert counts(items) == {"alarms": "alarms: 2 unreadable line(s) skipped"}
    assert "A-S1-1" in real(items, "alarm-stale", "ce")
    real(items, "ci-red", "ace")
    real(items, "inbox-incomplete", "ce")


def test_each_file_has_its_own_finding_with_its_own_count(fx, fake_gh_on_path, capsys):
    """A pass certifies: bad lines in the alarms (1), channel (2), worklog (3) and register (1) files give four findings, one per file, each with its own N and no line content."""
    plant(fx, fake_gh_on_path, "alarms", "bare-string")
    for n in range(2):
        fx.jsonl("channel", LINES["no-ts"] if n else LINES["bare-string"])
    for n in range(3):
        fx.jsonl("worklog", LINES["bad-ts"] if n else LINES["bare-string"])
    fx.jsonl("register", MARK + "-register")
    assert fx.run() == 0
    assert capsys.readouterr().err.strip() == ""
    items = item_texts(fx)
    assert counts(items) == {
        "alarms": "alarms: 1 unreadable line(s) skipped",
        "channel": "channel: 2 unreadable line(s) skipped",
        "worklog": "worklog: 3 unreadable line(s) skipped",
        "register": "register: 1 unreadable line(s) skipped",
    }
    assert len([t for *_r, t in items if COULD_NOT_RUN in t]) == 0
    assert (
        len([1 for f, _r, k, _t in items if f == "ace" and k == "audit-exception"]) == 1
    )


def test_a_no_ts_closing_line_does_not_close_the_alarm_it_names(fx, fake_gh_on_path):
    """A pass certifies: a closed-alarm line with no ts that names A-S1-1 in `closes` does not close it, so alarm-stale still fires for A-S1-1, and the alarms file's count finding says 1."""
    plant(fx, fake_gh_on_path, "alarms", None)
    fx.jsonl("alarms", {"id": "A-S1-c", "state": "closed", "closes": "A-S1-1"})
    assert fx.run() == 0
    items = item_texts(fx)
    assert "A-S1-1" in real(items, "alarm-stale", "ce")
    assert counts(items) == {"alarms": "alarms: 1 unreadable line(s) skipped"}


def test_a_no_ts_open_dev_red_alarm_no_longer_suppresses_ci_red(fx, fake_gh_on_path):
    """A pass certifies: an open dev-red alarm with no ts is skipped and counted, so it does not suppress ci-red (a dev-red alarm with a ts does, as before)."""
    plant(fx, fake_gh_on_path, "alarms", None)
    fx.jsonl(
        "alarms",
        {"id": "A-S1-5", "state": "open", "trigger": "dev-red", "text": MARK},
    )
    assert fx.run() == 0
    items = item_texts(fx)
    assert "CI on dev is red" in real(items, "ci-red", "ace")
    assert counts(items) == {"alarms": "alarms: 1 unreadable line(s) skipped"}


def test_a_dev_red_alarm_with_a_ts_still_suppresses_ci_red(fx, fake_gh_on_path):
    """A pass certifies: the control for the test above, an open dev-red alarm with a ts, suppresses ci-red and gives no count finding."""
    plant(fx, fake_gh_on_path, "alarms", None)
    fx.jsonl("alarms", dict(valid_alarm("A-S1-5"), trigger="dev-red"))
    assert fx.run() == 0
    items = item_texts(fx)
    assert [1 for f, refs, *_ in items if "watchdog:ci-red" in refs] == []
    assert counts(items) == {}
