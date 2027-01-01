"""S0/WP24-R4 (unit U5): `append` of a raised alarm writes the alarm's item in the ACE's inbox.

What a pass means: after an alarm is appended through the tool, by any writer, its item is in the ACE's inbox at once
(every field the requirement names, valid against inbox.schema.yaml, no earlier byte of the file moved, the number
never one already taken on the worktree or on origin/dev), and a line the tool refuses, or a closing record, writes no
item. Every tree is a throwaway under tmp_path; nothing here names the real records, the real lock or the real inbox.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]
APPEND_TESTS = ROOT / "org" / "tools" / "tests" / "append"
if str(APPEND_TESTS) not in sys.path:
    sys.path.insert(0, str(APPEND_TESTS))

from ahelpers import ALARMS, make_tree, put, run
from recordslib.loader import SCHEMAS
from recordslib.schemas import SchemaRegistry

INBOX = "ops/inbox/ACE.yaml"
HEADER = (
    "# The ACE's inbox: a planted header that must not move\n"
    "owner: ACE\n"
    "gate_pm_stamp: '2027-01-05T09:00:00Z'\n"
    "items:\n"
)
OLD_ITEM = (
    "- id: IN-ACE-{n}\n"
    "  ts: '2027-01-05T08:00:00Z'\n"
    "  source: S3\n"
    "  kind: other\n"
    "  text: planted\n"
    "  pile: queue\n"
    "  state: open\n"
)
ALARM_TS = "2027-01-05T11:30:00Z"  # within the gate latency target of NOW, so the alarm alone passes `check`


def inbox_text(last=4):
    return HEADER + OLD_ITEM.format(n=last)


def alarm(**kw):
    base = {
        "ts": ALARM_TS,
        "id": "A-S3-1",
        "raised_by": "S3",
        "trigger": "dev-red",
        "scope": "S3",
        "text": "dev is red since the merge at noon",
        "state": "open",
    }
    base.update(kw)
    return base


def items(tree):
    return yaml.safe_load((tree / INBOX).read_text())["items"]


@pytest.fixture
def tree(tmp_path):
    t = make_tree(tmp_path)
    put(t, INBOX, inbox_text())
    return t


def test_appending_an_alarm_writes_its_item_with_every_field(tree):
    before = (tree / INBOX).read_bytes()
    code, _, err = run(tree, ALARMS, alarm(), "S0")
    assert code == 0, err
    after = (tree / INBOX).read_bytes()
    assert after.startswith(
        before
    )  # no earlier byte moved: the item is text at the end
    item = items(tree)[-1]
    assert item == {
        "id": "IN-ACE-5",
        "ts": ALARM_TS,
        "source": "S3",
        "kind": "alarm",
        "text": "dev is red since the merge at noon",
        "refs": ["A-S3-1"],
        "pile": "office",
        "state": "open",
    }
    doc = yaml.safe_load(after)
    registry = SchemaRegistry(tree / SCHEMAS)
    assert list(registry.validate("inbox.schema.yaml", doc)) == []
    assert len((tree / ALARMS).read_text().splitlines()) == 1


@pytest.mark.parametrize(
    ("trigger", "pile"), [("dev-red", "office"), ("trust-breach", "now")]
)
def test_the_pile_follows_the_triage_of_the_trigger(tree, trigger, pile):
    assert run(tree, ALARMS, alarm(trigger=trigger), "S3")[0] == 0
    assert items(tree)[-1]["pile"] == pile


def test_two_appends_in_a_row_give_two_numbers(tree):
    assert run(tree, ALARMS, alarm(), "S3")[0] == 0
    assert run(tree, ALARMS, alarm(id="A-S3-2"), "S3")[0] == 0
    assert [i["id"] for i in items(tree)[-2:]] == ["IN-ACE-5", "IN-ACE-6"]


def test_an_empty_inbox_gets_the_first_number(tree):
    put(tree, INBOX, "owner: ACE\nitems: []\n")
    assert run(tree, ALARMS, alarm(), "S3")[0] == 0
    assert [i["id"] for i in items(tree)] == ["IN-ACE-1"]


def git(cwd, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def test_a_number_already_on_origin_dev_is_not_reused(tree):
    # origin/dev has gone on to IN-ACE-9 while this worktree stops at IN-ACE-4
    git(tree, "init", "-q", "-b", "work")
    put(tree, INBOX, inbox_text(last=9))
    git(tree, "add", "-A")
    git(tree, "commit", "-q", "-m", "dev")
    git(tree, "update-ref", "refs/remotes/origin/dev", "HEAD")
    put(tree, INBOX, inbox_text(last=4))
    assert run(tree, ALARMS, alarm(), "S3")[0] == 0
    assert items(tree)[-1]["id"] == "IN-ACE-10"


def test_an_inbox_the_new_item_would_break_is_left_as_it_was(tree):
    # an existing item with no `pile` makes the whole document invalid: nothing is written to the inbox
    broken = HEADER + OLD_ITEM.format(n=4).replace("  pile: queue\n", "")
    put(tree, INBOX, broken)
    before = (tree / INBOX).read_bytes()
    code, _, err = run(tree, ALARMS, alarm(), "S3")
    assert code == 2
    assert "alarm was written" in err and "item was not" in err
    assert len((tree / ALARMS).read_text().splitlines()) == 1  # the alarm line is kept
    assert (tree / INBOX).read_bytes() == before


def test_a_quoted_id_is_not_seen_when_numbering(tree):
    # the documented limit: only a plain `- id: IN-ACE-<n>` line counts
    put(
        tree,
        INBOX,
        inbox_text(last=4) + OLD_ITEM.format(n=9).replace("IN-ACE-9", "'IN-ACE-9'"),
    )
    assert run(tree, ALARMS, alarm(), "S3")[0] == 0
    assert items(tree)[-1]["id"] == "IN-ACE-5"


def test_a_closing_record_writes_no_item(tree):
    put(tree, ALARMS, json.dumps(alarm()) + "\n")
    put(tree, INBOX, inbox_text())
    close = {
        "id": "A-S0-1",
        "raised_by": "S0",
        "scope": "S3",
        "text": "reverted",
        "state": "closed",
        "closes": "A-S3-1",
    }
    before = (tree / INBOX).read_bytes()
    assert run(tree, ALARMS, close, "S0-gate")[0] == 0
    assert (tree / INBOX).read_bytes() == before


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores file modes")
def test_an_item_that_cannot_be_written_leaves_the_alarm_and_exits_non_zero(tree):
    (tree / INBOX).chmod(0o444)
    code, _, err = run(tree, ALARMS, alarm(), "S3")
    assert code != 0
    assert "alarm was written" in err and "item was not" in err
    assert (
        len((tree / ALARMS).read_text().splitlines()) == 1
    )  # an appended line is never taken back


def test_a_line_the_check_refuses_writes_neither(tree):
    put(tree, ALARMS, json.dumps(alarm()) + "\n")
    inbox_before = (tree / INBOX).read_bytes()
    alarms_before = (tree / ALARMS).read_bytes()
    code, _, _ = run(tree, ALARMS, alarm(), "S3")  # the same id again
    assert code == 1
    assert (tree / INBOX).read_bytes() == inbox_before
    assert (tree / ALARMS).read_bytes() == alarms_before


def test_a_tree_with_no_inbox_file_gets_one_with_the_item(tmp_path):
    t = make_tree(tmp_path)
    assert not (t / INBOX).exists()
    assert run(t, ALARMS, alarm(), "S3")[0] == 0
    doc = yaml.safe_load((t / INBOX).read_text())
    assert doc["owner"] == "ACE" and [i["id"] for i in doc["items"]] == ["IN-ACE-1"]
    assert list(SchemaRegistry(t / SCHEMAS).validate("inbox.schema.yaml", doc)) == []
