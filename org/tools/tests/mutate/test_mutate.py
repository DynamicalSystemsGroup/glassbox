"""The mutation tool (org/tools/mutate.py): a reviewer's mutants, run where the harness can allow them by name.

A reviewer writes its mutants to `.mutants/plan.json` (an ignored folder) with the Write tool, then runs the one exact
command `UV_PYTHON_PREFERENCE=only-managed uv run --quiet org/tools/mutate.py`, which `.claude/settings.json` allows. The
tool clones the worktree's HEAD to a temporary directory outside every repository, runs the named tests there once
unmutated (they must pass), then once per mutant with that one exact replacement applied, and reports each mutant as
killed, survived or not applied. It never writes the worktree, except `.mutants/result.json`.

Each test builds a throwaway repository with a two-line module and its tests, and runs the real tool on it with the
`scheduled` profile (pytest through uv, no project).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

TOOLS = Path(__file__).resolve().parents[2]
TOOL = TOOLS / "mutate.py"
ROOT = TOOLS.parents[1]

GIT = [
    "git",
    "-c",
    "user.name=t",
    "-c",
    "user.email=t@example.invalid",
    "-c",
    "commit.gpgsign=false",
]

MODULE = "def sign(x):\n    return 1 if x > 0 else -1\n"
TESTS = "from calc import sign\n\n\ndef test_sign():\n    assert sign(2) == 1\n    assert sign(-3) == -1\n"


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    (r / "calc.py").write_text(MODULE)
    (r / "test_calc.py").write_text(TESTS)
    (r / ".gitignore").write_text(".mutants/\n")
    subprocess.run([*GIT, "init", "-q", str(r)], check=True)
    subprocess.run([*GIT, "-C", str(r), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(r), "commit", "-qm", "x"], check=True)
    (r / ".mutants").mkdir()
    return r


def plan(repo, mutants, tests=("test_calc.py", "-q"), profile="scheduled", **extra):
    (repo / ".mutants" / "plan.json").write_text(
        json.dumps(
            {"profile": profile, "tests": list(tests), "mutants": mutants, **extra}
        )
    )


def run(repo):
    return subprocess.run(
        [sys.executable, str(TOOL)],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )


def result(repo):
    return {
        m["id"]: m["status"]
        for m in json.loads((repo / ".mutants" / "result.json").read_text())["mutants"]
    }


SANDBOXED = sys.platform == "darwin" and Path("/usr/bin/sandbox-exec").exists()
needs_sandbox = pytest.mark.skipif(
    not SANDBOXED, reason="the tool runs mutants only under macOS sandbox-exec"
)

KILLED = {
    "id": "return-2",
    "path": "calc.py",
    "old": "return 1 if",
    "new": "return 2 if",
}
SURVIVES = {"id": "ge-zero", "path": "calc.py", "old": "x > 0", "new": "x >= 0"}


@needs_sandbox
def test_a_mutant_the_tests_catch_is_killed(repo):
    plan(repo, [KILLED])
    r = run(repo)
    assert r.returncode == 0, r.stdout + r.stderr
    assert result(repo) == {"return-2": "killed"}


@needs_sandbox
def test_a_mutant_the_tests_miss_survives_and_the_exit_says_so(repo):
    plan(repo, [KILLED, SURVIVES])
    r = run(repo)
    assert r.returncode == 1
    assert result(repo) == {"return-2": "killed", "ge-zero": "survived"}
    assert "ge-zero survived" in r.stdout


@pytest.mark.parametrize(
    "mutant",
    [
        {"id": "absent", "path": "calc.py", "old": "x < 0", "new": "x <= 0"},
        {"id": "twice", "path": "calc.py", "old": "1", "new": "2"},
    ],
    ids=["old-text-absent", "old-text-not-unique"],
)
@needs_sandbox
def test_a_mutant_that_does_not_apply_exactly_once_is_reported_not_applied(
    repo, mutant
):
    plan(repo, [mutant])
    r = run(repo)
    assert r.returncode == 1
    assert result(repo) == {mutant["id"]: "not-applied"}


@needs_sandbox
def test_a_red_baseline_runs_no_mutant(repo):
    (repo / "test_calc.py").write_text(TESTS.replace("== 1", "== 7"))
    subprocess.run([*GIT, "-C", str(repo), "commit", "-qam", "red"], check=True)
    plan(repo, [KILLED])
    r = run(repo)
    assert r.returncode == 2
    assert "baseline" in r.stderr


@needs_sandbox
def test_the_worktree_is_never_written(repo):
    plan(repo, [KILLED, SURVIVES])
    before = {
        p: p.read_bytes()
        for p in repo.rglob("*")
        if p.is_file() and ".git" not in p.parts
    }
    run(repo)
    after = {
        p: p.read_bytes()
        for p in repo.rglob("*")
        if p.is_file() and ".git" not in p.parts
    }
    assert set(after) - set(before) == {repo / ".mutants" / "result.json"}
    assert {p: b for p, b in after.items() if p in before} == before
    status = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert status.stdout == ""


@needs_sandbox
def test_mutants_apply_to_the_committed_head_not_to_uncommitted_edits(repo):
    (repo / "calc.py").write_text(
        MODULE.replace("x > 0", "x > 100")
    )  # uncommitted; the copy must not see it
    plan(repo, [KILLED])
    r = run(repo)
    assert r.returncode == 0, r.stdout + r.stderr
    report = json.loads((repo / ".mutants" / "result.json").read_text())
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert report["commit"] == head


@needs_sandbox
def test_no_temporary_directory_is_left(repo, tmp_path, monkeypatch):
    scratch = tmp_path / "tmp"
    scratch.mkdir()
    monkeypatch.setenv("TMPDIR", str(scratch))
    plan(repo, [KILLED])
    run(repo)
    assert list(scratch.iterdir()) == []


@pytest.mark.parametrize(
    ("change", "words"),
    [
        ({"profile": "shell"}, "profile"),
        (
            {"mutants": [{**KILLED, "path": "../repo/calc.py"}]},
            "path",
        ),  # a real file, reached through ..
        ({"mutants": [{**KILLED, "path": "/etc/hosts"}]}, "path"),
        ({"mutants": [{**KILLED, "path": "missing.py"}]}, "path"),
        ({"mutants": [KILLED, KILLED]}, "id"),
        ({"mutants": []}, "mutants"),
        ({"tests": []}, "tests"),
        ({"tests": ["test_calc.py", 3]}, "tests"),
        ({"timeout": 0}, "timeout"),
        ({"extra": 1}, "key"),
        ({"tests": ["-p", "evil"]}, "tests"),
        ({"tests": ["--rootdir=/"]}, "tests"),
        ({"tests": ["-o", "addopts=-p evil"]}, "tests"),
        ({"tests": ["/etc"]}, "tests"),
        ({"tests": ["../repo/test_calc.py"]}, "tests"),
        ({"tests": ["@args.txt"]}, "tests"),
        ({"tests": ["test_calc.py", "-k"]}, "tests"),
        ({"profile": "project"}, "project"),
        ({"project": "calc.py"}, "project"),
        ({"profile": "project", "project": "../repo"}, "project"),
        ({"profile": "project", "project": "/tmp"}, "project"),
        ({"profile": "project", "project": "calc.py"}, "project"),
        ({"profile": "project", "project": "."}, "project"),
        ({"profile": "project", "project": 3}, "project"),
    ],
    ids=[
        "unknown-profile",
        "dot-dot-path",
        "absolute-path",
        "missing-file",
        "duplicate-id",
        "no-mutants",
        "no-tests",
        "non-string-test",
        "zero-timeout",
        "unknown-key",
        "plugin-flag",
        "rootdir-flag",
        "ini-override",
        "absolute-test-path",
        "dot-dot-test-path",
        "args-file",
        "flag-without-value",
        "project-profile-without-project",
        "project-with-another-profile",
        "project-through-dot-dot",
        "absolute-project",
        "project-not-a-folder",
        "project-without-pyproject",
        "non-string-project",
    ],
)
def test_a_bad_plan_is_refused_before_anything_runs(repo, change, words):
    body = {
        "profile": "scheduled",
        "tests": ["test_calc.py"],
        "mutants": [KILLED],
        **change,
    }
    (repo / ".mutants" / "plan.json").write_text(json.dumps(body))
    r = run(repo)
    assert r.returncode == 2
    assert words in r.stderr, r.stderr
    assert not (repo / ".mutants" / "result.json").exists()


def test_allowed_flags_and_node_ids_pass_the_plan_check(repo):
    sys.path.insert(0, str(TOOLS))
    try:
        import mutate
    finally:
        sys.path.pop(0)
    mutate.check_tests(
        repo,
        [
            "-q",
            "-x",
            "-v",
            "-k",
            "sign and not slow",
            "-n",
            "2",
            "test_calc.py::test_sign",
        ],
    )


@needs_sandbox
@pytest.mark.parametrize(
    "escape",
    [
        "open({target!r}, 'w').write('x')",
        "open({home!r}, 'w').write('x')",
        "__import__('socket').create_connection(('1.1.1.1', 53), 3)",
        "__import__('socket').socket(1).connect('/var/run/mDNSResponder')",
        "__import__('subprocess').run(['/bin/launchctl', 'print', 'gui/' + str(__import__('os').getuid())], check=True)",
        "__import__('os').listdir({ssh!r})",
        "import os; os.remove(__file__); os.symlink({home!r}, __file__)",
        "open(__file__, 'a').write('# changed by the test run')",
    ],
    ids=[
        "write-into-the-worktree",
        "write-into-home",
        "network",
        "unix-socket",
        "launchctl",
        "read-credentials",
        "symlink-into-home-then-restore",
        "write-into-the-copy",
    ],
)
def test_a_mutant_cannot_write_outside_its_copy_or_reach_the_network(
    repo, tmp_path, escape
):
    """The sandbox is what makes the allowance safe: a mutant that reaches out fails, and leaves nothing behind."""
    target = repo / "escaped.txt"
    home_target = Path.home() / f".glassbox-mutate-probe-{tmp_path.name}"
    ssh = Path.home() / ".ssh"
    if "ssh" in escape and not ssh.is_dir():
        pytest.skip("no ~/.ssh here to be refused")
    line = escape.format(target=str(target), home=str(home_target), ssh=str(ssh))
    plan(
        repo,
        [
            {
                "id": "escape",
                "path": "calc.py",
                "old": "def sign(x):\n",
                "new": f"{line}\ndef sign(x):\n",
            }
        ],
    )
    r = run(repo)
    assert result(repo) == {"escape": "killed"}, r.stdout + r.stderr
    assert not target.exists()
    assert not home_target.exists()


@pytest.mark.skipif(SANDBOXED, reason="only where there is no sandbox")
def test_without_a_sandbox_no_mutant_runs(repo):
    plan(repo, [KILLED])
    r = run(repo)
    assert r.returncode == 2
    assert "sandbox" in r.stderr
    assert not (repo / ".mutants" / "result.json").exists()


@needs_sandbox
def test_a_mutant_path_through_a_committed_symlink_is_never_written(repo, tmp_path):
    """A directory symlink committed in the repository must not let the unconfined tool write outside the copy."""
    outside = tmp_path / "outside"
    outside.mkdir()
    victim = outside / "victim.py"
    victim.write_text("x = 1\n")
    (repo / "link").symlink_to(outside)
    subprocess.run([*GIT, "-C", str(repo), "add", "link"], check=True)
    subprocess.run([*GIT, "-C", str(repo), "commit", "-qm", "link"], check=True)
    plan(
        repo,
        [
            KILLED,
            {
                "id": "through-link",
                "path": "link/victim.py",
                "old": "x = 1",
                "new": "x = 2",
            },
        ],
    )
    r = run(repo)
    assert r.returncode == 2
    assert "path" in r.stderr
    assert victim.read_text() == "x = 1\n"
    assert not (repo / ".mutants" / "result.json").exists()


SUB_PYPROJECT = """[project]
name = "sub"
version = "0.0.0"
requires-python = ">=3.12"
dependencies = []

