"""The watchdog reload trigger: an event, not a person, reloads the watchdog's launchd agent.

reload_watchdog.sh renders the committed plist template, and when the rendering or the watchdog's script or lock has
changed since the last successful reload, it installs the rendering and reloads the agent (bootout, then bootstrap,
retried; RunAtLoad starts a pass at once, so any new approval, such as keychain access for gh, is asked for then). A
second launchd agent, glassbox-watchdog-reload, runs it whenever the watchdog's worktree changes those files.

What it may load is fixed by the script: exactly the expected Label, no Program key, ProgramArguments equal to the
allow-listed command. It loads only from a clean worktree whose HEAD is on origin/dev, after watchdog.py's import check.

Driven in a subprocess with a throwaway HOME, a throwaway git worktree, and fake launchctl, plutil and uv first on PATH
that log their arguments; nothing here touches the real launchd.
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
name=$(basename "$0")
if [ "$name" = launchctl ] && [ "$1" = bootstrap ]; then
  n=$(cat "$FAKE_COUNT" 2>/dev/null || echo 0); n=$((n + 1)); echo "$n" > "$FAKE_COUNT"
  if [ "$n" -le "${FAKE_BOOTSTRAP_FAILS:-0}" ]; then exit 5; fi
fi
if [ "$name" = plutil ]; then exit "${FAKE_PLUTIL_RC:-0}"; fi
if [ "$name" = uv ]; then exit "${FAKE_UV_RC:-0}"; fi
exit 0
"""

GIT = [
    "git",
    "-c",
    "user.name=t",
    "-c",
    "user.email=t@example.invalid",
    "-c",
    "commit.gpgsign=false",
]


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
    for name in ("launchctl", "plutil", "uv"):
        (fakes / name).write_text(FAKE)
        (fakes / name).chmod(0o755)
    log = tmp_path / "calls.log"
    log.touch()
    subprocess.run([*GIT, "init", "-q", str(wt)], check=True)

    class W:
        pass

    w = W()
    w.home, w.wt, w.sched, w.log, w.fakes = home, wt, sched, log, fakes
    w.uv = str(fakes / "uv")
    w.uid = subprocess.run(
        ["id", "-u"], capture_output=True, text=True, check=True
    ).stdout.strip()
    w.target = home / "Library" / "LaunchAgents" / "glassbox-watchdog.plist"
    w.trigger_target = (
        home / "Library" / "LaunchAgents" / "glassbox-watchdog-reload.plist"
    )
    w.state = home / ".glassbox" / "watchdog-reload.state"
    w.failures = home / ".glassbox" / "watchdog-failures.log"

    def commit(on_dev=True):
        subprocess.run([*GIT, "-C", str(wt), "add", "-A"], check=True)
        subprocess.run(
            [*GIT, "-C", str(wt), "commit", "-qm", "x", "--allow-empty"], check=True
        )
        if on_dev:
            subprocess.run(
                [*GIT, "-C", str(wt), "update-ref", "refs/remotes/origin/dev", "HEAD"],
                check=True,
            )

    def run(*args, **env):
        e = {
            "HOME": str(home),
            "PATH": f"{fakes}:/usr/bin:/bin",
            "GLASSBOX_UV": w.uv,
            "GLASSBOX_WORKTREE": str(wt),
            "GLASSBOX_RELOAD_WAIT": "0",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
            "FAKE_LOG": str(log),
            "FAKE_COUNT": str(tmp_path / "bootstrap.count"),
            **env,
        }
        (tmp_path / "bootstrap.count").unlink(missing_ok=True)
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

    def edit_template(old, new):
        t = sched / "launchd" / TEMPLATE.name
        t.write_text(t.read_text().replace(old, new, 1))
        commit()

    w.run, w.calls, w.commit, w.edit_template = run, calls, commit, edit_template
    commit()
    return w


def verbs(world):
    return [c.split()[1] for c in world.calls()]


def test_first_run_installs_the_rendering_and_reloads_the_agent(world):
    r = world.run()
    assert r.returncode == 0, r.stderr
    text = world.target.read_text()
    assert not re.search(r"__[A-Z][A-Z_]*__", text)
    p = plistlib.loads(text.encode())
    assert p["ProgramArguments"][0] == world.uv
    assert p["EnvironmentVariables"]["PATH"] == str(world.fakes)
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


