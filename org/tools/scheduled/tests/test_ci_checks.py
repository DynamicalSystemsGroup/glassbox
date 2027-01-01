"""S0/WP24-U4 (R3): the watchdog's `ci-red` and `ci-unreadable` checks, against a fake `gh` on a test-only PATH.

What a pass means: a run of the watchdog with CI red on `dev` for longer than alarms.dev_red_hours notifies and queues one
entry, with nothing else changed; with CI green, red for less than the limit, or red under an open dev-red alarm it does
neither; an unreadable CI is reported, not passed. Every test runs on a throwaway repository, a throwaway home and spool,
and a stub `gh` (conftest.write_fake_gh): no network, no real repository, no real heartbeat.
"""

from datetime import timedelta

import pytest
from conftest import NOW, ci_run, iso, real_limits, write_fake_gh

RED_HOURS = real_limits()["alarms"]["dev_red_hours"]
MIN = timedelta(minutes=1)
SHA = "c0ffee1" + "0" * 33


def at(minutes_ago):
    return NOW - minutes_ago * MIN


def red(run_id, minutes_ago, sha=SHA):
    return ci_run(run_id, sha, "failure", at(minutes_ago))


def green(run_id, minutes_ago, sha="5ucce55" + "0" * 33):
    return ci_run(run_id, sha, "success", at(minutes_ago))


def set_ci(bindir, runs, **kw):
    write_fake_gh(bindir, runs, **kw)


def ace_reds(fx):
    return [
        i
        for i in (fx.drained()[1]["items"] or [])
        if "watchdog:ci-red" in i.get("refs", [])
    ]


def ce_unreadable(fx):
    return fx.ce_items("ci-unreadable")


def calls(bindir):
    p = bindir / "gh.calls"
    return p.read_text().splitlines() if p.exists() else []


# ---- ci-red -----------------------------------------------------------------------------------------------------------
def test_green_dev_raises_nothing_and_stamps(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [green(3, 10), red(2, 400), green(1, 600)])
    assert fx.run() == 0
    assert fx.requests() == [] and fx.notified() == []
    assert fx.state.read_text().strip() == iso(NOW)


def test_red_for_30_minutes_is_not_yet_an_entry(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [red(2, 30), green(1, 200)])
    assert fx.run() == 0
    assert fx.requests() == [] and fx.notified() == []


def test_red_for_exactly_the_limit_is_not_yet_an_entry(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [red(2, RED_HOURS * 60), green(1, 600)])
    assert fx.run() == 0
    assert fx.requests() == []


def test_red_for_90_minutes_notifies_and_queues_one_alarm_for_the_ace(
    fx, fake_gh_on_path
):
    set_ci(fake_gh_on_path, [red(7777, 90), green(1, 200)])
    assert fx.run() == 0
    reqs = fx.requests("watchdog-entry")
    assert len(reqs) == 1
    p = reqs[0]["payload"]
    assert p["file"] == "ops/inbox/ACE.yaml" and p["ref"] == "watchdog:ci-red"
    assert p["item"]["source"] == "watchdog" and p["item"]["kind"] == "alarm"
    assert p["item"]["pile"] == "now" and p["item"]["refs"] == ["watchdog:ci-red"]
    note = fx.notified()
    assert len(note) == 1 and "ci-red" in note[0]
    items = ace_reds(fx)
    assert len(items) == 1 and items[0]["id"].startswith("IN-ACE-")
    assert items[0]["pile"] == "now" and items[0]["kind"] == "alarm"
    # the three facts: the commit, the run and the age
    assert SHA in items[0]["text"] and "7777" in items[0]["text"]
    assert "1.5 h" in items[0]["text"]
    assert fx.ce_items() == []  # never the chief engineer's inbox
    assert fx.porcelain() == ""  # the repository is untouched
    assert not (fx.root / ".git" / "glassbox-merge.lock").exists()


def test_the_real_pass_is_one_run_no_more(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [red(2, 90), green(1, 200)])
    fx.run()
    lines = calls(fake_gh_on_path)
    assert len(lines) == 1
    cwd, args = lines[0].split("|", 1)
    assert cwd.endswith("records")
    assert args.startswith("run list --branch dev --workflow ci --json ")
    assert args.endswith("--limit 50")


