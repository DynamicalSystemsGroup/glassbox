"""`append` (S0/WP2a R14): the writer is listed, the line validates, nothing is written on refusal, earlier bytes never change."""

import json

import pytest
from ahelpers import (
    ALARMS,
    CHANNEL,
    NOW,
    REGISTER,
    ROOT,
    WORKLOG,
    WORKLOG_LINE,
    check,
    jl,
    make_tree,
    put,
    run,
)


@pytest.fixture
def tree(tmp_path):
    return make_tree(tmp_path)


def alarm(**kw):
    base = {
        "ts": "2027-01-05T10:00:00Z",
        "id": "A-S3-1",
        "raised_by": "S3",
        "trigger": "dev-red",
        "scope": "S3",
        "text": "dev is red",
        "state": "open",
    }
    base.update(kw)
    return base


def close(**kw):
    base = {
        "id": "A-S0-1",
        "raised_by": "S0",
        "scope": "S3",
        "text": "dev reverted",
        "state": "closed",
        "closes": "A-S3-1",
    }
    base.update(kw)
    return base


def register(**kw):
    base = {
        "subsystem": "S3",
        "package": "S3/WP2",
        "decision": "approved",
        "by": "PM",
        "reviewers": [],
        "evidence": ["x"],
        "note": "",
    }
    base.update(kw)
    return base


# --- writes ---------------------------------------------------------------------------------------------------------


def test_valid_worklog_line_by_pm_is_appended_and_earlier_bytes_unchanged(tree):
    earlier = jl({**WORKLOG_LINE, "ts": "2027-01-04T15:12:00Z", "unit": "S3/WP2-U3"})
    f = put(tree, WORKLOG, earlier)
    before = f.read_bytes()
    code, _, err = run(tree, WORKLOG, WORKLOG_LINE, "S3")
    assert code == 0, err
    after = f.read_bytes()
    assert after.startswith(before) and len(after) > len(before)
    new = after[len(before) :].decode()
    assert new.endswith("\n") and new.count("\n") == 1
    assert json.loads(new) == {"ts": NOW, **WORKLOG_LINE}
    code, findings = check(tree)
    assert code == 0, findings


def test_ts_is_written_from_the_clock_to_seconds_when_absent(tree):
    run(tree, WORKLOG, WORKLOG_LINE, "S3")
    assert json.loads((tree / WORKLOG).read_text())["ts"] == "2027-01-05T12:00:00Z"


def test_a_given_ts_is_kept(tree):
    ts = "2027-01-02T03:04:05Z"
    assert run(tree, WORKLOG, {**WORKLOG_LINE, "ts": ts}, "S3")[0] == 0
    assert json.loads((tree / WORKLOG).read_text())["ts"] == ts


