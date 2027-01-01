"""The watchdog reload trigger: an event, not a person, reloads the watchdog's launchd agent.

reload_watchdog.sh renders the committed plist template, and when the rendering or the watchdog's script or lock has
changed since the last successful reload, it installs the rendering and reloads the agent (bootout, then bootstrap;
RunAtLoad starts a pass at once, so any new approval, such as keychain access for gh, is asked for then). A second
launchd agent, glassbox-watchdog-reload, runs it whenever the watchdog's worktree changes those files.

Driven in a subprocess with a throwaway HOME and worktree, and fake launchctl and plutil first on PATH that log their
arguments; nothing here touches the real launchd.
"""

import plistlib
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import SCHEDULED

SCRIPT = SCHEDULED / "reload_watchdog.sh"
TEMPLATE = SCHEDULED / "launchd" / "glassbox-watchdog.plist"
TRIGGER = SCHEDULED / "launchd" / "glassbox-watchdog-reload.plist"

FAKE = """#!/bin/sh
echo "$(basename "$0") $*" >> "$FAKE_LOG"
if [ "$(basename "$0")" = launchctl ] && [ "$1" = bootstrap ]; then exit "${FAKE_BOOTSTRAP_RC:-0}"; fi
if [ "$(basename "$0")" = plutil ]; then exit "${FAKE_PLUTIL_RC:-0}"; fi
exit 0
"""