def test_red_across_34_runs_is_one_entry_counted_from_the_first_failing_run(
    fx, fake_gh_on_path
):
    # the incident: one green run, then 34 red ones; the oldest red completed 61 minutes ago
    runs = [red(100 + n, 61 - 1.5 * (33 - n)) for n in range(34)]  # newest first
    runs.append(green(1, 300))
    assert len(runs) == 35 and runs[0]["updatedAt"] > runs[-2]["updatedAt"]
    set_ci(fake_gh_on_path, runs)
    assert fx.run() == 0
    assert len(fx.requests("watchdog-entry")) == 1
    assert len(fx.notified()) == 1
    (item,) = ace_reds(fx)
    # 61 minutes: from the oldest failing run, not the newest
    assert "1.0 h" in item["text"]


def test_red_with_a_green_run_in_the_middle_counts_the_newer_streak(
    fx, fake_gh_on_path
):
    set_ci(
        fake_gh_on_path,
        [red(5, 30), red(4, 45), green(3, 70), red(2, 200), red(1, 300)],
    )
    assert fx.run() == 0  # red for 45 minutes only
    assert fx.requests() == [] and fx.notified() == []


def test_the_newer_streak_when_it_is_long_enough(fx, fake_gh_on_path):
    set_ci(
        fake_gh_on_path,
        [red(5, 20), red(4, 95), green(3, 130), red(2, 400), red(1, 500)],
    )
    assert fx.run() == 0
    (item,) = ace_reds(fx)
    assert "1.6 h" in item["text"] and "2 run(s) red" in item["text"]


def test_a_pending_run_does_not_clear_an_older_red(fx, fake_gh_on_path):
    set_ci(
        fake_gh_on_path,
        [
            ci_run(9, SHA, "", at(1), status="in_progress"),
            red(2, 90),
            green(1, 200),
        ],
    )
    assert fx.run() == 0
    assert len(ace_reds(fx)) == 1


def test_a_cancelled_run_neither_clears_nor_extends_the_red(fx, fake_gh_on_path):
    set_ci(
        fake_gh_on_path,
        [ci_run(9, SHA, "cancelled", at(1)), red(3, 20), red(2, 90), green(1, 200)],
    )
    assert fx.run() == 0
    (item,) = ace_reds(fx)
    assert "1.5 h" in item["text"]


def test_an_open_dev_red_alarm_means_no_entry(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [red(2, 300), green(1, 600)])
    fx.alarm("A-S0-9", 2.0)  # open, trigger dev-red
    fx.commit("S0/records: alarm", hours_ago=1.9)
    assert fx.run() == 0
    assert fx.requests("watchdog-entry") == [] or all(
        r["payload"]["ref"] != "watchdog:ci-red" for r in fx.requests()
    )
    assert fx.notified() == [] or all("ci-red" not in n for n in fx.notified())


def test_a_closed_dev_red_alarm_does_not_silence_it(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [red(2, 300), green(1, 600)])
    fx.alarm("A-S0-9", 4.0)
    fx.alarm("A-S0-10", 3.0, state="closed", closes="A-S0-9")
    assert fx.run() == 0
    assert len(ace_reds(fx)) == 1


def test_a_second_run_at_the_same_age_writes_no_second_request(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [red(2, 90), green(1, 200)])
    assert fx.run() == 0
    assert fx.run() == 0
    assert fx.run(now=NOW + 30 * MIN) == 0  # still between the notification steps
    assert len(fx.requests("watchdog-entry")) == 1
    assert len(fx.notified()) == 1
    assert len(ace_reds(fx)) == 1


def test_the_entry_is_updated_in_place_at_the_next_notification_step(
    fx, fake_gh_on_path
):
    set_ci(fake_gh_on_path, [red(2, 90), green(1, 200)])
    assert fx.run() == 0
    later = NOW + timedelta(hours=4, minutes=5)
    assert fx.run(now=later) == 0
    assert len([n for n in fx.notified() if "ci-red" in n]) == 2  # first, then step 4 h
    (item,) = ace_reds(fx)  # one item, its text carries count 2
    assert "count 2" in item["text"]