[dependency-groups]
dev = ["pytest"]

[tool.pytest.ini_options]
pythonpath = ["src"]
"""


@pytest.fixture
def project_repo(repo):
    """A repository holding its own uv project in sub/, with a module on the project's pythonpath."""
    sub = repo / "sub"
    (sub / "src").mkdir(parents=True)
    (sub / "tests").mkdir()
    (sub / "pyproject.toml").write_text(SUB_PYPROJECT)
    (sub / "src" / "calc.py").write_text(MODULE)
    (sub / "tests" / "test_calc.py").write_text(TESTS)
    subprocess.run(
        ["uv", "lock", "--quiet", "--project", str(sub)],
        env={**os.environ, "UV_PYTHON_PREFERENCE": "only-managed"},
        check=True,
    )
    subprocess.run([*GIT, "-C", str(repo), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(repo), "commit", "-qm", "sub"], check=True)
    return repo


SUB_KILLED = {**KILLED, "path": "sub/src/calc.py"}


@needs_sandbox
def test_the_project_profile_builds_the_named_project_and_runs_its_tests(project_repo):
    plan(
        project_repo,
        [SUB_KILLED, {**SURVIVES, "path": "sub/src/calc.py"}],
        tests=("sub/tests", "-q"),
        profile="project",
        project="sub",
    )
    r = run(project_repo)
    assert r.returncode == 1, r.stdout + r.stderr
    assert result(project_repo) == {"return-2": "killed", "ge-zero": "survived"}


