"""The two shared-file edits (IN-ACE-9): heartbeat out of the inbox, the gate PM's stamp in (D8)."""

import glob

import yaml
from conftest import REPO, validator


def test_the_inboxes_of_the_repository_still_validate():
    v = validator("inbox.schema.yaml")
    files = sorted(glob.glob(str(REPO / "ops" / "inbox" / "*.yaml")))
    assert len(files) == 2
    for f in files:
        with open(f) as fh:
            doc = yaml.safe_load(fh)
        assert list(v.iter_errors(doc)) == [], f


def test_watchdog_last_run_is_gone_from_the_inbox_and_a_stamp_is_accepted():
    v = validator("inbox.schema.yaml")
    assert list(
        v.iter_errors(
            {
                "owner": "chief-engineer",
                "watchdog_last_run": "2027-01-01T00:00Z",
                "items": [],
            }
        )
    )
    assert (
        list(
            v.iter_errors(
                {"owner": "ACE", "gate_pm_stamp": "2027-01-01T00:00:00Z", "items": []}
            )
        )
        == []
    )
    assert list(
        v.iter_errors({"owner": "ACE", "gate_pm_stamp": "yesterday", "items": []})
    )


def test_signals_wording_names_the_state_file_and_the_stamp_and_still_validates():
    text = (REPO / "org" / "signals.yaml").read_text()
    assert "watchdog_last_run" not in text
    assert "gate_pm_stamp" in text and "outside the repository" in text
    doc = yaml.safe_load(text)
    assert list(validator("signals.schema.yaml").iter_errors(doc)) == []
    limits = yaml.safe_load((REPO / "ops" / "limits.yaml").read_text())
    for c in doc["watchdog"]["checks"]:
        for key in __import__("re").findall(
            r"\b([a-z_]+\.[a-z_]+_(?:hours|days))\b", c["when"]
        ):
            a, b = key.split(".")
            assert b in limits[a], key


def test_every_check_the_watchdog_runs_is_named_in_signals():
    from conftest import load_watchdog

    wd = load_watchdog()
    ran = {c.__name__.removeprefix("check_").replace("_", "-") for c in wd.CHECKS}
    doc = yaml.safe_load((REPO / "org" / "signals.yaml").read_text())
    named = {c["id"] for c in doc["watchdog"]["checks"]}
    missing = sorted(ran - named)
    assert missing == [], (
        f"checks the watchdog runs that signals.yaml does not name: {missing}"
    )
