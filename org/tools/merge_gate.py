"""The merge gate (S0/WP2b, R11; org/PROTOCOL.md section 12): the one way a unit branch enters `dev`.

    uv run org/tools/merge_gate.py [--wait SECONDS] [--remote origin] [--base dev] <branch>...

Run it from the PM's own worktree. In order: take the merge lock (`records_lock.py take`, waiting at most `--wait`
seconds), `git fetch <remote>`, detach on `<remote>/<base>`, `git merge --no-ff` each named branch, run the five checks
in CHECKS, and if all five are green push `HEAD:<base>`. The lock is released in every case, on normal exit, on an
exception, and on SIGTERM and SIGINT (the running check is stopped too), but only if the script still holds it.

A check is green when its process exits 0, and red when it exits anything else (pytest's 5 for "no tests", a usage
line, a program that cannot be run). The exit status alone decides: the output is never read for a verdict, only the
last lines of a red check are shown. The script runs git itself; the lock tool never runs `git merge`.

Just before the push the script checks, by its token, that the lock is still its own. A merge that outlasts the lock's
time to live can be reclaimed by another taker; then the script pushes nothing, says the lock was lost and exits 3 (it
does not release a lock that is not its own). The check and the push are two steps; no tool can make them one.

Exit statuses: 0 pushed (the new head is printed); 2 usage, configuration or git failure (an unknown branch, a dirty
tree, a lock tool error); 3 the lock is held by another (after `--wait`) or was lost before the push; 4 a merge
conflict (the merge is aborted); 5 a check was red (it is named, with its last lines); 6 the push was refused (fetch and
run again; never force); 143 or 130 stopped by SIGTERM or SIGINT.

`--checks-file FILE` exists for the tests only. It replaces CHECKS by a JSON list of `{"name": ..., "argv": [...]}`, so
that the tests need not run the real five. Nothing sets it by accident: it is an option, there is no environment
variable, and the real list is the module constant.

Not registered in records.py: this is a standalone tool.
"""

import argparse
import contextlib
import json
import os
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import records_lock

EXIT_OK, EXIT_USAGE, EXIT_HELD, EXIT_CONFLICT, EXIT_RED, EXIT_PUSH = 0, 2, 3, 4, 5, 6
LOCK_PY = Path(records_lock.__file__).resolve()
HOLDER_NAME = "merge-gate"
TAIL_LINES = 20

# The five checks, the only place they are written down (S0/WP2b-R11), so that two PMs cannot drift. Each runs as its
# own process, from the top of the worktree; its exit status alone decides.
CHECKS = [
    {"name": "ruff-check", "argv": ["uv", "run", "ruff", "check", "org/tools"]},
    {
        "name": "ruff-format",
        "argv": ["uv", "run", "ruff", "format", "--check", "org/tools"],
    },
    {
        "name": "pytest",
        "argv": [
            "env",
            "UV_PYTHON_PREFERENCE=only-managed",
            "uv",
            "run",
            "pytest",
            "org/tools/tests",
            "-q",
        ],
    },
    {
        "name": "scheduled-pytest",
        "argv": [
            "env",
            "-u",
            "UV_PYTHON_PREFERENCE",
            "uv",
            "run",
            "--no-project",
            "--managed-python",
            "--with",
            "pytest",
            "--with",
            "pyyaml",
            "--with",
            "jsonschema",
            "python",
            "-m",
            "pytest",
            "org/tools/scheduled/tests",
            "-q",
        ],
    },
    {"name": "records-check", "argv": ["uv", "run", "org/tools/records.py", "check"]},
]


