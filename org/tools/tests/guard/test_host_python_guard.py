"""S0/records (OD-30): the guard against the host's Python, driven the way the hook runs it.

Each case feeds the PreToolUse JSON on stdin to .claude/hooks/host_python_guard.py in a subprocess and reads the exit
status and stderr. The corpus is planted command strings: the breaches of day one, every command-word position, and
clean twins that differ only by having the python word as an argument, in quotes, in a heredoc body or behind uv.
"""

import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
GUARD = ROOT / ".claude" / "hooks" / "host_python_guard.py"
SETTINGS = ROOT / ".claude" / "settings.json"

MESSAGE = (
    "Python runs only through uv: use UV_PYTHON_PREFERENCE=only-managed uv run <command> "
    "(for a one-off script: uv run python - <<'EOF'); bare python, python3 and pip are refused here."
)


def run_guard(payload):
    """Run the guard once; payload is a dict (sent as JSON) or a str (sent as is)."""
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        [sys.executable, str(GUARD)],
        input=text,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )


def bash(command):
    return {"tool_name": "Bash", "tool_input": {"command": command}}


# (id, command, the word the refusal must name)
REFUSED = [
    # the breaches of day one, by name
    ("pm-version", "python3 --version", "python3"),
    ("pm-heredoc", "python3 - <<'EOF'\nprint(1)\nEOF", "python3"),
    ("pm-dash-c", "python3 -c 1", "python3"),
    ("pm-pipe-filter", "echo x | python3 -c 'import sys'", "python3"),
    ("pm-cd-and", "cd x && python3 y.py", "python3"),
    ("pm-assign-subst", "X=$(python3 -c 1)", "python3"),
    ("pm-usr-bin", "/usr/bin/python3 -c 1", "python3"),
    ("pm-env", "env python3 -c 1", "python3"),
    ("pm-pip-install", "pip install foo", "pip"),
    ("pm-minus-m-pip", "python3.12 -m pip install x", "python3.12"),
    ("pm-bash-c", 'bash -c "python3 -c 1"', "python3"),
    # the words
    ("word-python", "python -", "python"),
    ("word-python3", "python3 x.py", "python3"),
    ("word-python3-12", "python3.12 x.py", "python3.12"),
    ("word-python2-7", "python2.7 x.py", "python2.7"),
    ("word-pythonw", "pythonw x.py", "pythonw"),
    ("word-pip3", "pip3 list", "pip3"),
    ("word-pip3-12", "pip3.12 list", "pip3.12"),
    ("word-pipx", "pipx run ruff", "pipx"),
    ("word-ipython", "ipython", "ipython"),
    # host-path forms
    ("path-opt-homebrew", "/opt/homebrew/bin/python3.12 -c 1", "python3.12"),
    ("path-dot-slash", "./python x.py", "python"),
    ("path-tilde", "~/x/python3 y.py", "python3"),
    ("path-venv", ".venv/bin/python -m pytest", "python"),
    ("path-usr-local-pip", "/usr/local/bin/pip3 install x", "pip3"),
    # positions
    ("pos-and", "true && python3 x", "python3"),
    ("pos-or", "false || python3 x", "python3"),
    ("pos-semicolon", "echo a; python3 x", "python3"),
    ("pos-pipe", "cat f | python3 -c 'import sys'", "python3"),
    ("pos-background", "sleep 1 & python3 x", "python3"),
    ("pos-newline", "echo a\npython3 x", "python3"),
    ("pos-subshell", "(cd x; python3 y)", "python3"),
    ("pos-dollar-paren", "echo $(python3 -c 1)", "python3"),
    ("pos-backticks", "echo `python3 -c 1`", "python3"),
    ("pos-quoted-subst", 'echo "$(python3 -c 1)"', "python3"),
    ("pos-quoted-backticks", 'echo "`python3 -c 1`"', "python3"),
    ("pos-brace-group", "{ python3 x; }", "python3"),
    ("pos-if-then", "if true; then python3 x; fi", "python3"),
    ("pos-for-do", "for f in a b; do python3 $f; done", "python3"),
    ("pos-else", "if false; then echo a; else python3 x; fi", "python3"),
    ("pos-process-subst", "diff <(python3 x) y", "python3"),
    ("pos-after-heredoc", "cat <<'EOF'\nbody\nEOF\npython3 x", "python3"),
    ("pos-after-redirect", "> out python3 x", "python3"),
    ("pos-quoted-word", '"python3" -c 1', "python3"),
    # prefixes
    ("pre-assign", "FOO=1 python3 x", "python3"),
    ("pre-two-assign", "A=1 B=2 python3 x", "python3"),
    ("pre-sudo", "sudo python3 x", "python3"),
    ("pre-sudo-user", "sudo -u root python3 x", "python3"),
    ("pre-env-assign", "env FOO=1 python3 x", "python3"),
    ("pre-env-option", "env -i -u HOME python3 x", "python3"),
    ("pre-env-s", "env -S 'python3 -c 1'", "python3"),
    ("pre-command", "command python3 x", "python3"),
    ("pre-exec", "exec python3 x", "python3"),
    ("pre-nohup", "nohup python3 x &", "python3"),
    ("pre-time", "time python3 x", "python3"),
    ("pre-xargs", "ls | xargs python3", "python3"),
    ("pre-xargs-option", "ls | xargs -n 1 pip install", "pip"),
    ("pre-chain", "sudo env A=1 nohup time python3 x", "python3"),
    ("pre-find-exec", "find . -name x -exec python3 {} \\;", "python3"),
    # strings parsed as command lines
    ("str-sh-c", "sh -c 'python3 -c 1'", "python3"),
    ("str-zsh-c", "zsh -c 'echo a && python3 x'", "python3"),
    ("str-bash-lc", "bash -lc 'pip install x'", "pip"),
    ("str-nested", "bash -c \"sh -c 'python3 x'\"", "python3"),
    ("str-sudo-bash", "sudo bash -c 'python3 x'", "python3"),
    ("str-eval", "eval 'python3 -c 1'", "python3"),
]

