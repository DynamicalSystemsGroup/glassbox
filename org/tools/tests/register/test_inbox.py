"""Inbox completeness: every open alarm and PM escalation has an item in the ACE's inbox in time (S0/WP2a R9)."""

import pytest
from rhelpers import NOW, alarm, check, inbox, jl, make_tree, put, rule


def tree_with(tmp_path, alarms=(), channel=(), items=()):
    tree = make_tree(tmp_path)
    put(tree, "ops/logs/alarms.jsonl", jl(*alarms))
    put(tree, "ops/logs/channel.jsonl", jl(*channel))
    put(tree, "ops/inbox/ACE.yaml", inbox(*items))
    return tree


def item(**kw):
    d = {
        "id": "IN-ACE-1",
        "ts": "2027-01-04T10:20:00Z",
        "kind": "alarm",
        "refs": ["A-S3-1"],
        "pile": "office",
    }
    d.update(kw)
    return d


def post(**kw):
    d = {
        "ts": "2027-01-04T10:00:00Z",
        "from": "S3",
        "to": ["ACE"],
        "topic": "blocker",
        "text": "stuck",
    }
    d.update(kw)
    return d


def test_alarm_with_its_item_in_time_passes(tmp_path):
    t = tree_with(tmp_path, [alarm()], items=[item()])
    assert check(t) == (0, [])


def test_alarm_without_an_item_after_the_target_is_missing(tmp_path):
    t = tree_with(tmp_path, [alarm(ts="2027-01-05T09:00:00Z")])
    code, lines = check(t)  # NOW is 3 hours later; the target is 1 hour
    assert code == 0  # a clock rule: a warning (S0/WP24-R5)
    assert rule(lines, "inbox-missing")


def test_alarm_not_yet_due_is_not_missing(tmp_path):
    t = tree_with(tmp_path, [alarm(ts="2027-01-05T11:30:00Z")])
    assert check(t) == (0, [])


def test_the_clock_is_injectable(tmp_path):
    t = tree_with(tmp_path, [alarm(ts="2027-01-05T11:30:00Z")])
    _, lines = check(t, now="2027-01-05T13:00:00Z")
    assert rule(lines, "inbox-missing")


def test_item_created_after_the_target_is_late(tmp_path):
    t = tree_with(tmp_path, [alarm()], items=[item(ts="2027-01-04T12:00:00Z")])
    _, lines = check(t)
    assert rule(lines, "inbox-late")


def test_alarm_triaged_now_in_the_office_pile_is_misfiled(tmp_path):
    a = alarm(trigger="trust-breach")
    t = tree_with(tmp_path, [a], items=[item(pile="office")])
    _, lines = check(t)
    assert rule(lines, "inbox-pile")


def test_alarm_triaged_now_in_the_now_pile_passes(tmp_path):
    a = alarm(trigger="trust-breach")
    t = tree_with(tmp_path, [a], items=[item(pile="now")])
    assert check(t) == (0, [])


def test_office_alarm_in_the_queue_pile_is_misfiled(tmp_path):
    t = tree_with(tmp_path, [alarm()], items=[item(pile="queue")])
    _, lines = check(t)
    assert rule(lines, "inbox-pile")


def test_item_of_the_wrong_kind_does_not_count(tmp_path):
    t = tree_with(
        tmp_path,
        [alarm(ts="2027-01-05T09:00:00Z")],
        items=[item(kind="other", ts="2027-01-05T09:10:00Z")],
    )
    code, lines = check(t)
    assert (
        code == 1
    )  # a present but wrong item is an error, not a clock warning (S0/WP24-R5)
    assert rule(lines, "inbox-mismatch")
    assert not rule(lines, "inbox-missing")


def test_ref_must_match_the_whole_id(tmp_path):
    t = tree_with(
        tmp_path,
        [alarm(id="A-S3-1", ts="2027-01-05T09:00:00Z")],
        items=[item(refs=["A-S3-10"], ts="2027-01-05T09:10:00Z")],
    )
    code, lines = check(t)
    assert code == 1
    assert rule(lines, "inbox-mismatch")
    assert not rule(lines, "inbox-missing")


def test_a_mismatched_item_is_an_error_before_the_target_too(tmp_path):
    t = tree_with(
        tmp_path,
        [alarm(id="A-S3-1", ts="2027-01-05T11:50:00Z")],  # not yet due at NOW
        items=[item(refs=["A-S3-10"], ts="2027-01-05T11:55:00Z")],
    )
    assert check(t)[0] == 1


def test_an_item_for_another_alarm_of_the_records_is_not_a_mismatch(tmp_path):
    a2 = alarm(id="A-S3-2", ts="2027-01-05T09:00:00Z")
    t = tree_with(
        tmp_path,
        [alarm(id="A-S3-1", ts="2027-01-05T09:00:00Z"), a2],
        items=[item(refs=["A-S3-1"], ts="2027-01-05T09:10:00Z")],
    )
    code, lines = check(t)
    assert code == 0 and not rule(lines, "inbox-mismatch")
    assert rule(lines, "inbox-missing")  # A-S3-2 is truly missing: the warning


