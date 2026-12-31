"""The stand-up's stale-heartbeat check: `watchdog.py --check-heartbeat` alarms in the ACE's inbox (read-only otherwise).

The threshold is two watchdog periods, the period read from ops/limits.yaml (cadence.watchdog), never restated.
"""

from datetime import timedelta

from conftest import NOW, iso, validator


def period_hours(wd, fx):
    return wd.interval_hours(fx.limits["cadence"]["watchdog"], fx.limits["cadence"])


def beat(fx, age_hours):
    fx.state.parent.mkdir(parents=True, exist_ok=True)
    fx.state.write_text(iso(NOW - timedelta(hours=age_hours)) + "\n")


def check(fx, capsys):
    rc = fx.run(extra=["--check-heartbeat"])
    return rc, capsys.readouterr().out


def test_a_fresh_heartbeat_writes_nothing(fx, wd, capsys):
    beat(fx, 2 * period_hours(wd, fx) - 0.1)
    rc, out = check(fx, capsys)
    assert rc == 0 and "fresh" in out
    assert fx.ace()["items"] == []
    assert fx.porcelain() == ""


def test_a_heartbeat_older_than_two_periods_raises_one_alarm_in_the_ace_inbox(
    fx, wd, capsys
):
    beat(fx, 2 * period_hours(wd, fx) + 0.1)
    rc, out = check(fx, capsys)
    assert rc == 0 and "stale" in out
    items = fx.ace()["items"]
    assert len(items) == 1
    i = items[0]
    assert (i["source"], i["kind"], i["pile"], i["state"]) == (
        "watchdog",
        "alarm",
        "now",
        "open",
    )
    assert i["id"] == "IN-ACE-1" and i["ts"] == iso(NOW)
    assert "watchdog:heartbeat-stale" in i["refs"]
    validator("inbox.schema.yaml").validate(fx.ace())


def test_the_threshold_follows_the_limits_file(fx, wd, capsys):
    fx.write_limits(**{"cadence.watchdog": "every 3 hours"})
    beat(fx, 5)
    assert "fresh" in check(fx, capsys)[1]
    beat(fx, 7)
    assert "stale" in check(fx, capsys)[1]


def test_a_missing_heartbeat_file_is_an_alarm_too(fx, capsys):
    assert not fx.state.exists()
    rc, out = check(fx, capsys)
    assert rc == 0 and "missing" in out
    assert len(fx.ace()["items"]) == 1


def test_running_it_twice_does_not_write_a_second_entry_while_the_first_is_open(
    fx, wd, capsys
):
    beat(fx, 10)
    check(fx, capsys)
    check(fx, capsys)
    assert len(fx.ace()["items"]) == 1


def test_a_closed_entry_does_not_block_a_new_one(fx, wd, capsys):
    beat(fx, 10)
    check(fx, capsys)
    items = fx.ace()["items"]
    items[0].update(state="done", closed_at=iso(NOW), outcome="seen")
    fx.ace_items(items)
    check(fx, capsys)
    assert len(fx.ace()["items"]) == 2