# ---- ci-unreadable ----------------------------------------------------------------------------------------------------
def test_gh_absent_is_ci_unreadable_at_the_very_next_run_once(
    fx, fake_gh_on_path, monkeypatch
):
    monkeypatch.setenv("PATH", "/usr/bin:/bin")  # no gh anywhere
    assert fx.run() == 0  # the run completed: its heartbeat is stamped
    assert fx.state.read_text().strip() == iso(NOW)
    items = ce_unreadable(fx)
    assert len(items) == 1 and items[0]["kind"] == "escalation"
    assert "ci-unreadable" in items[0]["text"] and "gh" in items[0]["text"]
    assert len(fx.notified()) == 1 and "ci-unreadable" in fx.notified()[0]
    assert fx.run(now=NOW + 1 * MIN) == 0  # the next run: still one entry
    assert len(fx.requests("watchdog-entry")) == 1
    assert len(fx.notified()) == 1
    assert ace_reds(fx) == []


@pytest.mark.parametrize(
    "kw",
    [
        {"code": 4, "err": "To get started with GitHub CLI, please run: gh auth login"},
        {"raw": "this is not json"},
        {"raw": '{"not": "a list"}'},
        {"raw": '[{"headSha": "x"}]'},  # a run without the fields the check reads
        {"raw": "[1, 2]"},
        {"hang": True},
    ],
    ids=["exit-4", "garbage", "not-a-list", "missing-fields", "not-runs", "timeout"],
)
def test_a_gh_that_fails_prints_garbage_or_hangs_is_ci_unreadable(
    fx, fake_gh_on_path, wd, monkeypatch, kw
):
    monkeypatch.setattr(wd, "GH_TIMEOUT", 1)
    set_ci(fake_gh_on_path, [], **kw)
    assert fx.run() == 0
    assert len(ce_unreadable(fx)) == 1
    assert ace_reds(fx) == []
    assert len(fx.notified()) == 1


def test_an_unreadable_ci_is_never_green_even_with_nothing_else_wrong(
    fx, fake_gh_on_path, wd, monkeypatch
):
    set_ci(fake_gh_on_path, [], raw="")
    rec = wd.Records(fx.root, real_limits(), NOW)
    findings = [f for f in (c(rec) for c in wd.CHECKS) if f]
    assert [f.check for f in findings] == ["ci-unreadable"]


def test_no_completed_run_at_all_is_not_red(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [ci_run(1, SHA, "", at(1), status="queued")])
    assert fx.run() == 0
    assert fx.requests() == []


def test_the_checks_write_no_file_of_the_repository_and_take_no_lock(
    fx, fake_gh_on_path
):
    set_ci(fake_gh_on_path, [red(2, 90), green(1, 200)])
    before = fx.git("rev-parse", "HEAD")
    assert fx.run() == 0
    assert fx.porcelain() == "" and fx.git("rev-parse", "HEAD") == before
    assert not (fx.root / ".git" / "glassbox-merge.lock").exists()


def test_gh_is_given_git_on_its_path(fx, fake_gh_on_path, monkeypatch):
    """Under the launchd agent PATH is the uv directory alone, and gh stops with 'unable to find git executable'."""
    set_ci(fake_gh_on_path, [red(2, 90), green(1, 200)])
    script = fake_gh_on_path / "gh"
    script.write_text(
        '#!/bin/sh\ncommand -v git >/dev/null 2>&1 || { echo "unable to find git executable in PATH" >&2; exit 1; }\n'
        f'/bin/cat "{fake_gh_on_path}/gh.out"\n'
    )
    script.chmod(0o755)
    # PATH is the stub's own directory alone: no directory holding git is on it, so git can be found only through the
    # directory the watchdog appends (true on a usr-merged Linux runner as on macOS)
    monkeypatch.setenv("PATH", str(fake_gh_on_path))
    assert not (fake_gh_on_path / "git").exists()
    assert fx.run() == 0
    assert len(ace_reds(fx)) == 1 and ce_unreadable(fx) == []