ALLOWED = [
    # uv in every form
    ("uv-run-python", "uv run python -c 1"),
    ("uv-run-python-heredoc", "uv run python - <<'EOF'\nprint(1)\nEOF"),
    ("uv-run-pytest", "uv run pytest -q"),
    ("uv-run-script", "uv run --script x.py"),
    ("uv-pip", "uv pip install x"),
    ("uv-python", "uv python list"),
    ("uvx", "uvx ruff check"),
    (
        "uv-preference",
        "UV_PYTHON_PREFERENCE=only-managed uv run pytest org/tools/tests -q",
    ),
    (
        "uv-preference-heredoc",
        "UV_PYTHON_PREFERENCE=only-managed uv run python - <<'EOF'\nx = 1\nEOF",
    ),
    ("uv-in-pipe", "echo x | uv run python -c 'import sys'"),
    ("uv-after-and", "cd x && uv run ruff check ."),
    # the python word as an argument
    ("arg-grep", "grep python3 file"),
    ("arg-echo", "echo python3"),
    ("arg-ls", "ls python3.txt"),
    ("arg-git-grep", "git log --grep=pip"),
    ("arg-which", "which python3"),
    ("arg-command-v", "command -v python3"),
    ("arg-cat", "cat python3.md pip.txt"),
    ("arg-for-list", "for x in python3 pip; do echo $x; done"),
    ("arg-uv-pip-name", "uv add pip"),
    ("arg-agent-name", "git add .claude/agents/python-developer.md"),
    # in quotes
    ("quote-commit-double", 'git commit -m "fix python3 call"'),
    ("quote-commit-single", "git commit -m 'no python3 here'"),
    ("quote-command-line", "echo 'python3 -c 1'"),
    ("quote-pipe-inside", 'echo "a | python3 b"'),
    ("quote-semicolon-inside", "echo 'a; pip install x'"),
    ("quote-double-with-and", 'echo "x && python3 y"'),
    ("quote-whole-command-string", "'python3 -c 1'"),
    # heredoc bodies and comments
    ("heredoc-cat", "cat <<'EOF'\nuse python3 here\npip install x\nEOF"),
    ("heredoc-body-command-like", "cat <<EOF\npython3 -c 1\nEOF"),
    ("heredoc-dash", "cat <<-EOF\n\tpython3 x\n\tEOF"),
    ("heredoc-then-uv", "cat <<'EOF'\npython3 x\nEOF\nuv run pytest"),
    ("heredoc-git-commit", "git commit -F - <<'EOF'\nS0: no python3 in the build\nEOF"),
    ("comment-line", "# python3 would go here\nls"),
    ("comment-trailing", "ls # python3 x"),
    ("here-string", "cat <<< python3"),
    # words that only look like it
    ("like-pytest", "pytest -q"),
    ("like-pipeline", "pipeline run"),
    ("like-pipefail", "set -o pipefail; ls"),
    ("like-pipefail-opt", "bash -o pipefail -c 'ls'"),
    ("like-hyphen-name", "python-developer"),
    ("like-pythonpath", "PYTHONPATH=x ls"),
    ("like-python-config", "python3-config --help"),
    ("like-pip-prefix", "pipenv --version"),
    ("like-pipx-suffix", "pipxx run"),
    ("like-ipython-word", "echo ipython"),
    ("like-pyenv", "pyenv versions"),
    # ordinary commands
    ("plain-git-status", "git status --short"),
    ("plain-ls-pipe", "ls | wc -l"),
    ("plain-subst", "echo $(date)"),
    ("plain-backticks", "echo `date`"),
    ("plain-bash-c", "bash -c 'ls'"),
    ("plain-sh-script", "sh build/rebuild.sh"),
    ("plain-redirect", "ls > out.txt 2>&1"),
    ("plain-find-exec", "find . -name x -exec ls {} \\;"),
    ("plain-xargs", "ls | xargs wc -l"),
    ("plain-env", "env FOO=1 ls"),
    ("plain-sudo", "sudo -u root ls"),
    ("plain-for", "for f in a b; do echo $f; done"),
    ("plain-unbalanced-quote", "echo 'unterminated"),
    ("plain-empty-quotes", "echo '' \"\""),
    ("plain-subst-then-word", "echo $(date) python3"),
    ("plain-case", "case x in x) echo a ;; esac"),
]


