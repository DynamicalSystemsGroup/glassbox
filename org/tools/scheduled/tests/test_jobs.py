"""One committed job per cadence key, intervals read and not restated (R6), and the launchd definition (R8)."""

import plistlib
import re

import yaml
from conftest import REPO, SCHEDULED, real_limits

JOBS = SCHEDULED / "jobs"
MODEL_DRIVEN = {
    "standup",
    "sync",
    "reporting_window",
    "register_audit",
    "watercooler",
    "watch",
    "chief_engineer_report",
}
HOST = {"watchdog", "clean_rebuild", "running_skeleton"}


def jobs():
    return {p.stem: yaml.safe_load(p.read_text()) for p in sorted(JOBS.glob("*.yaml"))}


def test_one_job_per_cadence_key_except_debrief():
    keys = set(real_limits()["cadence"]) - {"debrief"}
    assert set(jobs()) == keys
    assert keys == MODEL_DRIVEN | HOST


def test_each_job_has_its_fields_and_the_right_runner():
    for key, j in jobs().items():
        assert j["cadence"] == key
        assert j["name"] == "glassbox-" + key.replace("_", "-")
        assert j["runner"] == ("claude-task" if key in MODEL_DRIVEN else "host-job")
        assert j["brief"], key
        for b in [j["brief"]] if isinstance(j["brief"], str) else j["brief"]:
            path = b.split("#")[0].split(" ")[0]
            assert (REPO / path).exists(), (key, path)
        if j["runner"] == "claude-task":
            assert j["prompt"].strip()
            assert "command" not in j
        else:
            assert "prompt" not in j
            assert (
                "command" in j
            )  # a list, or null with waits_on where the command's owner has not landed it


def test_no_job_restates_an_interval():
    limits = real_limits()["cadence"]
    for key, j in jobs().items():
        text = (JOBS / (key + ".yaml")).read_text()
        value = str(limits[key])
        assert value not in text, key
        assert not re.search(
            r"\bevery \d+ (hours?|minutes?)\b|\bhourly\b|\bdaily\b|\bweekly\b",
            yaml.safe_dump(
                {k: v for k, v in j.items() if k not in ("prompt", "brief", "note")}
            ),
        ), key


def test_register_audit_task_dispatches_register_auditors_and_ends_the_bootstrap():
    t = jobs()["register_audit"]["prompt"]
    assert "register-auditor" in t and "bootstrap" in t and "S0/WP1a" in t


def test_watchdog_job_is_the_launchd_agent():
    j = jobs()["watchdog"]
    assert j["launchd"] == "org/tools/scheduled/launchd/glassbox-watchdog.plist"
    assert (REPO / j["launchd"]).exists()


def load_plist():
    text = (SCHEDULED / "launchd" / "glassbox-watchdog.plist").read_text()
    return text, plistlib.loads(text.encode())


def test_plist_environment_is_exactly_home_and_a_path_of_uvs_directory():
    _, p = load_plist()
    env = p["EnvironmentVariables"]
    assert set(env) == {"HOME", "PATH"}
    assert ":" not in env["PATH"] and env["PATH"].startswith("__UV")


def test_plist_runs_the_locked_offline_script_at_the_watchdog_cadence(wd):
    _, p = load_plist()
    args = p["ProgramArguments"]
    for a in ("run", "--script", "--locked", "--offline"):
        assert a in args
    assert args[0] == "__UV__" and any(
        a.endswith("org/tools/scheduled/watchdog.py") for a in args
    )
    assert "--sync" in args
    # the watchdog takes no merge lock and commits nothing (S0/WP22-R4): the template no longer passes these
    for a in ("--commit", "--push"):
        assert a not in args
    assert p["StartInterval"] == int(
        wd.interval_hours(
            real_limits()["cadence"]["watchdog"], real_limits()["cadence"]
        )
        * 3600
    )
    assert p["Label"].startswith("glassbox-")


def strip_comments(text, kind):
    if kind == "plist":
        return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    return "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("#")
    )


def test_script_and_plist_are_model_free_outside_comments():
    pat = re.compile(r"claude|model|anthropic|llm", re.IGNORECASE)
    for path, kind in (
        (SCHEDULED / "watchdog.py", "py"),
        (SCHEDULED / "launchd" / "glassbox-watchdog.plist", "plist"),
    ):
        code = strip_comments(path.read_text(), kind)
        # trailing comments on code lines are comments too
        code = (
            "\n".join(re.sub(r"\s#.*$", "", l) for l in code.splitlines())
            if kind == "py"
            else code
        )
        assert not [l for l in code.splitlines() if pat.search(l)], path


def test_no_bare_python_invocations_in_the_scheduled_tools():
    pat = re.compile(r"(^|[\s;|&(])python3?(\s|$)")
    for p in SCHEDULED.rglob("*"):
        if (
            p.is_dir()
            or "tests" in p.parts
            or p.suffix in (".lock",)
            or "__pycache__" in p.parts
        ):
            continue
        for line in p.read_text().splitlines():
            if pat.search(line) and "uv run" not in line:
                raise AssertionError(f"{p}: {line}")