class Stopped(BaseException):
    """A SIGTERM or SIGINT arrived; unwinds through the `finally` that releases the lock."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _on_signal(signum, _frame):
    raise Stopped(128 + signum)


def checks_for(path):
    """CHECKS, or the list in `path` (tests only)."""
    if path is None:
        return CHECKS
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    ok = isinstance(doc, list) and doc
    for c in doc if ok else []:
        ok = ok and isinstance(c, dict) and {"name", "argv"} <= set(c)
        ok = ok and isinstance(c["argv"], list) and c["argv"]
    if not ok:
        raise ValueError(f"{path}: not a non-empty list of {{name, argv}} objects")
    return doc


def say(text):
    print(f"merge-gate: {text}", file=sys.stderr, flush=True)


def git(top, *args):
    r = subprocess.run(
        ["git", *args], cwd=str(top), capture_output=True, text=True, check=False
    )
    return r.returncode, (r.stdout + r.stderr).strip()


def tail(text, n=TAIL_LINES):
    return "\n".join(text.splitlines()[-n:])


def run_check(top, check):
    """Run one check in its own process group; (exit status, last lines of its output). Never reads output for a verdict."""
    with tempfile.TemporaryFile() as out:
        try:
            proc = subprocess.Popen(
                check["argv"],
                cwd=str(top),
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        except OSError as e:
            return 127, f"cannot run {check['argv'][0]}: {e}"
        try:
            status = proc.wait()
        except BaseException:
            with contextlib.suppress(OSError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            raise
        out.seek(0)
        return status, tail(out.read().decode("utf-8", "replace"))


def lock_cli(top, *args):
    return subprocess.run(
        [sys.executable, str(LOCK_PY), *args],
        cwd=str(top),
        capture_output=True,
        text=True,
        check=False,
    )


def still_holds(common, token):
    seen = records_lock.look(Path(common) / records_lock.LOCK_NAME)
    return bool(seen and seen.rec and seen.rec.get("token") == token)


def gate(args, top, common, token):
    """Everything between take and release; returns the exit status."""
    remote, base = args.remote, args.base
    for step in (["fetch", remote], ["checkout", "--detach", f"{remote}/{base}"]):
        rc, out = git(top, *step)
        if rc:
            say(f"git {' '.join(step)} failed:\n{out}")
            return EXIT_USAGE
    for branch in args.branches:
        if git(top, "rev-parse", "-q", "--verify", f"{branch}^{{commit}}")[0]:
            say(f"no such branch: {branch}")
            return EXIT_USAGE
        rc, out = git(top, "merge", "--no-ff", "--no-edit", branch)
        if rc:
            if git(top, "rev-parse", "-q", "--verify", "MERGE_HEAD")[0] == 0:
                git(top, "merge", "--abort")
                say(f"merge conflict merging {branch}; the merge is aborted:\n{out}")
                return EXIT_CONFLICT
            say(f"git merge {branch} failed:\n{out}")
            return EXIT_USAGE
    for check in checks_for(args.checks_file):
        say(f"running {check['name']}: {' '.join(check['argv'])}")
        status, last = run_check(top, check)
        if status != 0:
            say(f"check {check['name']} was red (exit status {status}); last lines:")
            say(last or "(no output)")
            return EXIT_RED
    if not still_holds(common, token):
        say("the merge lock was lost (reclaimed by another taker); nothing is pushed")
        return EXIT_HELD
    rc, out = git(top, "push", remote, f"HEAD:{base}")
    if rc:
        say(f"git push {remote} HEAD:{base} failed (fetch and run again):\n{out}")
        return EXIT_PUSH
    print(git(top, "rev-parse", "HEAD")[1])
    return EXIT_OK


def build_parser():
    p = argparse.ArgumentParser(
        prog="merge_gate.py",
        description="Merge unit branches into <remote>/<base> under the merge lock (org/PROTOCOL.md section 12).",
    )
    p.add_argument("--wait", type=float, default=0.0, metavar="SECONDS")
    p.add_argument("--remote", default="origin")
    p.add_argument("--base", default="dev")
    p.add_argument(
        "--checks-file",
        default=None,
        help="for the tests only; see the module docstring",
    )
    p.add_argument("branches", nargs="+", metavar="branch")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.wait < 0:
        say("--wait must be 0 or more seconds")
        return EXIT_USAGE
    try:
        checks_for(args.checks_file)
        top, common = records_lock.locate(Path.cwd())
    except (ValueError, OSError, records_lock.ConfigError) as e:
        say(str(e))
        return EXIT_USAGE
    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGINT, _on_signal)
    token = None
    try:
        r = lock_cli(top, "take", "--as", HOLDER_NAME, "--wait", str(args.wait))
        if r.returncode != 0:
            sys.stderr.write(r.stderr)
            return EXIT_HELD if r.returncode == 3 else EXIT_USAGE
        token = json.loads(r.stdout)["token"]
        return gate(args, top, common, token)
    except Stopped as s:
        say("stopped by a signal")
        code = s.code
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        if token is not None and still_holds(common, token):
            rel = lock_cli(top, "release", "--token", token)
            if rel.returncode != 0:
                say(f"could not release the lock: {rel.stderr.strip()}")
    return code


if __name__ == "__main__":
    sys.exit(main())