def test_corpus_is_big_enough():
    assert len(REFUSED) >= 40
    assert len(ALLOWED) >= 40
    ids = [c[0] for c in REFUSED] + [c[0] for c in ALLOWED]
    assert len(ids) == len(set(ids)), "case ids are unique"


@pytest.mark.parametrize(
    ("case_id", "command", "word"), REFUSED, ids=[c[0] for c in REFUSED]
)
def test_refused(case_id, command, word):
    r = run_guard(bash(command))
    assert r.returncode == 2, (command, r.stdout, r.stderr)
    assert MESSAGE in r.stderr
    assert f"Refused word: {word}\n" in r.stderr
    assert "In this part of the command: " in r.stderr


@pytest.mark.parametrize(("case_id", "command"), ALLOWED, ids=[c[0] for c in ALLOWED])
def test_allowed(case_id, command):
    r = run_guard(bash(command))
    assert r.returncode == 0, (command, r.stdout, r.stderr)
    assert r.stderr == ""


def test_refusal_names_the_part_of_the_command():
    r = run_guard(bash("cd x && python3 y.py --flag && echo done"))
    assert r.returncode == 2
    assert "In this part of the command: python3 y.py --flag" in r.stderr


def test_refusal_message_text_is_exact():
    r = run_guard(bash("pip install foo"))
    assert r.returncode == 2
    assert r.stderr.startswith(MESSAGE + "\n")


@pytest.mark.parametrize(
    "payload",
    [
        {
            "tool_name": "Edit",
            "tool_input": {"file_path": "x.py", "new_string": "python3 -c 1"},
        },
        {
            "tool_name": "Write",
            "tool_input": {"file_path": "x.sh", "content": "python3 x"},
        },
        {"tool_name": "Read", "tool_input": {"command": "python3 x"}},
        {"tool_name": "Grep", "tool_input": {"pattern": "python3"}},
    ],
    ids=["edit", "write", "read-with-command-field", "grep"],
)
def test_other_tools_are_ignored(payload):
    r = run_guard(payload)
    assert (r.returncode, r.stderr) == (0, "")


@pytest.mark.parametrize(
    "text",
    [
        "",
        "not json",
        "{",
        "[]",
        "null",
        '"python3 -c 1"',
        '{"tool_name": "Bash"}',
        '{"tool_name": "Bash", "tool_input": null}',
        '{"tool_name": "Bash", "tool_input": {"command": 7}}',
        '{"tool_name": "Bash", "tool_input": {"command": null}}',
    ],
    ids=[
        "empty",
        "text",
        "brace",
        "list",
        "null",
        "string",
        "no-input",
        "null-input",
        "int-command",
        "null-command",
    ],
)
def test_malformed_input_fails_open(text):
    r = run_guard(text)
    assert r.returncode == 0, (text, r.stderr)