def test_a_project_without_a_lock_is_refused(project_repo):
    (project_repo / "sub" / "uv.lock").unlink()
    subprocess.run(
        [*GIT, "-C", str(project_repo), "commit", "-qam", "no lock"], check=True
    )
    plan(
        project_repo,
        [SUB_KILLED],
        tests=("sub/tests",),
        profile="project",
        project="sub",
    )
    r = run(project_repo)
    assert r.returncode == 2
    assert "uv.lock" in r.stderr, r.stderr


def test_a_project_reached_through_a_symlink_is_refused(project_repo):
    (project_repo / "linked").symlink_to(project_repo / "sub")
    subprocess.run([*GIT, "-C", str(project_repo), "add", "linked"], check=True)
    subprocess.run([*GIT, "-C", str(project_repo), "commit", "-qm", "link"], check=True)
    plan(
        project_repo,
        [SUB_KILLED],
        tests=("sub/tests",),
        profile="project",
        project="linked",
    )
    r = run(project_repo)
    assert r.returncode == 2
    assert "project" in r.stderr, r.stderr


def test_a_missing_plan_is_refused(repo):
    r = run(repo)
    assert r.returncode == 2
    assert "plan.json" in r.stderr


@pytest.mark.parametrize("name", ["reviewer", "trust-reviewer", "code-reviewer"])
def test_reviewers_can_write_a_plan_and_are_told_to_use_the_tool(name):
    role = (ROOT / ".claude" / "agents" / f"{name}.md").read_text()
    front = role.split("---")[1]
    tools = next(line for line in front.splitlines() if line.startswith("tools:"))
    assert "Write" in tools.split(":", 1)[1].replace(" ", "").split(",")
    assert ".mutants/plan.json" in role
    assert (
        "UV_PYTHON_PREFERENCE=only-managed uv run --quiet org/tools/mutate.py" in role
    )


def test_the_exact_command_is_allowed_and_mutants_are_ignored():
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text())
    assert (
        "Bash(UV_PYTHON_PREFERENCE=only-managed uv run --quiet org/tools/mutate.py)"
        in settings["permissions"]["allow"]
    )
    ignored = subprocess.run(
        ["git", "-C", str(ROOT), "check-ignore", "-q", ".mutants/plan.json"],
        check=False,
    )
    assert ignored.returncode == 0