def test_the_import_check_runs_before_the_load(world):
    world.run()
    lines = world.log.read_text().splitlines()
    uv = next(i for i, line in enumerate(lines) if line.startswith("uv "))
    boot = next(
        i for i, line in enumerate(lines) if line.startswith("launchctl bootstrap")
    )
    assert uv < boot
    assert lines[uv].endswith("org/tools/scheduled/watchdog.py --help")


def test_nothing_changed_means_no_reload(world):
    world.run()
    world.log.write_text("")
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert world.calls() == []


@pytest.mark.parametrize("changed", ["watchdog.py", "watchdog.py.lock"])
def test_a_change_to_the_script_or_lock_reloads(world, changed):
    world.run()
    world.log.write_text("")
    path = world.sched / changed
    path.write_text(path.read_text() + "# v2\n")
    world.commit()
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert verbs(world) == ["bootout", "bootstrap"]


def test_a_template_change_the_script_does_not_carry_is_refused(world):
    """What is installed is the script's own plist: a template that drifts from it is refused, never installed."""
    world.run()
    before = world.target.read_text()
    world.log.write_text("")
    world.edit_template(
        "</dict>\n</plist>",
        "  <key>Nice</key>\n  <integer>1</integer>\n</dict>\n</plist>",
    )
    _refused(world, world.run(), "differs")
    assert world.target.read_text() == before


def test_a_template_comment_change_is_not_a_difference(world):
    """Only the plist from its <plist> line down is compared; the comment above it is for humans."""
    world.edit_template("a mechanical check", "a mechanical check (reworded)")
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert "reworded" not in world.target.read_text()


def test_the_installed_plist_is_exactly_the_script_plist(world):
    world.run()
    assert plistlib.loads(world.target.read_bytes()) == {
        "Label": "glassbox-watchdog",
        "ProgramArguments": [
            world.uv,
            "run",
            "--script",
            "--locked",
            "--offline",
            f"{world.wt}/org/tools/scheduled/watchdog.py",
            "--root",
            str(world.wt),
            "--sync",
        ],
        "EnvironmentVariables": {"HOME": str(world.home), "PATH": str(world.fakes)},
        "WorkingDirectory": str(world.wt),
        "StartInterval": 3600,
        "RunAtLoad": True,
        "StandardOutPath": f"{world.home}/.glassbox/watchdog.log",
        "StandardErrorPath": f"{world.home}/.glassbox/watchdog.log",
    }
    assert world.target.stat().st_mode & 0o777 == 0o644
    assert "<!--" not in world.target.read_text()


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (
            "    <string>--sync</string>",
            "    <string>--evil</string><string>--sync</string>",
        ),
        (
            "  <key>WorkingDirectory</key>",
            "  <key>ProgramArguments</key>\n  <array>\n    <string>/bin/sh</string>\n  </array>\n  <key>WorkingDirectory</key>",
        ),
        (
            "  <key>RunAtLoad</key>",
            "  <key>Program </key >\n  <string>/bin/evil</string>\n  <key>RunAtLoad</key>",
        ),
        (
            "    <key>PATH</key>",
            "    <key>DYLD_INSERT_LIBRARIES</key>\n    <string>/x.dylib</string>\n    <key>PATH</key>",
        ),
        (
            "  <key>RunAtLoad</key>",
            "  <key>KeepAlive</key>\n  <true/>\n  <key>RunAtLoad</key>",
        ),
        ("<string>glassbox-watchdog</string>", "<string>com.example.other</string>"),
        ("<string>run</string>", "<string>__NEW__</string>"),
    ],
    ids=[
        "two-strings-one-line",
        "second-program-arguments",
        "spaced-program-key",
        "extra-env",
        "extra-key",
        "foreign-label",
        "leftover-placeholder",
    ],
)
def test_any_plist_other_than_the_script_plist_is_refused(world, old, new):
    world.edit_template(old, new)
    _refused(world, world.run(), "differs")
    assert not world.target.exists()