def test_empty_command_is_allowed():
    assert run_guard(bash("")).returncode == 0
    assert run_guard(bash("   \n  ")).returncode == 0


def test_deep_nesting_does_not_crash_or_block():
    command = "echo " + "$(" * 300 + "date" + ")" * 300
    assert run_guard(bash(command)).returncode == 0


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not on PATH")
@pytest.mark.parametrize(
    ("command", "code"), [("python3 -c 1", 2), ("uv run python -c 1", 0)]
)
def test_hook_command_as_configured_runs_through_uv(command, code, tmp_path):
    """The invocation in settings.json, from another cwd, with CLAUDE_PROJECT_DIR set, JSON on stdin."""
    import os

    hook = json.loads(SETTINGS.read_text())["hooks"]["PreToolUse"][0]["hooks"][0][
        "command"
    ]
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(ROOT)}
    r = subprocess.run(
        hook,
        shell=True,
        cwd=tmp_path,
        env=env,
        input=json.dumps(bash(command)),
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert r.returncode == code, (r.stdout, r.stderr)
    if code == 2:
        assert MESSAGE in r.stderr


HOOK_COMMAND = (
    "UV_PYTHON_PREFERENCE=only-managed uv run --no-project --quiet python "
    '"$CLAUDE_PROJECT_DIR/.claude/hooks/host_python_guard.py"'
)


# Command words (or word runs) that run code. A wildcard Bash entry is refused when its words before the first `*`
# and one of these runs are prefixes of one another: `uv *` and `uv run *` and `uv run x *` all reach `uv run`.
RUNNER_WORDS = [
    "python",
    "bash",
    "sh",
    "zsh",
    "fish",
    "dash",
    "ksh",
    "csh",
    "tcsh",
    "eval",
    "exec",
    "ssh",
    "node",
    "bun",
    "bunx",
    "deno",
    "ruby",
    "perl",
    "php",
    "lua",
    "npx",
    "uvx",
    "pip",
    "pip3",
    "pipx",
    "make",
    "just",
    "sudo",
    "doas",
    "su",
    "env",
    "xargs",
    "nohup",
    "timeout",
    "nice",
    "time",
    "command",
    "builtin",
    "source",
    ".",
    "tsx",
    "ts-node",
    "java",
    "dotnet",
    "mvn",
    "gradle",
    "rake",
    "irb",
    "Rscript",
    "julia",
    "lake",
    "lean",
    "awk",
    "gawk",
    "osascript",
    "scp",
    "rsync",
]
RUNNERS = [
    *([w] for w in RUNNER_WORDS),
    ["uv", "run"],
    ["uv", "tool"],
    ["uv", "pip"],
    ["poetry", "run"],
    ["pdm", "run"],
    ["hatch", "run"],
    ["npm", "run"],
    ["npm", "exec"],
    ["npm", "x"],
    ["yarn", "run"],
    ["yarn", "dlx"],
    ["yarn", "exec"],
    ["pnpm", "run"],
    ["pnpm", "exec"],
    ["pnpm", "dlx"],
    ["bun", "run"],
    ["bun", "x"],
    ["cargo", "run"],
    ["go", "run"],
    ["gh", "api"],
    ["docker", "run"],
    ["docker", "exec"],
    ["kubectl", "exec"],
    ["kubectl", "run"],
]
# Only these tools may be named bare (without parentheses): they are read-only.
BARE_TOOLS_OK = {"Read", "Glob", "Grep", "LS"}
ENV_ASSIGNMENT = re.compile(r"\w+=.*", re.DOTALL)
# Variables that change what a command runs: refused as a leading assignment on a wildcard entry.
REDIRECTING_ENV = re.compile(
    r"PATH|LD_.*|DYLD_.*|PYTHON.*|GIT_.*|BASH_ENV|ENV|IFS|SHELL|PAGER|EDITOR|VISUAL"
    r"|NODE_OPTIONS|PERL5OPT|RUBYOPT|UV_.*"
)
# git flags that write a file or run a program, refused anywhere in a git wildcard.
GIT_BAD_FLAGS = (
    "--output",
    "--ext-diff",
    "--textconv",
    "--exec",
    "--upload-pack",
    "--receive-pack",
    "--open-files-in-pager",
)
# The git subcommands a wildcard may cover: they read and never reach out. Anything else (branch, remote, tag,
# stash, config, push, fetch, ...) can write or reach out and is allowed only as an exact entry.
GIT_READ_ONLY = {
    "log",
    "diff",
    "show",
    "status",
    "blame",
    "ls-files",
    "rev-parse",
    "describe",
}
SHELL_METACHARACTERS = (";", "&", "|", "<", ">", "`", "$(", "\n")


def _command_word(token: str) -> str:
    """`/usr/bin/python3.12` -> `python`; other words are returned by basename."""
    base = token.rsplit("/", 1)[-1]
    match = re.fullmatch(r"(python|pypy)[0-9.]*", base)
    return match.group(1) if match else base


def _bad_bash_pattern(inner: str) -> bool:
    pattern = inner.strip()
    if pattern.endswith(":*"):  # legacy prefix form: `git log:*`
        pattern = pattern[:-2] + " *"
    if "*" not in pattern:
        return (
            pattern == ""
        )  # an exact command is fine; an empty one is a bare wildcard
    if any(m in pattern for m in SHELL_METACHARACTERS):
        return True
    try:
        tokens = shlex.split(pattern)  # a quoted value is one token
    except ValueError:
        return True  # unbalanced quotes: refuse rather than guess
    while tokens and ENV_ASSIGNMENT.fullmatch(tokens[0]):
        if REDIRECTING_ENV.fullmatch(tokens[0].split("=", 1)[0]):
            return True  # `PATH=x ls *`, `GIT_PAGER=sh git log *`: the variable changes what runs
        tokens.pop(0)  # `FOO=1 python *` is `python *`
    words = []
    for token in tokens:
        if "*" in token:
            break
        words.append(token)
    if not words:
        return True  # `*`, `* --version`: the command word itself is open
    words[0] = _command_word(words[0])
    for runner in RUNNERS:
        n = min(len(words), len(runner))
        if words[:n] == runner[:n]:
            return True
    if words[0] == "git":
        return _bad_git_wildcard(tokens, words)
    return False


def _bad_git_wildcard(tokens: list[str], words: list[str]) -> bool:
    """A git wildcard is admitted only over a named read-only subcommand, with no `-c` or `--config-env` anywhere."""
    if any(t.startswith(GIT_BAD_FLAGS) for t in tokens):
        return True  # flags that write a file or run a program, wherever they stand
    rest = words[1:]
    i = 0
    while i < len(rest) and rest[i].startswith("-"):
        if rest[i].startswith(("-c", "--config-env", "--exec-path")):
            return True  # git-level `-c core.pager=x log` runs what the config says
        # `-C <path>` takes a value; other leading options stand alone
        i += 2 if rest[i] == "-C" else 1
    if i >= len(rest):
        return True  # no subcommand before the wildcard: `git *`, `git -C * log *`
    return rest[i] not in GIT_READ_ONLY


def bad_allow_entries(allow: list[str]) -> list[str]:
    """The entries of a permissions.allow list that widen more than a read-only allowlist may."""
    bad = []
    for entry in allow:
        if not isinstance(entry, str) or not _allow_entry_ok(entry):
            bad.append(entry)
    return bad


def _allow_entry_ok(entry: str) -> bool:
    entry = entry.strip()
    if entry == "*" or entry == "":
        return False
    if entry.startswith("mcp__"):
        parts = entry.split("__")
        return len(parts) >= 3 and parts[2] != "" and "*" not in entry
    match = re.fullmatch(r"([A-Za-z_]+)(?:\((.*)\))?", entry, re.DOTALL)
    if match is None:
        return False
    tool, inner = match.groups()
    if inner is None:
        return tool in BARE_TOOLS_OK
    if inner.strip() in ("", "*", "**"):
        return False  # `Tool(*)` is the whole tool
    if tool == "Bash":
        return not _bad_bash_pattern(inner)
    return True


def permission_problems(permissions: object) -> list[str]:
    """Why a `permissions` value is refused (none, or `None`, is fine): only `allow`, and a safe one."""
    if permissions is None:
        return []
    if not isinstance(permissions, dict):
        return ["permissions is not an object"]
    problems = [
        f"permissions key {k!r} is not allowed" for k in permissions if k != "allow"
    ]
    if "allow" in permissions:
        allow = permissions["allow"]
        if not isinstance(allow, list):
            problems.append("permissions.allow is not a list")
        else:
            problems += [f"unsafe allow entry {e!r}" for e in bad_allow_entries(allow)]
    return problems


def test_settings_json_hook_entry_is_present_and_unchanged():
    """OD-30: exactly two PreToolUse entries, matcher Bash, one command hook each, byte for byte: this guard first,
    then the shell-write guard (chief engineer's decision, 2027-01-01)."""
    data = json.loads(SETTINGS.read_text())
    assert list(data["hooks"]) == ["PreToolUse"]
    entries = data["hooks"]["PreToolUse"]
    assert len(entries) == 2
    expected = [
        HOOK_COMMAND,
        HOOK_COMMAND.replace("host_python_guard.py", "shell_write_guard.py"),
    ]
    for entry, command in zip(entries, expected, strict=True):
        assert entry["matcher"] == "Bash"
        assert len(entry["hooks"]) == 1
        hook = entry["hooks"][0]
        assert hook["type"] == "command"
        assert hook["command"] == command


def test_settings_json_permissions_widen_nothing_but_a_safe_allowlist():
    """No `permissions` key passes; one that is present holds only `allow`, with no code runner or bare wildcard."""
    data = json.loads(SETTINGS.read_text())
    assert permission_problems(data.get("permissions")) == []


BAD_ALLOW = [
    "Bash(python3 *)",
    "Bash(python *)",
    "Bash(python3:*)",
    "Bash(/usr/bin/python3.12 *)",
    "Bash(bash *)",
    "Bash(sh *)",
    "Bash(zsh *)",
    "Bash(eval *)",
    "Bash(exec *)",
    "Bash(ssh *)",
    "Bash(node *)",
    "Bash(bun *)",
    "Bash(uv run *)",
    "Bash(uv *)",
    "Bash(uvx *)",
    "Bash(npx *)",
    "Bash(bunx *)",
    "Bash(pipx run *)",
    "Bash(npm run *)",
    "Bash(yarn run *)",
    "Bash(pnpm run *)",
    "Bash(bun run *)",
    "Bash(make *)",
    "Bash(just *)",
    "Bash(cargo run *)",
    "Bash(go run *)",
    "Bash(gh api *)",
    "Bash(docker run *)",
    "Bash(docker exec *)",
    "Bash(kubectl exec *)",
    "Bash(sudo *)",
    "Bash(env *)",
    "Bash(xargs *)",
    "Bash(* --version)",
    "Bash(git log *; python3 x)",
    "Bash(git log * && rm x)",
    "Bash",
    "Bash(*)",
    "Bash()",
    "*",
    "Edit",
    "Read(*)",
    "mcp__slack__*",
    "mcp__slack",
    # a leading env assignment hides the runner
    "Bash(PYTHONPATH=x python *)",
    "Bash(FOO=1 uv run *)",
    "Bash(A=1 B=2 bash *)",
    "Bash(FOO=1 *)",
    "Bash(FOO=1 BAR=2 git push *)",
    # a git wildcard that can write or reach out
    "Bash(git *)",
    "Bash(git:*)",
    "Bash(git push *)",
    "Bash(git commit *)",
    "Bash(git add *)",
    "Bash(git checkout *)",
    "Bash(git reset *)",
    "Bash(git rebase *)",
    "Bash(git merge *)",
    "Bash(git config *)",
    "Bash(git -c * log *)",
    "Bash(git -c core.pager=x log *)",
    "Bash(git -C x -c a=b log *)",
    "Bash(git fetch *)",
    "Bash(git pull *)",
    "Bash(git clone *)",
    "Bash(git branch *)",
    "Bash(git remote *)",
    "Bash(git stash *)",
    "Bash(git tag *)",
    "Bash(git -C * log *)",
    "Bash(/usr/bin/git push *)",
    # a quoted env value is one token
    'Bash(A="x y" python *)',
    "Bash(A='x y' uv run *)",
    'Bash(A="x y" B=2 bash *)',
    'Bash(A="x y *)',  # unbalanced quote: refused, not guessed at
    # env names that redirect execution
    "Bash(GIT_EXTERNAL_DIFF=sh git diff *)",
    "Bash(GIT_PAGER=sh git log *)",
    "Bash(LD_PRELOAD=x ls *)",
    "Bash(DYLD_INSERT_LIBRARIES=x ls *)",
    "Bash(PATH=x ls *)",
    "Bash(PYTHONPATH=x ls *)",
    "Bash(PYTHONSTARTUP=x ls *)",
    "Bash(BASH_ENV=x ls *)",
    "Bash(ENV=x ls *)",
    "Bash(IFS=x ls *)",
    "Bash(SHELL=x ls *)",
    "Bash(PAGER=sh ls *)",
    "Bash(EDITOR=sh ls *)",
    "Bash(VISUAL=sh ls *)",
    "Bash(NODE_OPTIONS=x ls *)",
    "Bash(PERL5OPT=x ls *)",
    "Bash(RUBYOPT=x ls *)",
    "Bash(UV_PYTHON=x ls *)",
    "Bash(FOO=1 PATH=x git log *)",
    # git read-only subcommands with flags that write or run a program
    "Bash(git diff --output=/tmp/x *)",
    "Bash(git log --output=x *)",
    "Bash(git show --output=x *)",
    "Bash(git diff --ext-diff *)",
    "Bash(git log --ext-diff *)",
    "Bash(git diff --textconv *)",
    "Bash(git log --exec=x *)",
    "Bash(git log --upload-pack=x *)",
    "Bash(git log --receive-pack=x *)",
    "Bash(git log --open-files-in-pager *)",
    "Bash(git log * --output=x)",
]

CLEAN_ALLOW = [
    'Bash(A="x y" git log *)',
    "Bash(A='x y' rg *)",
    "Bash(FOO=1 PAGERISH=2 git log *)",
    "Bash(git log -c *)",
    "Bash(git show -c *)",
    "Bash(git status -c *)",
    "Bash(git diff --no-index *)",
    "Bash(git log --stat *)",
    "Bash(FOO=1 git log *)",
    "Bash(A=1 B=2 rg *)",
    "Bash(git log *)",
    "Bash(git diff *)",
    "Bash(git show *)",
    "Bash(git status *)",
    "Bash(git blame *)",
    "Bash(git ls-files *)",
    "Bash(git rev-parse *)",
    "Bash(git describe *)",
    "Bash(git log:*)",
    "Bash(git -C docs log *)",
    "Bash(git branch --show-current)",
    "Bash(git remote -v)",
    "Bash(git push)",
    "Bash(FOO=1 python3 x.py)",
    "Bash(git status)",
    "Bash(rg *)",
    "Bash(ls *)",
    "Bash(bun run typecheck)",
    "Bash(git log)",
    "Bash(uv run pytest -q)",
    "Bash(gh pr view *)",
    "Bash(docker ps *)",
    "Bash(makefile-lint *)",
    "Read",
    "Read(docs/**)",
    "WebFetch(domain:example.org)",
    "mcp__slack__slack_read_thread",
]


@pytest.mark.parametrize("entry", BAD_ALLOW)
def test_bad_allow_entry_is_refused(entry):
    assert bad_allow_entries([entry]) == [entry]


@pytest.mark.parametrize("entry", CLEAN_ALLOW)
def test_clean_allow_entry_is_admitted(entry):
    assert bad_allow_entries([entry]) == []


def test_bad_entries_are_named_among_clean_ones():
    mixed = ["Bash(git log *)", "Bash(npx *)", "Bash(rg *)", "mcp__x__*"]
    assert bad_allow_entries(mixed) == ["Bash(npx *)", "mcp__x__*"]


@pytest.mark.parametrize(
    "permissions",
    [
        None,
        {},
        {"allow": []},
        {"allow": CLEAN_ALLOW},
    ],
)
def test_clean_permissions_pass(permissions):
    assert permission_problems(permissions) == []


@pytest.mark.parametrize(
    "permissions",
    [
        {"allow": ["Bash(git log *)"], "deny": ["Bash(rm *)"]},
        {"allow": ["Bash(git log *)"], "ask": ["Bash(git push *)"]},
        {"defaultMode": "bypassPermissions"},
        {"allow": [], "defaultMode": "acceptEdits"},
        {"allow": [], "additionalDirectories": ["/"]},
        {"allow": ["Bash(bash *)"]},
        {"allow": "Bash(git log *)"},
        {"allow": [1]},
        ["Bash(git log *)"],
    ],
)
def test_bad_permissions_are_refused(permissions):
    assert permission_problems(permissions) != []