# ---- the review's push-backs (P1, P3, P4) ------------------------------------------------------------------------------
# What a pass means: the streak is read from the runs sorted newest first, whatever order gh lists them in; the entry for
# an unreadable CI names only the failure class and the exit status, never gh's stderr; a cancelled run between the last
# red and the green neither extends the red nor counts as one; a gh that exits non-zero is unreadable even when its
# stdout is a valid list.
def test_an_oldest_first_list_is_read_newest_first(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [green(1, 200), red(2, 90)])
    assert fx.run() == 0
    (item,) = ace_reds(fx)
    assert "1.5 h" in item["text"]


def test_a_newest_green_run_is_green_whatever_the_list_order(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [red(3, 90), green(2, 10), red(1, 300)])
    assert fx.run() == 0
    assert fx.requests() == [] and fx.notified() == []


def test_runs_with_equal_creation_times_are_ordered_by_run_id(fx, fake_gh_on_path):
    a, b = red(5, 90), green(9, 90)
    b["createdAt"] = a["createdAt"]  # same creation time: the higher id is the newer
    set_ci(fake_gh_on_path, [a, b])
    assert fx.run() == 0
    assert fx.requests() == []  # run 9 (green) is the newest


def test_a_cancelled_run_between_the_last_red_and_the_green_is_not_red(
    fx, fake_gh_on_path
):
    set_ci(
        fake_gh_on_path,
        [red(4, 20), ci_run(3, SHA, "cancelled", at(40)), red(2, 95), green(1, 200)],
    )
    assert fx.run() == 0
    (item,) = ace_reds(fx)
    assert "2 run(s) red" in item["text"] and "1.6 h" in item["text"]


def test_a_nonzero_exit_with_valid_green_json_is_ci_unreadable(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [green(1, 10)], code=1)
    assert fx.run() == 0
    assert len(ce_unreadable(fx)) == 1
    assert ace_reds(fx) == []


TOKEN = "ghp_" + "A1b2C3d4" * 5


def test_gh_stderr_never_reaches_the_entry_or_the_notification(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [], code=4, err=f"bad credentials {TOKEN}")
    assert fx.run() == 0
    (item,) = ce_unreadable(fx)
    assert "exit" in item["text"] and "4" in item["text"]  # the class and the status
    blob = item["text"] + "".join(fx.notified())
    assert TOKEN not in blob and "bad credentials" not in blob
    for p in fx.spool.glob("*.json"):
        assert TOKEN not in p.read_text()


# ---- the classes of a run's conclusion (the ACE's ruling on P2) ---------------------------------------------------------
# What a pass means: red is failure, timed_out, startup_failure and action_required; green is success alone; cancelled,
# skipped, neutral, stale and any unknown value neither clear nor extend a red; an unknown value is named, by a fixed
# phrase and never by its value, in the ci-unreadable entry.
RED_VALUES = ["failure", "timed_out", "startup_failure", "action_required"]
NEITHER_VALUES = ["cancelled", "skipped", "neutral", "stale"]
UNKNOWN = "zz_new_github_value"


def crun(run_id, conclusion, minutes_ago):
    return ci_run(run_id, SHA, conclusion, at(minutes_ago))


@pytest.mark.parametrize("value", RED_VALUES)
def test_each_red_conclusion_raises(fx, fake_gh_on_path, value):
    set_ci(fake_gh_on_path, [crun(2, value, 90), green(1, 200)])
    assert fx.run() == 0
    assert len(ace_reds(fx)) == 1


def test_success_alone_clears_a_red(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [crun(3, "success", 10), red(2, 300), green(1, 400)])
    assert fx.run() == 0
    assert fx.requests() == []


@pytest.mark.parametrize("value", NEITHER_VALUES)
def test_a_neither_conclusion_does_not_clear_a_red(fx, fake_gh_on_path, value):
    set_ci(fake_gh_on_path, [crun(3, value, 10), red(2, 90), green(1, 200)])
    assert fx.run() == 0
    (item,) = ace_reds(fx)
    assert "1.5 h" in item["text"]


@pytest.mark.parametrize("value", NEITHER_VALUES)
def test_a_neither_conclusion_does_not_extend_a_red(fx, fake_gh_on_path, value):
    set_ci(fake_gh_on_path, [red(3, 30), crun(2, value, 100), green(1, 200)])
    assert fx.run() == 0
    assert fx.requests() == []  # red for 30 minutes, not 100