def test_an_entity_in_the_doctype_is_never_installed(world):
    """The header above <plist> is the script's too, so a DOCTYPE internal subset cannot reach launchd."""
    world.edit_template(
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">',
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd" [<!ENTITY e "x">]>',
    )
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert "ENTITY" not in world.target.read_text()


def test_an_installed_plist_edited_by_hand_is_restored(world):
    world.run()
    world.log.write_text("")
    world.target.write_text(world.target.read_text().replace("--sync", "--commit"))
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert "--commit" not in world.target.read_text()
    assert verbs(world) == ["bootout", "bootstrap"]


def test_a_transient_bootstrap_failure_is_retried_in_the_same_run(world):
    r = world.run(FAKE_BOOTSTRAP_FAILS="2")
    assert r.returncode == 0, r.stderr
    assert verbs(world) == ["bootout", "bootstrap", "bootstrap", "bootstrap"]
    assert world.state.exists()
    assert not world.failures.exists()


def test_a_persistent_bootstrap_failure_is_recorded_and_retried_at_the_next_trigger(
    world,
):
    r = world.run(FAKE_BOOTSTRAP_FAILS="99")
    assert r.returncode != 0
    assert verbs(world) == ["bootout"] + ["bootstrap"] * 5
    assert not world.state.exists()
    assert "not loaded" in world.failures.read_text()
    world.log.write_text("")
    r = world.run()
    assert r.returncode == 0, r.stderr
    assert verbs(world) == ["bootout", "bootstrap"]


def _refused(world, r, words):
    assert r.returncode != 0
    assert words in r.stderr, r.stderr
    assert world.calls() == []


def test_a_plist_that_fails_lint_is_refused_and_nothing_is_touched(world):
    world.run()
    before = world.target.read_text()
    world.log.write_text("")
    (world.sched / "watchdog.py").write_text("# v2\n")
    world.commit()
    _refused(world, world.run(FAKE_PLUTIL_RC="1"), "lint")
    assert world.target.read_text() == before


def test_a_dirty_worktree_is_refused(world):
    (world.sched / "watchdog.py").write_text("# uncommitted\n")
    _refused(world, world.run(), "uncommitted")


def test_an_untracked_file_in_the_worktree_is_refused(world):
    (world.sched / "planted.py").write_text("# untracked\n")
    _refused(world, world.run(), "uncommitted")


def test_trailing_blank_lines_in_the_template_are_a_difference(world):
    """The compare is byte-exact: no command substitution strips trailing newlines."""
    t = world.sched / "launchd" / TEMPLATE.name
    t.write_text(t.read_text() + "\n\n")
    world.commit()
    _refused(world, world.run(), "differs")
    assert not world.target.exists()


def test_a_head_not_on_origin_dev_is_refused(world):
    (world.sched / "watchdog.py").write_text("# local commit\n")
    world.commit(on_dev=False)
    _refused(world, world.run(), "origin/dev")


def test_a_failed_import_check_is_refused(world):
    _refused(world, world.run(FAKE_UV_RC="1"), "import check")


def test_a_missing_template_is_refused(world):
    (world.sched / "launchd" / TEMPLATE.name).unlink()
    world.commit()
    _refused(world, world.run(), "no template")
    assert not world.target.exists()


@pytest.mark.parametrize("setting", ["GLASSBOX_WORKTREE", "GLASSBOX_UV", "HOME"])
def test_missing_settings_are_refused_before_anything_runs(world, setting):
    r = world.run(**{setting: ""})
    _refused(world, r, f"{setting} is not set")
    assert not world.target.exists()


@pytest.mark.parametrize(
    ("odd", "words"),
    [
        ("/x/a&b/uv", "character"),
        ("/x/a|b/uv", "character"),
        ("/x/a<b/uv", "character"),
        ("/x/a\\b/uv", "character"),
        ("/x/../etc/uv", ".."),
        ("relative/uv", "absolute"),
    ],
)
def test_a_setting_with_specials_dot_dot_or_relative_is_refused(world, odd, words):
    _refused(world, world.run(GLASSBOX_UV=odd), words)
    assert not world.target.exists()
    assert list(world.home.iterdir()) == []  # a refused setting creates nothing