def test_default_clock_is_utc_seconds(tree):
    import re

    assert run(tree, WORKLOG, WORKLOG_LINE, "S3", now=None)[0] == 0
    ts = json.loads((tree / WORKLOG).read_text())["ts"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", ts)


def test_a_new_log_file_is_created_when_the_record_is_catalogued(tree):
    assert not (tree / CHANNEL).exists()
    line = {"from": "S3", "to": "all", "topic": "standup", "text": "hello"}
    assert run(tree, CHANNEL, line, "S3")[0] == 0
    assert (tree / CHANNEL).read_text().count("\n") == 1


def test_ace_and_any_pm_write_the_worklog(tree):
    # one unit each: the same `planned` line twice would be an illegal move, which append now refuses
    for who, unit in (
        ("ACE", "S3/WP2-U1"),
        ("S0-gate", "S3/WP2-U2"),
        ("S7", "S3/WP2-U3"),
    ):
        assert run(tree, WORKLOG, {**WORKLOG_LINE, "unit": unit}, who)[0] == 0
    assert (tree / WORKLOG).read_text().count("\n") == 3


def test_any_agent_raises_an_alarm(tree):
    a = alarm()
    del a["ts"]
    assert run(tree, ALARMS, a, "python-developer")[0] == 0


def test_closing_alarm_by_a_listed_closer_is_appended(tree):
    put(tree, ALARMS, jl(alarm()))
    assert run(tree, ALARMS, close(), "S0-gate")[0] == 0
    assert (
        run(tree, ALARMS, close(id="A-ACE-1", raised_by="ACE"), "ACE")[0] == 1
    )  # already closed
    assert check(tree)[0] == 0


def test_register_entries(tree):
    # the PM's self-approval is tier-checked against the plan, so the package is planned
    put(
        tree,
        "ops/work-packages/S3/plan.yaml",
        "work_packages:\n- {id: S3/WP2, type: T4, phase: 1}\n",
    )
    assert run(tree, REGISTER, register(), "S3")[0] == 0  # a PM's own by: PM entry
    e = register(subsystem="S0", by="ACE", package="S0/WP1")
    e.update(decision="call", not_escalated_because="x")
    assert run(tree, REGISTER, e, "ACE")[0] == 0


# --- refusals -------------------------------------------------------------------------------------------------------


def unchanged(tree, rel, text):
    assert (tree / rel).read_text() == text


def test_non_writer_is_refused_exit_3_and_file_unchanged(tree):
    text = jl({**WORKLOG_LINE, "ts": "2027-01-04T15:12:00Z"})
    put(tree, WORKLOG, text)
    code, _, err = run(tree, WORKLOG, WORKLOG_LINE, "python-developer")
    assert code == 3 and "writer" in err
    unchanged(tree, WORKLOG, text)


def test_non_writer_on_a_file_that_does_not_exist_creates_nothing(tree):
    assert run(tree, "ops/logs/human-tasks.jsonl", {}, "S3")[0] == 3
    assert not (tree / "ops/logs/human-tasks.jsonl").exists()


def test_pm_writes_only_its_own_register_entries(tree):
    text = jl()
    put(tree, REGISTER, text)
    code, _, err = run(tree, REGISTER, register(subsystem="S4"), "S3")
    assert code == 3 and "S3" in err
    code, _, err = run(tree, REGISTER, register(by="ACE"), "S3")
    assert code == 3
    code, _, err = run(tree, REGISTER, register(by="office"), "S3")
    assert code == 3
    unchanged(tree, REGISTER, text)


def test_register_by_must_match_the_writer(tree):
    put(tree, REGISTER, "")
    assert run(tree, REGISTER, register(by="ACE"), "S0-gate")[0] == 3
    assert run(tree, REGISTER, register(by="office"), "ACE")[0] == 3
    assert run(tree, REGISTER, register(by="auditor"), "ACE")[0] == 3
    assert (tree / REGISTER).read_text() == ""


def test_register_non_writer_agent(tree):
    assert run(tree, REGISTER, register(), "python-developer")[0] == 3


def test_closing_alarm_by_a_non_closer_is_refused_exit_3(tree):
    text = jl(alarm(trigger="trust-breach"))
    put(tree, ALARMS, text)
    # trust-breach is closed by the ACE only: S0's gate PM, another PM and an agent are refused
    assert run(tree, ALARMS, close(), "S0-gate")[0] == 3
    assert run(tree, ALARMS, close(raised_by="S0"), "S3")[0] == 3
    assert run(tree, ALARMS, close(raised_by="ACE"), "python-developer")[0] == 3
    unchanged(tree, ALARMS, text)


def test_closing_alarm_whose_raised_by_is_not_the_writer_is_refused(tree):
    text = jl(alarm())
    put(tree, ALARMS, text)
    assert run(tree, ALARMS, close(raised_by="ACE"), "S0-gate")[0] == 3
    unchanged(tree, ALARMS, text)


def test_closing_alarm_that_names_no_open_alarm_exit_1(tree):
    text = jl(alarm())
    put(tree, ALARMS, text)
    code, _, err = run(tree, ALARMS, close(closes="A-S3-9"), "S0-gate")
    assert code == 1 and "/closes" in err
    unchanged(tree, ALARMS, text)


def test_alarms_signals_unreadable_refuses_loudly(tree):
    put(tree, ALARMS, jl(alarm()))
    (tree / "org/signals.yaml").unlink()
    code, _, err = run(tree, ALARMS, close(), "S0-gate")
    assert code == 2 and "signals" in err


def test_schema_violation_exit_1_names_the_failing_path(tree):
    text = jl({**WORKLOG_LINE, "ts": "2027-01-04T15:12:00Z"})
    put(tree, WORKLOG, text)
    code, _, err = run(tree, WORKLOG, {**WORKLOG_LINE, "est": "three"}, "S3")
    assert code == 1 and "/est" in err
    code, _, err = run(tree, WORKLOG, {**WORKLOG_LINE, "bogus": 1}, "S3")
    assert code == 1 and "bogus" in err
    code, _, err = run(tree, WORKLOG, [1, 2], "S3")
    assert code == 1
    unchanged(tree, WORKLOG, text)


def test_unknown_record_exit_2(tree):
    code, _, err = run(tree, "ops/logs/nothing.jsonl", {}, "ACE")
    assert code == 2 and "not a record" in err
    assert not (tree / "ops/logs/nothing.jsonl").exists()


@pytest.mark.parametrize(
    "rec",
    [
        "ops/driver-log.md",  # via edit
        "ops/work-packages/S3/board.yaml",  # via set
        "ops/postboard/Q-S3-1.yaml",  # via post, but not a JSON-lines file
        "ops/briefs/x.md",
    ],
)
def test_record_whose_via_is_not_append_or_post_exit_2(tree, rec):
    code, _, _ = run(tree, rec, {}, "ACE")
    assert code == 2
    assert not (tree / rec).exists()


def test_post_via_jsonl_record_is_appendable(tree):
    ans = {"ts": NOW}
    code, _, _ = run(tree, "ops/postboard/answers.jsonl", ans, "answerer")
    assert code in (0, 1)  # reached validation: the writer was accepted
    assert run(tree, "ops/postboard/answers.jsonl", ans, "S3")[0] == 3


def test_path_outside_the_root_exit_2(tree):
    assert run(tree, "../x.jsonl", {}, "ACE")[0] == 2
    assert run(tree, "/etc/passwd", {}, "ACE")[0] == 2


def test_not_json_exit_2(tree):
    put(tree, WORKLOG, "")
    assert run(tree, WORKLOG, "{not json", "S3")[0] == 2
    assert run(tree, WORKLOG, '{"est": NaN}', "S3")[0] == 2
    assert (tree / WORKLOG).read_text() == ""


@pytest.mark.parametrize("who", ["", "S11", "Bad Name", "s3"])
def test_bad_writer_name_exit_2(tree, who):
    assert run(tree, WORKLOG, WORKLOG_LINE, who)[0] == 2


def test_missing_arguments_exit_2(tree):
    from recordslib.cli import main

    assert main(["append", WORKLOG]) == 2
    assert main(["append", "--root", str(tree)]) == 2


def test_missing_catalogue_refuses_loudly(tree):
    (tree / "org/records.yaml").unlink()
    code, _, err = run(tree, WORKLOG, WORKLOG_LINE, "S3")
    assert code == 2 and "records.yaml" in err
    assert not (tree / WORKLOG).exists()


def test_unreadable_catalogue_refuses_loudly(tree):
    (tree / "org/records.yaml").write_text("records: [")
    assert run(tree, WORKLOG, WORKLOG_LINE, "S3")[0] == 2
    assert not (tree / WORKLOG).exists()


def test_missing_schema_refuses_loudly(tree):
    (tree / "org/schemas/worklog.schema.yaml").unlink()
    code, _, err = run(tree, WORKLOG, WORKLOG_LINE, "S3")
    assert code == 2 and "worklog.schema.yaml" in err
    assert not (tree / WORKLOG).exists()


def test_a_log_without_a_final_newline_is_refused_not_repaired(tree):
    text = json.dumps({**WORKLOG_LINE, "ts": "2027-01-04T15:12:00Z"})
    put(tree, WORKLOG, text)
    assert run(tree, WORKLOG, WORKLOG_LINE, "S3")[0] == 2
    unchanged(tree, WORKLOG, text)


def test_the_real_tree_is_not_the_default_root_of_the_tests():
    # every test above passes --root; the real log must be untouched by this file
    import subprocess

    r = subprocess.run(
        ["git", "status", "--porcelain", "--", "ops/logs"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert r.stdout == ""


# --- review fixes: symlinks, backdated ts, answers ------------------------------------------------------------------


def test_symlinked_log_is_refused_exit_2(tree, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside") / "elsewhere.jsonl"
    outside.write_text("")
    (tree / "ops/logs").mkdir(parents=True, exist_ok=True)
    (tree / WORKLOG).symlink_to(outside)
    code, _, err = run(tree, WORKLOG, WORKLOG_LINE, "S3")
    assert code == 2 and "symlink" in err
    assert outside.read_text() == ""


def test_symlinked_directory_outside_the_root_is_refused_exit_2(tree, tmp_path_factory):
    outside = tmp_path_factory.mktemp("outside")
    (tree / "ops").mkdir(exist_ok=True)
    (tree / "ops/logs").symlink_to(outside, target_is_directory=True)
    code, _, err = run(tree, WORKLOG, WORKLOG_LINE, "S3")
    assert code == 2 and "outside" in err
    assert list(outside.iterdir()) == []


def test_backdated_ts_is_refused_exit_1_at_the_ts_path(tree):
    put(tree, WORKLOG, "")
    code, _, err = run(
        tree, WORKLOG, {**WORKLOG_LINE, "ts": "2020-01-01T00:00:00Z"}, "S3"
    )
    assert code == 1 and "/ts" in err
    assert (tree / WORKLOG).read_text() == ""


def test_ts_at_or_after_the_cutoff_is_accepted_and_absent_ts_filled(tree):
    cutoff = "2026-12-31T01:32:03Z"  # exempt_before of the copied catalogue
    assert run(tree, WORKLOG, {**WORKLOG_LINE, "ts": cutoff}, "S3")[0] == 0
    ts = "2026-12-31T01:32:04Z"
    assert (
        run(tree, WORKLOG, {**WORKLOG_LINE, "ts": ts, "unit": "S3/WP2-U5"}, "S3")[0]
        == 0
    )
    assert run(tree, WORKLOG, {**WORKLOG_LINE, "unit": "S3/WP2-U6"}, "S3")[0] == 0
    last = json.loads((tree / WORKLOG).read_text().splitlines()[-1])
    assert last["ts"] == NOW


def test_unreadable_cutoff_refuses_exit_2(tree):
    text = (tree / "org/records.yaml").read_text()
    (tree / "org/records.yaml").write_text(
        "\n".join(x for x in text.splitlines() if not x.startswith("exempt_before"))
    )
    code, _, err = run(tree, WORKLOG, {**WORKLOG_LINE, "ts": NOW}, "S3")
    assert code == 2 and "exempt_before" in err
    assert not (tree / WORKLOG).exists()


def test_answers_schema_violation_exit_1(tree):
    rec = "ops/postboard/answers.jsonl"
    code, _, err = run(
        tree, rec, {"question": "bad", "by": "x", "text": "t"}, "answerer"
    )
    assert code == 1 and "/question" in err
    assert not (tree / rec).exists()
    assert (
        run(tree, rec, {"question": "Q-S3-1", "by": "x", "text": "t"}, "answerer")[0]
        == 0
    )


# --- the write is race-free on the final component ------------------------------------------------------------------


def test_symlink_swapped_in_after_the_check_is_not_followed(
    tree, tmp_path_factory, monkeypatch
):
    import recordslib.append as ap

    outside = tmp_path_factory.mktemp("outside") / "elsewhere.jsonl"
    outside.write_text("keep\n")
    put(tree, WORKLOG, "")
    real = ap._no_escape

    def swap_after_check(root, rel):
        real(root, rel)  # the early check passes: it is still a plain file
        (root / rel).unlink()
        (root / rel).symlink_to(outside)

    monkeypatch.setattr(ap, "_no_escape", swap_after_check)
    code, _, err = run(tree, WORKLOG, WORKLOG_LINE, "S3")
    assert code == 2, err
    assert outside.read_text() == "keep\n"


def test_write_helper_refuses_a_symlink_and_a_non_regular_file(tree, tmp_path_factory):
    import recordslib.append as ap

    outside = tmp_path_factory.mktemp("outside") / "elsewhere.jsonl"
    outside.write_text("keep\n")
    link = tree / "link.jsonl"
    link.symlink_to(outside)
    with pytest.raises(ap.Refusal) as e:
        ap._write_line(link, b"x\n")
    assert e.value.code == 2
    assert outside.read_text() == "keep\n"
    d = tree / "adir"
    d.mkdir()
    with pytest.raises(ap.Refusal) as e:
        ap._write_line(d, b"x\n")
    assert e.value.code == 2


def test_write_helper_appends_and_creates(tree):
    import recordslib.append as ap

    f = tree / "ops/logs/new.jsonl"
    f.parent.mkdir(parents=True)
    ap._write_line(f, b"a\n")
    ap._write_line(f, b"b\n")
    assert f.read_bytes() == b"a\nb\n"


# --- non-regular files and honest error messages --------------------------------------------------------------------


def test_a_fifo_as_the_record_is_refused_not_hung(tree):
    import os
    import threading

    (tree / "ops/logs").mkdir(parents=True)
    os.mkfifo(tree / WORKLOG)
    result = []
    t = threading.Thread(
        target=lambda: result.append(run(tree, WORKLOG, WORKLOG_LINE, "S3")),
        daemon=True,
    )
    t.start()
    t.join(5)
    assert not t.is_alive(), "append hung on a FIFO"
    code, _, err = result[0]
    assert code == 2 and "regular file" in err


def test_a_directory_as_the_record_is_refused(tree):
    (tree / WORKLOG).mkdir(parents=True)
    assert run(tree, WORKLOG, WORKLOG_LINE, "S3")[0] == 2


def test_permission_denied_does_not_blame_a_symlink(tree):
    import os

    if os.geteuid() == 0:
        pytest.skip("root ignores file modes")
    f = put(tree, WORKLOG, "")
    f.chmod(0o444)
    code, _, err = run(tree, WORKLOG, WORKLOG_LINE, "S3")
    assert code == 2 and "ermission" in err and "symlink" not in err
    assert f.read_text() == ""


def test_ts_more_than_two_minutes_ahead_of_now_is_refused(tree):
    code, _, err = run(
        tree, WORKLOG, {**WORKLOG_LINE, "ts": "2027-01-05T12:03:00Z"}, "S3"
    )
    assert code == 1 and "/ts: 2027-01-05T12:03:00Z is more than 2 minutes ahead" in err
    assert not (tree / WORKLOG).exists()


def test_ts_one_minute_ahead_of_now_is_accepted(tree):
    code, _, _ = run(
        tree, WORKLOG, {**WORKLOG_LINE, "ts": "2027-01-05T12:01:00Z"}, "S3"
    )
    assert code == 0


def test_ts_ahead_is_judged_against_now_not_the_wall_clock(tree):
    ts = {**WORKLOG_LINE, "ts": "2027-01-05T12:03:00Z"}
    assert run(tree, WORKLOG, ts, "S3", now="2027-01-05T12:02:00Z")[0] == 0
