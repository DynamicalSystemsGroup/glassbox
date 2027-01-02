"""The guard against shell writes to repository files, driven the way the hook runs it.

Each case feeds the PreToolUse JSON on stdin to .claude/hooks/shell_write_guard.py in a subprocess, with `cwd` set to
a throwaway git repository that holds a tracked file, an ignored folder and an untracked file, and reads the exit
status and stderr. The corpus is planted command strings: the slips seen in S0/WP23 (heredoc into a tracked file,
a scripted in-place edit), every write form the guard covers, and clean twins that write to /dev/null, to ignored or
outside paths, or only read.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
GUARD = ROOT / ".claude" / "hooks" / "shell_write_guard.py"
SETTINGS = ROOT / ".claude" / "settings.json"

MESSAGE = (
    "Files in a repository are written with the Edit and Write tools, never by the shell "
    "(AGENTS.md; org/PROTOCOL.md). Ignored paths, /dev/null and paths outside a repository may be written by the shell."
)


@pytest.fixture
def repo(tmp_path):
    """A git repository: src/a.py tracked, build/ ignored, notes.txt untracked, plus an outside folder."""
    r = tmp_path / "repo"
    (r / "src").mkdir(parents=True)
    (r / "build").mkdir()
    (r / "src" / "a.py").write_text("x = 1\n")
    (r / ".gitignore").write_text("build/\n*.log\n")
    (r / "notes.txt").write_text("n\n")
    env = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_SYSTEM": "/dev/null",
    }
    subprocess.run(["git", "init", "-q", str(r)], check=True, env=env)
    subprocess.run(
        ["git", "-C", str(r), "add", "src/a.py", ".gitignore"], check=True, env=env
    )
    (tmp_path / "outside").mkdir()
    return r


def run_guard(payload, cwd=None):
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        [sys.executable, str(GUARD)],
        input=text,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )


def bash(command, cwd):
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


# (id, command, the target the refusal must name, relative to the repository)
REFUSED = [
    # the S0/WP23 slips, by shape
    ("slip-heredoc-tracked", "cat > src/a.py <<'EOF'\nx = 2\nEOF", "src/a.py"),
    ("slip-sed-inplace", "sed -i '' 's/1/2/' src/a.py", "src/a.py"),
    ("slip-perl-inplace", "perl -pi -e 's/1/2/' src/a.py", "src/a.py"),
    # redirections
    ("redir-gt", "echo 1 > src/a.py", "src/a.py"),
    ("redir-append", "echo 1 >> src/a.py", "src/a.py"),
    ("redir-clobber", "echo 1 >| src/a.py", "src/a.py"),
    ("redir-amp", "make &> src/a.py", "src/a.py"),
    ("redir-amp-append", "make &>> src/a.py", "src/a.py"),
    ("redir-fd", "make 2> src/a.py", "src/a.py"),
    ("redir-no-space", "echo 1 >src/a.py", "src/a.py"),
    ("redir-new-file", "echo 1 > src/new.py", "src/new.py"),
    ("redir-untracked", "echo 1 >> notes.txt", "notes.txt"),
    ("redir-absolute", "echo 1 > {repo}/src/a.py", "src/a.py"),
    ("redir-after-cd", "cd src && echo 1 > a.py", "src/a.py"),
    ("redir-in-subshell", "(echo 1 > src/a.py)", "src/a.py"),
    ("redir-in-bash-c", "bash -c 'echo 1 > src/a.py'", "src/a.py"),
    ("redir-in-pipeline", "echo 1 | cat > src/a.py", "src/a.py"),
    # commands that write
    ("tee", "echo 1 | tee src/a.py", "src/a.py"),
    ("tee-append", "echo 1 | tee -a /dev/null src/a.py", "src/a.py"),
    ("sed-i-gnu", "sed -i 's/1/2/' src/a.py", "src/a.py"),
    ("sed-i-suffix", "sed -i.bak -e 's/1/2/' src/a.py", "src/a.py"),
    ("sed-in-place", "sed --in-place 's/1/2/' src/a.py", "src/a.py"),
    ("perl-i", "perl -i -pe 's/1/2/' src/a.py", "src/a.py"),
    ("cp-onto", "cp /dev/null src/a.py", "src/a.py"),
    ("cp-into-dir", "cp {outside}/x.py src", "src/x.py"),
    ("mv-onto", "mv {outside}/x.py src/a.py", "src/a.py"),
    ("dd-of", "dd if=/dev/zero of=src/a.py count=1", "src/a.py"),
    ("truncate", "truncate -s 0 src/a.py", "src/a.py"),
]

ALLOWED = [
    ("dev-null", "echo 1 > /dev/null"),
    ("fd-dup", "make 2>&1 | head"),
    ("fd-dup-stderr", "echo 1 >&2"),
    ("ignored-dir", "echo 1 > build/out.txt"),
    ("ignored-glob", "make > run.log"),
    ("outside", "echo 1 > {outside}/x.txt"),
    ("read-only", "cat src/a.py | grep x"),
    ("input-redir", "wc -l < src/a.py"),
    ("sed-no-i", "sed 's/1/2/' src/a.py"),
    ("sed-i-outside", "sed -i '' 's/1/2/' {outside}/x.txt"),
    ("tee-outside", "echo 1 | tee {outside}/x.txt"),
    ("cp-out", "cp src/a.py {outside}/"),
    ("heredoc-to-stdin", "cat <<'EOF'\n> src/a.py\nEOF"),
    ("quoted-gt", "echo '> src/a.py'"),
    ("comment", "ls # > src/a.py"),
    ("git-writes", "git commit -qm x"),
    ("uv-tool", "uv run org/tools/records.py check"),
]


def _fill(text, repo):
    return text.format(repo=repo, outside=repo.parent / "outside")


def test_corpus_is_big_enough():
    assert len(REFUSED) >= 25 and len(ALLOWED) >= 15


@pytest.mark.parametrize(
    ("case_id", "command", "target"), REFUSED, ids=[c[0] for c in REFUSED]
)
def test_refused(case_id, command, target, repo):
    (repo.parent / "outside" / "x.py").write_text("y\n")
    r = run_guard(bash(_fill(command, repo), repo))
    assert r.returncode == 2, (r.stdout, r.stderr)
    assert MESSAGE in r.stderr
    assert f"Refused target: {target}" in r.stderr


@pytest.mark.parametrize(("case_id", "command"), ALLOWED, ids=[c[0] for c in ALLOWED])
def test_allowed(case_id, command, repo):
    r = run_guard(bash(_fill(command, repo), repo))
    assert r.returncode == 0, (r.stdout, r.stderr)


def test_guard_never_writes(repo):
    before = (repo / "src" / "a.py").read_text()
    run_guard(bash("echo 1 > src/a.py", repo))
    assert (repo / "src" / "a.py").read_text() == before


def test_outside_any_repository_is_allowed(tmp_path):
    (tmp_path / "plain").mkdir()
    r = run_guard(bash("echo 1 > f.txt", tmp_path / "plain"))
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize(
    "payload",
    [
        {"tool_name": "Edit", "tool_input": {"file_path": "src/a.py"}},
        {"tool_name": "Write", "tool_input": {"file_path": "src/a.py", "content": "x"}},
    ],
)
def test_other_tools_are_ignored(payload, repo):
    assert run_guard({**payload, "cwd": str(repo)}).returncode == 0


@pytest.mark.parametrize(
    "text",
    [
        "",
        "not json",
        "[]",
        '{"tool_name": "Bash"}',
        '{"tool_name": "Bash", "tool_input": {"command": 7}}',
    ],
)
def test_malformed_input_fails_open(text):
    assert run_guard(text).returncode == 0


def test_missing_cwd_uses_process_cwd(repo):
    r = subprocess.run(
        [sys.executable, str(GUARD)],
        input=json.dumps(
            {"tool_name": "Bash", "tool_input": {"command": "echo 1 > src/a.py"}}
        ),
        cwd=repo,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r.returncode == 2, r.stderr


HOOK_COMMAND = (
    "UV_PYTHON_PREFERENCE=only-managed uv run --no-project --quiet python "
    '"$CLAUDE_PROJECT_DIR/.claude/hooks/shell_write_guard.py"'
)


def test_settings_wire_the_hook_after_the_python_guard():
    hooks = json.loads(SETTINGS.read_text())["hooks"]["PreToolUse"]
    bash_hooks = [
        h["command"]
        for entry in hooks
        if entry["matcher"] == "Bash"
        for h in entry["hooks"]
    ]
    assert bash_hooks[0].endswith('host_python_guard.py"')
    assert HOOK_COMMAND in bash_hooks


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not on PATH")
@pytest.mark.parametrize(
    ("command", "code"), [("echo 1 > src/a.py", 2), ("echo 1 > /dev/null", 0)]
)
def test_hook_command_as_configured_runs_through_uv(command, code, repo):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(ROOT)}
    r = subprocess.run(
        HOOK_COMMAND,
        shell=True,
        cwd=repo.parent,
        env=env,
        input=json.dumps(bash(command, repo)),
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert r.returncode == code, (r.stdout, r.stderr)
