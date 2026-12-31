"""Alarm rules: triggers, closers, closes naming an open alarm, no double close (S0/WP2a R8)."""

from rhelpers import alarm, check, close, jl, make_tree, put, rule


def run(tmp_path, *entries):
    tree = make_tree(tmp_path)
    put(tree, "ops/logs/alarms.jsonl", jl(*entries))
    return check(tree)


def test_raise_and_close_pair_passes(tmp_path):
    # the alarm is closed, so it needs no inbox item
    assert run(tmp_path, alarm(), close("A-S3-1")) == (0, [])


def test_closer_is_read_from_the_signals_data(tmp_path):
    # dev-red may be closed by S0's gate PM (raised_by S0) or the ACE
    assert run(tmp_path, alarm(), close("A-S3-1", by="S0")) == (0, [])


def test_spend_alarm_closed_by_s0_is_refused(tmp_path):
    a = alarm(trigger="spend", scope="all")
    _, lines = run(tmp_path, a, close("A-S3-1", by="S0"))
    assert rule(lines, "alarm-closer")


def test_trust_breach_closed_by_ace_passes(tmp_path):
    a = alarm(trigger="trust-breach")
    assert run(tmp_path, a, close("A-S3-1", by="ACE")) == (0, [])


def test_close_of_a_missing_id_is_refused(tmp_path):
    _, lines = run(tmp_path, close("A-S3-9"))
    assert rule(lines, "alarm-close-missing")


def test_close_before_the_alarm_is_raised_is_refused(tmp_path):
    _, lines = run(tmp_path, close("A-S3-1"), alarm())
    assert rule(lines, "alarm-close-missing")


def test_double_close_is_refused(tmp_path):
    _, lines = run(
        tmp_path,
        alarm(),
        close("A-S3-1"),
        close("A-S3-1", cid="A-ACE-2", ts="2027-01-04T12:00:00Z"),
    )
    assert len(rule(lines, "alarm-close-twice")) == 1


def test_a_close_cannot_close_a_close(tmp_path):
    _, lines = run(tmp_path, alarm(), close("A-S3-1"), close("A-ACE-1", cid="A-ACE-2"))
    assert rule(lines, "alarm-close-missing")


def test_unknown_trigger_is_refused(tmp_path):
    _, lines = run(tmp_path, alarm(trigger="heartburn"), close("A-S3-1"))
    assert rule(lines, "alarm-trigger")


def test_duplicate_alarm_id_is_refused(tmp_path):
    _, lines = run(tmp_path, alarm(), alarm(ts="2027-01-04T10:30:00Z"), close("A-S3-1"))
    assert rule(lines, "alarm-id-duplicate")


def test_lines_before_the_cutoff_are_exempt(tmp_path):
    old = close("A-S3-9", ts="2026-12-31T01:00Z")
    assert run(tmp_path, old) == (0, [])