def test_an_unknown_conclusion_is_ignored_and_named_once_by_a_fixed_phrase(
    fx, fake_gh_on_path
):
    set_ci(fake_gh_on_path, [crun(3, UNKNOWN, 10), red(2, 90), green(1, 200)])
    assert fx.run() == 0
    (item,) = ace_reds(fx)  # ignored for the streak: the red stands, from 90 minutes
    assert "1.5 h" in item["text"]
    (note,) = ce_unreadable(fx)  # and noticed, in the same entry as an unreadable CI
    assert "unrecognised CI conclusion" in note["text"]
    assert UNKNOWN not in note["text"] and UNKNOWN not in item["text"]
    assert not any(UNKNOWN in n for n in fx.notified())
    assert fx.run(now=NOW + 1 * MIN) == 0
    assert len(ce_unreadable(fx)) == 1


def test_an_unknown_conclusion_does_not_extend_a_red(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [red(3, 30), crun(2, UNKNOWN, 100), green(1, 200)])
    assert fx.run() == 0
    # only 30 minutes are red: the unknown run neither extends the streak nor raises a ci-red alarm
    assert [
        r for r in fx.requests() if r["payload"]["ref"] == "watchdog:ci-red"
    ] == []
    assert ace_reds(fx) == []
    (note,) = ce_unreadable(fx)
    assert note["text"].count("unrecognised CI conclusion") == 1
    assert UNKNOWN not in note["text"]


@pytest.mark.parametrize("value", [["failure"], {"a": 1}, 7, None])
def test_a_conclusion_that_is_not_a_string_is_unknown_not_a_crash(
    fx, fake_gh_on_path, value
):
    set_ci(fake_gh_on_path, [crun(3, value, 10), red(2, 90), green(1, 200)])
    assert fx.run() == 0  # the run completes and stamps: no crash
    assert fx.state.read_text().strip() == iso(NOW)
    (item,) = ace_reds(fx)  # ignored for the streak
    assert "1.5 h" in item["text"]
    (note,) = ce_unreadable(fx)
    assert "unrecognised CI conclusion" in note["text"]


def test_updated_before_created_is_accepted_and_order_follows_created_at(
    fx, fake_gh_on_path
):
    newest = red(2, 100)  # created 108 minutes ago, completed 110 minutes ago: odd, but read
    newest["createdAt"], newest["updatedAt"] = iso(at(100)), iso(at(110))
    older = green(1, 140)
    older["createdAt"], older["updatedAt"] = iso(at(150)), iso(at(140))
    set_ci(fake_gh_on_path, [older, newest])
    assert fx.run() == 0
    assert ce_unreadable(fx) == []
    (item,) = ace_reds(fx)
    assert "1.8 h" in item["text"]  # the red began at the first failing run's updatedAt


@pytest.mark.parametrize(
    "created", ["2027-01-10T10:00:00+02:00", "2027-01-10T10:00:00.123Z"]
)
def test_a_created_at_in_an_unparsed_form_fails_closed_as_unreadable(
    fx, fake_gh_on_path, created
):
    bad = red(2, 90)
    bad["createdAt"] = created
    set_ci(fake_gh_on_path, [bad, green(1, 200)])
    assert fx.run() == 0
    assert len(ce_unreadable(fx)) == 1
    assert ace_reds(fx) == []


def test_an_unknown_conclusion_never_clears_a_red(fx, fake_gh_on_path):
    set_ci(fake_gh_on_path, [crun(2, UNKNOWN, 10), green(1, 200)])
    assert fx.run() == 0  # nothing red: unknown is not red either
    assert ace_reds(fx) == [] and len(ce_unreadable(fx)) == 1


def test_the_classification_is_one_disjoint_source_the_streak_reads(wd):
    import inspect

    red_set, green_set, neither = (
        set(wd.CONCLUSION_RED),
        set(wd.CONCLUSION_GREEN),
        set(wd.CONCLUSION_NEITHER),
    )
    assert red_set == set(RED_VALUES) and green_set == {"success"}
    assert neither == set(NEITHER_VALUES)
    assert not (red_set & green_set or red_set & neither or green_set & neither)
    src = inspect.getsource(wd.red_streak)
    for value in red_set | green_set | neither:
        assert f'"{value}"' not in src  # the streak code names no value itself
