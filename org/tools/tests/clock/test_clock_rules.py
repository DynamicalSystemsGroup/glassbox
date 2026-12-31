"""`ts-in-future` (S0/WP2c R8): a line more than 2 minutes ahead of the clock (or of `--now`) is a finding."""

import json

import pytest
from clockhelpers import NOW, WORKLOG, build_tree, check

LINE = {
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


def log(*stamps):
    return "".join(json.dumps({"ts": t, **LINE}) + "\n" for t in stamps)


def future(tree_dir, text, now=NOW):
    tree = build_tree(tree_dir, WORKLOG, text)
    code, lines = check(tree, now)
    return code, [x for x in lines if x.startswith("ts-in-future")]


def test_three_minutes_ahead_is_a_finding(tmp_path):
    code, found = future(tmp_path, log("2027-01-05T12:03:00Z"))
    assert code == 1
    assert found == [
        "ts-in-future ops/logs/worklog.jsonl:1: `ts` 2027-01-05T12:03:00Z is more than 2 minutes ahead of the clock 2027-01-05T12:00:00Z"
    ]


@pytest.mark.parametrize(
    "ts", ["2027-01-05T12:01:00Z", "2027-01-05T12:02:00Z", "2027-01-05T11:00:00Z"]
)
def test_within_the_skew_or_past_is_not(tmp_path, ts):
    assert future(tmp_path, log(ts))[1] == []


def test_the_clock_is_now(tmp_path):
    assert (
        future(tmp_path, log("2027-01-05T12:03:00Z"), "2027-01-05T12:01:30Z")[1] == []
    )


def test_only_the_late_line_is_named(tmp_path):
    text = log("2027-01-05T11:00:00Z", "2027-01-05T12:09:00Z", "2027-01-05T11:30:00Z")
    found = future(tmp_path, text)[1]
    assert len(found) == 1 and ".jsonl:2:" in found[0]


def test_a_superseded_line_is_not_named(tmp_path):
    bad = {"ts": "2027-01-05T13:00:00Z", **LINE}
    fix = {"ts": "2027-01-05T11:00:00Z", "corrects": bad["ts"], **LINE}
    text = json.dumps(bad) + "\n" + json.dumps(fix) + "\n"
    assert future(tmp_path, text)[1] == []


def test_a_line_before_the_cutoff_is_exempt(tmp_path):
    # the cutoff is in the past of the clock, so a pre-cutoff line cannot be ahead of it
    assert future(tmp_path, log("2020-01-01T00:00:00Z"))[1] == []
