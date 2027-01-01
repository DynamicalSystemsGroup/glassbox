"""A failed run alarms and never reads as health (R12)."""

from conftest import NOW, iso

OLD_STAMP = "2027-01-09T12:00:00Z"


def seed(fx):
    fx.state.parent.mkdir(parents=True)
    fx.state.write_text(OLD_STAMP + "\n")


def test_corrupt_limits_file_alarms_and_leaves_heartbeat_stale(fx):
    seed(fx)
    (fx.root / "ops" / "limits.yaml").write_text(
        "gates: [unclosed\n  queue_max_hours: : 4\n"
    )
    rc = fx.run()
    assert rc != 0
    assert fx.state.read_text().strip() == OLD_STAMP
    assert len(fx.notified()) == 1
    failed = fx.ce_items("watchdog-failed")
    assert (
        len(failed) == 1
        and failed[0]["state"] == "open"
        and failed[0]["source"] == "watchdog"
    )
    assert "limits" in failed[0]["text"]


def test_missing_records_root_alarms_and_logs_where_the_inbox_is_unreadable(
    fx, tmp_path
):
    seed(fx)
    gone = tmp_path / "no-such-root"
    argv = fx.argv()
    argv[argv.index("--root") + 1] = str(gone)
    argv[argv.index("--limits") + 1] = str(fx.root / "ops" / "limits.yaml")
    rc = fx.wd.main(argv)
    assert rc != 0
    assert fx.state.read_text().strip() == OLD_STAMP
    assert len(fx.notified()) == 1
    log = fx.state.parent / "watchdog-failures.log"
    assert log.exists() and "no-such-root" in log.read_text()


def test_unreadable_record_fails_the_run(fx):
    seed(fx)
    (fx.root / "ops" / "logs" / "alarms.jsonl").write_text("{not json\n")
    assert fx.run() != 0
    assert fx.state.read_text().strip() == OLD_STAMP
    assert len(fx.ce_items("watchdog-failed")) == 1


def test_failure_entry_is_updated_in_place_and_notifies_only_at_steps(fx):
    seed(fx)
    (fx.root / "ops" / "limits.yaml").write_text("{{{\n")
    assert fx.run() != 0
    assert fx.run(now=NOW.replace(hour=13)) != 0
    assert len(fx.ce_items("watchdog-failed")) == 1
    assert len(fx.notified()) == 1


def test_successful_run_after_failure_advances_the_heartbeat(fx):
    seed(fx)
    assert fx.run() == 0
    assert fx.state.read_text().strip() == iso(NOW)


def test_heartbeat_inside_the_repository_is_refused(fx):
    argv = fx.argv()
    argv[argv.index("--state-file") + 1] = str(fx.root / "heartbeat")
    assert fx.wd.main(argv) != 0
    assert not (fx.root / "heartbeat").exists()


def test_notification_is_behind_an_injectable_command(fx, wd):
    # the default is the host's notifier, but nothing here may fire it: only its argument vector is built
    argv = wd.default_notify_argv("title", 'a "quoted" message')
    assert argv[0].endswith("osascript") and "display notification" in argv[-1]
    assert wd.notify(["/bin/echo"], "t", "m") is True