def test_the_last_failed_bootstrap_is_not_followed_by_a_wait(world):
    (world.fakes / "sleep").write_text('#!/bin/sh\necho "sleep $*" >> "$FAKE_LOG"\n')
    (world.fakes / "sleep").chmod(0o755)
    world.run(FAKE_BOOTSTRAP_FAILS="99")
    assert world.log.read_text().splitlines().count("sleep 0") == 4


def test_a_relative_home_is_refused_by_the_absolute_check_alone(
    world, tmp_path, monkeypatch
):
    """Every other setting valid and HOME relative: only the absolute-path check can refuse it."""
    monkeypatch.chdir(tmp_path)
    r = world.run(HOME="reload-home")
    _refused(world, r, "absolute")
    assert list(world.home.iterdir()) == []  # nothing made under the relative HOME


def test_the_retry_wait_is_the_configured_one(world):
    (world.fakes / "sleep").write_text('#!/bin/sh\necho "sleep $*" >> "$FAKE_LOG"\n')
    (world.fakes / "sleep").chmod(0o755)
    world.run(FAKE_BOOTSTRAP_FAILS="1", GLASSBOX_RELOAD_WAIT="7")
    assert "sleep 7" in world.log.read_text().splitlines()


def test_a_failed_install_step_stops_before_launchctl(world):
    """set -e: when the plist cannot be put in place, nothing is booted out or bootstrapped."""
    (world.home / "Library").mkdir()
    (world.home / "Library" / "LaunchAgents").write_text("not a directory\n")
    r = world.run()
    assert r.returncode != 0
    assert world.calls() == []
    assert not world.state.exists()


def test_install_trigger_installs_and_loads_the_reload_agent(world):
    r = world.run("--install-trigger")
    assert r.returncode == 0, r.stderr
    p = plistlib.loads(world.trigger_target.read_bytes())
    assert p["Label"] == "glassbox-watchdog-reload"
    assert world.calls() == [
        f"launchctl bootout gui/{world.uid}/glassbox-watchdog-reload",
        f"launchctl bootstrap gui/{world.uid} {world.trigger_target}",
    ]


def test_install_trigger_refuses_a_foreign_trigger_command(world):
    t = world.sched / "launchd" / TRIGGER.name
    t.write_text(
        t.read_text().replace("<string>/bin/sh</string>", "<string>/bin/bash</string>")
    )
    world.commit()
    _refused(world, world.run("--install-trigger"), "differs")


def test_the_installed_trigger_is_exactly_the_script_trigger(world):
    world.run("--install-trigger")
    assert plistlib.loads(world.trigger_target.read_bytes()) == {
        "Label": "glassbox-watchdog-reload",
        "ProgramArguments": [
            "/bin/sh",
            f"{world.wt}/org/tools/scheduled/reload_watchdog.sh",
        ],
        "EnvironmentVariables": {
            "HOME": str(world.home),
            "PATH": "/usr/bin:/bin",
            "GLASSBOX_UV": world.uv,
            "GLASSBOX_WORKTREE": str(world.wt),
        },
        "WatchPaths": [
            f"{world.wt}/org/tools/scheduled",
            f"{world.wt}/org/tools/scheduled/launchd",
        ],
        "RunAtLoad": True,
        "ThrottleInterval": 60,
        "StandardOutPath": f"{world.home}/.glassbox/watchdog-reload.log",
        "StandardErrorPath": f"{world.home}/.glassbox/watchdog-reload.log",
    }


def test_every_launchctl_call_is_bootout_or_bootstrap_of_the_two_labels(world):
    world.run("--install-trigger")
    world.run()
    labels = ("glassbox-watchdog", "glassbox-watchdog-reload")
    for call in world.calls():
        _, verb, *args = call.split()
        if verb == "bootout":
            assert args[0].rsplit("/", 1)[1] in labels, call
        else:
            assert verb == "bootstrap", call
            assert Path(args[-1]).name in tuple(f"{label}.plist" for label in labels), (
                call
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


def test_the_allowed_watchdog_command_matches_the_template():
    """The script's allow-list and the committed template agree, so a real reload is never refused."""
    assert _render(TEMPLATE)["ProgramArguments"] == [
        "/u/uv",
        "run",
        "--script",
        "--locked",
        "--offline",
        "/w/org/tools/scheduled/watchdog.py",
        "--root",
        "/w",
        "--sync",
    ]