def test_an_item_citing_an_id_with_no_record_yet_does_not_turn_an_item_less_alarm_into_an_error(
    tmp_path,
):
    """A merge that lands the item before its alarm must not make another alarm's missing item an error."""
    t = tree_with(
        tmp_path,
        [
            alarm(id="A-S3-1", ts="2027-01-05T09:00:00Z"),
            alarm(id="A-S3-3", ts="2027-01-05T09:00:00Z"),
        ],
        items=[
            item(id="IN-ACE-1", refs=["A-S3-1"], ts="2027-01-05T09:10:00Z"),
            item(id="IN-ACE-2", refs=["A-S3-9"], ts="2027-01-05T09:20:00Z"),
        ],
    )
    code, lines = check(t)
    assert code == 0
    assert not rule(lines, "inbox-mismatch")
    assert rule(lines, "inbox-missing")  # A-S3-3 is truly missing so far: the warning


def test_pinned_merge_order_dependency_an_item_extending_an_item_less_alarms_id(
    tmp_path,
):
    """Pinned, not fixed: an item citing `A-S3-10` while `A-S3-1` has no item is read as a mistyped id (an error) until an
    alarm A-S3-10 lands. The tree alone cannot tell the two apart."""
    t = tree_with(
        tmp_path,
        [alarm(id="A-S3-1", ts="2027-01-05T09:00:00Z")],
        items=[item(refs=["A-S3-10"], ts="2027-01-05T09:10:00Z")],
    )
    assert check(t)[0] == 1
    t2 = tree_with(
        tmp_path / "landed",
        [
            alarm(id="A-S3-1", ts="2027-01-05T09:00:00Z"),
            alarm(id="A-S3-10", ts="2027-01-05T09:05:00Z"),
        ],
        items=[item(refs=["A-S3-10"], ts="2027-01-05T09:10:00Z")],
    )
    code, lines = check(t2)
    assert code == 0 and not rule(lines, "inbox-mismatch")


@pytest.mark.parametrize("ref", ["A-S3", "ZA-S3-10", "XA-S3-1"])
def test_only_a_ref_that_begins_with_the_records_id_and_is_longer_extends_it(
    tmp_path, ref
):
    """A shorter ref, or one that merely contains the id, is no mistyped id of this alarm: the warning stays."""
    t = tree_with(
        tmp_path,
        [alarm(id="A-S3-1", ts="2027-01-05T09:00:00Z")],
        items=[item(refs=[ref], ts="2027-01-05T09:10:00Z")],
    )
    code, lines = check(t)
    assert code == 0 and not rule(lines, "inbox-mismatch")
    assert rule(lines, "inbox-missing")


def test_a_ref_that_is_not_a_string_does_not_stop_the_rule(tmp_path):
    t = tree_with(
        tmp_path,
        [alarm(id="A-S3-1", ts="2027-01-05T09:00:00Z")],
        items=[item(refs=[5], ts="2027-01-05T09:10:00Z")],
    )
    assert check(t)[0] != 2  # the rule reads it; the schema may call it a finding


def test_closed_alarm_needs_no_item(tmp_path):
    from rhelpers import close

    t = tree_with(tmp_path, [alarm(), close("A-S3-1")])
    assert check(t) == (0, [])


def test_escalation_without_an_item_is_missing(tmp_path):
    t = tree_with(tmp_path, channel=[post()])
    _, lines = check(t)
    assert rule(lines, "inbox-missing")


def test_escalation_with_an_item_citing_its_time_passes(tmp_path):
    it = item(kind="escalation", refs=["2027-01-04T10:00:00Z"], pile="queue")
    t = tree_with(tmp_path, channel=[post()], items=[it])
    assert check(t) == (0, [])


def test_late_escalation_item(tmp_path):
    it = item(
        kind="escalation", refs=["2027-01-04T10:00:00Z"], ts="2027-01-04T13:00:00Z"
    )
    t = tree_with(tmp_path, channel=[post()], items=[it])
    _, lines = check(t)
    assert rule(lines, "inbox-late")


def test_other_channel_posts_need_no_item(tmp_path):
    cs = [
        post(topic="standup"),
        post(to="all"),
        post(to=["S4"]),
        post(**{"from": "ACE"}),
    ]
    t = tree_with(tmp_path, channel=cs)
    assert check(t) == (0, [])


def test_no_inbox_file_makes_every_due_record_missing(tmp_path):
    t = make_tree(tmp_path)
    put(t, "ops/logs/alarms.jsonl", jl(alarm()))
    _, lines = check(t)
    assert rule(lines, "inbox-missing")


def test_now_constant_is_what_the_tests_assume():
    assert NOW == "2027-01-05T12:00:00Z"