@pytest.fixture
def world(tmp_path):
    home = tmp_path / "reload-home"
    home.mkdir()
    wt = tmp_path / "wt"
    sched = wt / "org" / "tools" / "scheduled"
    (sched / "launchd").mkdir(parents=True)
    shutil.copy(TEMPLATE, sched / "launchd" / TEMPLATE.name)
    shutil.copy(TRIGGER, sched / "launchd" / TRIGGER.name)
    shutil.copy(SCRIPT, sched / SCRIPT.name)
    (sched / "watchdog.py").write_text("# watchdog v1\n")
    (sched / "watchdog.py.lock").write_text("lock v1\n")
    fakes = tmp_path / "reload-bin"
    fakes.mkdir()
    for name in ("launchctl", "plutil"):
        (fakes / name).write_text(FAKE)
        (fakes / name).chmod(0o755)
    log = tmp_path / "calls.log"
    log.touch()

    class W:
        pass

    w = W()
    w.home, w.wt, w.sched, w.log, w.fakes = home, wt, sched, log, fakes
    w.uid = subprocess.run(
        ["id", "-u"], capture_output=True, text=True, check=True
    ).stdout.strip()
    w.target = home / "Library" / "LaunchAgents" / "glassbox-watchdog.plist"
    w.trigger_target = (
        home / "Library" / "LaunchAgents" / "glassbox-watchdog-reload.plist"
    )
    w.state = home / ".glassbox" / "watchdog-reload.state"

    def run(*args, **env):
        e = {
            "HOME": str(home),
            "PATH": f"{fakes}:/usr/bin:/bin",
            "GLASSBOX_UV": "/opt/uvdir/uv",
            "GLASSBOX_WORKTREE": str(wt),
            "FAKE_LOG": str(log),
            **env,
        }
        return subprocess.run(
            ["/bin/sh", str(sched / SCRIPT.name), *args],
            env=e,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def calls():
        return [
            line
            for line in log.read_text().splitlines()
            if line.startswith("launchctl")
        ]

    w.run, w.calls = run, calls
    return w


def test_first_run_installs_the_rendering_and_reloads_the_agent(world):
    r = world.run()
    assert r.returncode == 0, r.stderr
    text = world.target.read_text()
    assert not re.search(r"__[A-Z][A-Z_]*__", text)
    p = plistlib.loads(text.encode())
    assert p["ProgramArguments"][0] == "/opt/uvdir/uv"
    assert p["EnvironmentVariables"]["PATH"] == "/opt/uvdir"
    assert p["WorkingDirectory"] == str(world.wt)
    assert world.calls() == [
        f"launchctl bootout gui/{world.uid}/glassbox-watchdog",
        f"launchctl bootstrap gui/{world.uid} {world.target}",
    ]
    assert world.state.exists()
    assert (
        "reloaded glassbox-watchdog"
        in (world.home / ".glassbox" / "watchdog-reload.log").read_text()
    )


def test_nothing_changed_means_no_reload(world):
    world.run()
    world.log.write_text("")
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert world.calls() == []


@pytest.mark.parametrize(
    "changed", ["launchd/glassbox-watchdog.plist", "watchdog.py", "watchdog.py.lock"]
)
def test_a_change_to_the_template_script_or_lock_reloads(world, changed):
    world.run()
    world.log.write_text("")
    path = world.sched / changed
    path.write_text(
        path.read_text().replace(
            "</dict>", "  <key>Nice</key>\n  <integer>1</integer>\n</dict>", 1
        )
        if changed.endswith(".plist")
        else path.read_text() + "# v2\n"
    )
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert [c.split()[1] for c in world.calls()] == ["bootout", "bootstrap"]


def test_an_installed_plist_edited_by_hand_is_restored(world):
    world.run()
    world.log.write_text("")
    world.target.write_text(world.target.read_text().replace("--sync", "--commit"))
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert "--commit" not in world.target.read_text()
    assert [c.split()[1] for c in world.calls()] == ["bootout", "bootstrap"]


def test_a_failed_bootstrap_is_retried_at_the_next_trigger(world):
    r = world.run(FAKE_BOOTSTRAP_RC="5")
    assert r.returncode != 0
    assert not world.state.exists()
    world.log.write_text("")
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert [c.split()[1] for c in world.calls()] == ["bootout", "bootstrap"]


def test_a_leftover_placeholder_is_refused_and_nothing_is_touched(world):
    world.run()
    before = world.target.read_text()
    world.log.write_text("")
    t = world.sched / "launchd" / TEMPLATE.name
    t.write_text(
        t.read_text().replace("<string>run</string>", "<string>__NEW__</string>")
    )
    r = world.run()
    assert r.returncode != 0
    assert "placeholder" in r.stderr
    assert world.target.read_text() == before
    assert world.calls() == []


def test_a_plist_that_fails_lint_is_refused_and_nothing_is_touched(world):
    world.run()
    before = world.target.read_text()
    world.log.write_text("")
    (world.sched / "watchdog.py").write_text("# v2\n")
    r = world.run(FAKE_PLUTIL_RC="1")
    assert r.returncode != 0
    assert "lint" in r.stderr
    assert world.target.read_text() == before
    assert world.calls() == []


def test_missing_settings_are_refused_before_anything_runs(world):
    r = world.run(GLASSBOX_WORKTREE="")
    assert r.returncode != 0
    assert world.calls() == []
    assert not world.target.exists()


def test_install_trigger_installs_and_loads_the_reload_agent(world):
    r = world.run("--install-trigger")
    assert r.returncode == 0, r.stderr
    p = plistlib.loads(world.trigger_target.read_bytes())
    assert p["Label"] == "glassbox-watchdog-reload"
    assert world.calls() == [
        f"launchctl bootout gui/{world.uid}/glassbox-watchdog-reload",
        f"launchctl bootstrap gui/{world.uid} {world.trigger_target}",
    ]


def test_every_launchctl_call_names_only_the_two_watchdog_labels(world):
    world.run("--install-trigger")
    world.run()
    for call in world.calls():
        target = call.split()[-1]
        assert target.endswith(
            ("/glassbox-watchdog", "/glassbox-watchdog-reload", ".plist")
        ), call
        if target.endswith(".plist"):
            assert Path(target).name in (
                "glassbox-watchdog.plist",
                "glassbox-watchdog-reload.plist",
            )


def _render(path):
    text = path.read_text()
    for k, v in {
        "__UV_DIR__": "/u",
        "__UV__": "/u/uv",
        "__HOME__": "/h",
        "__WORKTREE__": "/w",
    }.items():
        text = text.replace(k, v)
    return plistlib.loads(text.encode())


def test_trigger_template_watches_the_watchdog_files_and_runs_the_script():
    p = _render(TRIGGER)
    assert p["Label"] == "glassbox-watchdog-reload"
    assert p["ProgramArguments"] == [
        "/bin/sh",
        "/w/org/tools/scheduled/reload_watchdog.sh",
    ]
    assert set(p["WatchPaths"]) == {
        "/w/org/tools/scheduled",
        "/w/org/tools/scheduled/launchd",
    }
    assert p["RunAtLoad"] is True
    assert set(p["EnvironmentVariables"]) == {
        "HOME",
        "PATH",
        "GLASSBOX_UV",
        "GLASSBOX_WORKTREE",
    }
    assert p["EnvironmentVariables"]["PATH"] == "/usr/bin:/bin"
    assert "StartInterval" not in p  # an event, not a timer
