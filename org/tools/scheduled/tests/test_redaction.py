"""The watchdog writes no machine-local fact into an inbox file: the inbox write redacts every string of the item."""

import socket

from conftest import load_watchdog


def test_write_item_redacts_paths_and_host(tmp_path, monkeypatch):
    monkeypatch.setattr(socket, "gethostname", lambda: "Buildbox.lan")
    wd = load_watchdog()
    inbox = tmp_path / "ops" / "inbox" / "chief-engineer.yaml"
    inbox.parent.mkdir(parents=True)
    inbox.write_text("owner: chief-engineer\nitems: []\n")
    pending = wd.Pending(tmp_path)
    pending.write_item(
        wd.CE,
        {
            "id": "IN-CE-1",
            "ts": "2027-01-10T12:00:00Z",
            "source": "watchdog",
            "kind": "escalation",
            "text": f"WatchdogError: the merge lock {tmp_path}/.git/glassbox-merge.lock is held "
            "by merge-gate (worktree /Users/z/Documents/GitHub/glassbox-wt/S0-pm, pid 1, host Buildbox.lan)",
            "refs": ["watchdog:watchdog-failed"],
            "state": "open",
        },
    )
    pending.write()
    text = inbox.read_text()
    assert (
        "/Users/" not in text and "Buildbox" not in text and str(tmp_path) not in text
    )
    assert ".git/glassbox-merge.lock" in text
    assert "<local-path>" in text and "<host>" in text
