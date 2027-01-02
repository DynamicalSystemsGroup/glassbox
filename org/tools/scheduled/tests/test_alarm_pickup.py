"""S0/WP24-R4 (unit U5): the watchdog gives an open alarm with no item its item, once.

What a pass means: an open alarm that reached the log without an item in the ACE's inbox, older than the gate latency
target, is given its item by a queued request (as a missing auditor exception is), in the pile its trigger's triage
gives; a second run queues nothing more; a young alarm, one with an item, and a closed one are left alone.
"""

import shutil
from datetime import timedelta
from pathlib import Path

import pytest
from conftest import NOW, iso, real_limits, validator

REAL_SIGNALS = Path(__file__).resolve().parents[3] / "signals.yaml"


@pytest.fixture
def tree(fx):
    (fx.root / "org").mkdir(exist_ok=True)
    shutil.copy(REAL_SIGNALS, fx.root / "org" / "signals.yaml")
    return fx


def late_hours():
    return real_limits()["gates"]["latency_target_hours"] + 1


def planted(fx, aid, trigger, hours_old):
    fx.jsonl(
        "alarms",
        {
            "ts": iso(NOW - timedelta(hours=hours_old)),
            "id": aid,
            "raised_by": "S1",
            "trigger": trigger,
            "scope": "S1",
            "text": "a hand-raised alarm",
            "state": "open",
        },
    )


def alarm_items(fx):
    return [i for i in fx.drained()[1]["items"] if i["kind"] == "alarm"]


@pytest.mark.parametrize(
    ("trigger", "pile"), [("dev-red", "office"), ("trust-breach", "now")]
)
def test_an_alarm_with_no_item_is_given_one_in_the_pile_of_its_triage(
    tree, trigger, pile
):
    planted(tree, "A-S1-1", trigger, late_hours())
    assert tree.run() == 0
    assert (
        tree.ace()["items"] == []
    )  # nothing tracked is written: the item is a request
    (item,) = alarm_items(tree)
    assert item["refs"] == ["A-S1-1"]
    assert item["source"] == "watchdog" and item["state"] == "open"
    assert item["pile"] == pile
    assert "a hand-raised alarm" in item["text"]
    assert list(validator("inbox.schema.yaml").iter_errors(tree.drained()[1])) == []


def test_the_pickup_is_once_and_not_twice(tree):
    planted(tree, "A-S1-1", "dev-red", late_hours())
    assert tree.run() == 0

    def mine():
        return [
            r
            for r in tree.requests("watchdog-entry")
            if r["payload"]["ref"] == "A-S1-1"
        ]

    first = mine()
    assert len(first) == 1
    assert tree.run(now=NOW + timedelta(minutes=10)) == 0
    assert mine() == first  # the same request, not written again at the later time
    assert len(tree.requests("watchdog-entry")) == 2  # the entry and the item, one each
    assert len(alarm_items(tree)) == 1


def test_an_alarm_with_an_item_a_young_one_and_a_closed_one_get_none(tree):
    planted(tree, "A-S1-1", "dev-red", late_hours())
    tree.ace_items([tree.ace_item(1, 3, "office", refs=["A-S1-1"])])
    planted(tree, "A-S1-2", "dev-red", 0.2)
    planted(tree, "A-S1-3", "dev-red", late_hours())
    tree.jsonl(
        "alarms",
        {
            "ts": iso(NOW - timedelta(hours=0.5)),
            "id": "A-S0-9",
            "raised_by": "S0",
            "scope": "S1",
            "text": "closed",
            "state": "closed",
            "closes": "A-S1-3",
        },
    )
    assert tree.run() == 0
    assert [i for i in alarm_items(tree) if i["source"] == "watchdog"] == []
    # nor is a request queued for any of the three (the drain would absorb a spurious one)
    refs = {r["payload"]["ref"] for r in tree.requests("watchdog-entry")}
    assert refs.isdisjoint({"A-S1-1", "A-S1-2", "A-S1-3"}), refs
