"""The merge gate (S0/WP2b, R11; org/PROTOCOL.md section 12): the one way a unit branch enters `dev`.

    uv run org/tools/merge_gate.py --message "<S>/WPn-Uk: <summary>" [--wait SECONDS] [--remote origin] [--base dev] <branch>...

Run it from the PM's own worktree. In order: refuse a bad command line (before any lock), take the merge lock
(`records_lock.py take`, waiting at most `--wait` seconds), `git fetch <remote>`, detach on `<remote>/<base>`, require a
clean tree, `git merge --no-ff -m <message>` each named branch, require a clean tree again, run the five checks in
CHECKS, and if all five are green push the merged commit to `<base>`. The lock is released in every case, on normal exit,
on an exception, and on SIGTERM and SIGINT (the running check is stopped too), but only if the script still holds it.

`--message` (`-m`) is required and is never defaulted: it is the merge commit subject, `S<n>/WP<id>-U<k>: <summary>` for a
unit, `S<n>/WP<id>: <summary>` for a package or `S<n>/records: <summary>` for a records merge, checked against MESSAGE_RE (the one place the form is written). With
several branches the same message is used for each merge. A missing or malformed message exits 2 before the lock is taken.

A branch is a LOCAL branch name only: it is resolved as `refs/heads/<name>`, so a tag, a sha, `HEAD` or a remote ref
(`origin/x`) is refused (exit 2). `--base main` is refused (exit 2): merges to main are the chief engineer's.

The tree must be clean (`git status --porcelain`: untracked files count, ignored ones do not) after the detach and again
after the merges, else exit 2 "dirty tree" and nothing is checked: a check must not pass on content that is never pushed.
The merged HEAD is recorded; after each check HEAD must be unchanged and the tree still clean, else exit 5 naming the
check, and nothing is pushed. What is pushed is that recorded commit.

A check is green when its process exits 0, and red when it exits anything else (pytest's 5 for "no tests", a usage
line, a program that cannot be run). The exit status alone decides: the output is never read for a verdict, only the
last lines of a red check are shown. The script runs git itself; the lock tool never runs `git merge`.

Just before the push the script checks, by its token, that the lock is still its own. A merge that outlasts the lock's
time to live can be reclaimed by another taker; then the script pushes nothing, says the lock was lost and exits 3 (it
does not release a lock that is not its own). The check and the push are two steps; no tool can make them one.

The signal window. Between `take` creating the lock and this script reading its token there is a gap in which a signal,
or a take output that cannot be parsed, leaves no token. The script then reads the lock and releases it only if its
holder name, pid and host are this process's own; it never releases anyone else's lock. If the recorded pid is not this
process's (the lock tool records the nearest long-lived ancestor), the lock stays until its time to live ends.

Exit statuses: 0 pushed (the merged head is printed); 2 usage, configuration or git failure (a bad or missing message,
`--base main`, an unknown branch, a dirty tree, an unreadable take, a lock tool error); 3 the lock is held by another
(after `--wait`) or was lost before the push; 4 a merge conflict (the merge is aborted); 5 a check was red, or changed
HEAD or the tree (it is named, with its last lines); 6 the push was refused (fetch and run again; never force); 143 or 130
stopped by SIGTERM or SIGINT.

`--checks-file FILE` exists for the tests only. It replaces CHECKS by a JSON list of `{"name": ..., "argv": [...]}`, so
that the tests need not run the real five, and it prints a loud `TEST MODE` line on stderr. Nothing sets it by accident:
it is an option, there is no environment variable, and the real list is the module constant.

Not registered in records.py: this is a standalone tool.
"""

import argparse
import contextlib
import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import records_lock

EXIT_OK, EXIT_USAGE, EXIT_HELD, EXIT_CONFLICT, EXIT_RED, EXIT_PUSH = 0, 2, 3, 4, 5, 6
LOCK_PY = Path(records_lock.__file__).resolve()
HOLDER_NAME = "merge-gate"
# The merge commit subject, three forms: a unit "S<n>/WP<id>-U<k>: <summary>", a package "S<n>/WP<id>: <summary>", or a records merge "S<n>/records: <summary>" (PROTOCOL 12).
MESSAGE_RE = re.compile(r"^(S\d+/WP\w+(-U\d+)?|S\d+/records): \S")
MESSAGE_FORM = "S<n>/WP<id>-U<k>: <summary> (a unit), S<n>/WP<id>: <summary> (a package), or S<n>/records: <summary>"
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


def dirty(top):
    """The porcelain status (untracked files included, ignored ones not); empty when the tree is clean."""
    rc, out = git(top, "status", "--porcelain")
    return out if rc == 0 else f"git status failed: {out}"


def gate(args, top, common, token):
    """Everything between take and release; returns the exit status."""
    remote, base = args.remote, args.base
    for step in (["fetch", remote], ["checkout", "--detach", f"{remote}/{base}"]):
        rc, out = git(top, *step)
        if rc:
            say(f"git {' '.join(step)} failed:\n{out}")
            return EXIT_USAGE
    if (state := dirty(top)) != "":
        say(f"dirty tree, nothing was merged or checked; clean it first:\n{state}")
        return EXIT_USAGE
    for branch in args.branches:
        ref = f"refs/heads/{branch}"
        if git(top, "rev-parse", "-q", "--verify", f"{ref}^{{commit}}")[0]:
            say(f"no such local branch: {branch}")
            return EXIT_USAGE
        rc, out = git(top, "merge", "--no-ff", "-m", args.message, ref)
        if rc:
            if git(top, "rev-parse", "-q", "--verify", "MERGE_HEAD")[0] == 0:
                git(top, "merge", "--abort")
                say(f"merge conflict merging {branch}; the merge is aborted:\n{out}")
                return EXIT_CONFLICT
            say(f"git merge {branch} failed:\n{out}")
            return EXIT_USAGE
    merged = git(top, "rev-parse", "HEAD")[1]
    if (state := dirty(top)) != "":
        say(f"dirty tree after the merges, nothing was checked:\n{state}")
        return EXIT_USAGE
    for check in checks_for(args.checks_file):
        say(f"running {check['name']}: {' '.join(check['argv'])}")
        status, last = run_check(top, check)
        if status != 0:
            say(f"check {check['name']} was red (exit status {status}); last lines:")
            say(last or "(no output)")
            return EXIT_RED
        if git(top, "rev-parse", "HEAD")[1] != merged:
            say(
                f"check {check['name']} moved HEAD off the merged commit {merged}; nothing is pushed"
            )
            return EXIT_RED
        if (state := dirty(top)) != "":
            say(f"check {check['name']} left a dirty tree; nothing is pushed:\n{state}")
            return EXIT_RED
    if not still_holds(common, token):
        say("the merge lock was lost (reclaimed by another taker); nothing is pushed")
        return EXIT_HELD
    rc, out = git(top, "push", remote, f"{merged}:refs/heads/{base}")
    if rc:
        say(f"git push {remote} {merged}:{base} failed (fetch and run again):\n{out}")
        return EXIT_PUSH
    print(merged)
    return EXIT_OK


def build_parser():
    p = argparse.ArgumentParser(
        prog="merge_gate.py",
        description="Merge unit branches into <remote>/<base> under the merge lock (org/PROTOCOL.md section 12).",
    )
    p.add_argument("--wait", type=float, default=0.0, metavar="SECONDS")
    p.add_argument("--remote", default="origin")
    p.add_argument(
        "--base", default="dev", help="never main: only the chief engineer merges there"
    )
    p.add_argument(
        "-m",
        "--message",
        required=True,
        help="the merge commit subject, used for each merge; form S<n>/WP<id>-U<k>: <summary> (a unit), S<n>/WP<id>: <summary> (a package) "
        "or S<n>/records: <summary>",
    )
    p.add_argument(
        "--checks-file",
        default=None,
        help="for the tests only; see the module docstring",
    )
    p.add_argument("branches", nargs="+", metavar="branch")
    return p


def own_lock_token(common):
    """The token of the lock if this very process took it (same holder name, pid and host), else None. Used only when
    `take` returned and the token could not be read; it never matches another holder's lock."""
    try:
        seen = records_lock.look(Path(common) / records_lock.LOCK_NAME)
    except OSError:
        return None
    rec = seen.rec if seen else None
    if (
        rec
        and rec.get("holder") == HOLDER_NAME
        and rec.get("pid") == os.getpid()
        and rec.get("host") == socket.gethostname()
    ):
        return rec.get("token")
    return None


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.wait < 0:
        say("--wait must be 0 or more seconds")
        return EXIT_USAGE
    if not MESSAGE_RE.match(args.message):
        say(
            f"--message {args.message!r} does not match {MESSAGE_RE.pattern}: {MESSAGE_FORM}"
        )
        return EXIT_USAGE
    if args.base == "main":
        say("--base main is refused: merges to main are the chief engineer's")
        return EXIT_USAGE
    try:
        checks_for(args.checks_file)
        top, common = records_lock.locate(Path.cwd())
    except (ValueError, OSError, records_lock.ConfigError) as e:
        say(str(e))
        return EXIT_USAGE
    if args.checks_file:
        say(f"TEST MODE: checks replaced by {args.checks_file}")
    old = {s: signal.signal(s, _on_signal) for s in (signal.SIGTERM, signal.SIGINT)}
    token = None
    taking = False
    code = EXIT_USAGE
    try:
        taking = True
        r = lock_cli(top, "take", "--as", HOLDER_NAME, "--wait", str(args.wait))
        if r.returncode != 0:
            taking = False
            sys.stderr.write(r.stderr)
            return EXIT_HELD if r.returncode == 3 else EXIT_USAGE
        try:
            token = json.loads(r.stdout)["token"]
        except (ValueError, KeyError, TypeError):
            say(f"the lock tool's take printed no readable token: {r.stdout!r}")
            return EXIT_USAGE
        return gate(args, top, common, token)
    except Stopped as s:
        say("stopped by a signal")
        code = s.code
    finally:
        for s in old:
            signal.signal(s, signal.SIG_IGN)
        if token is None and taking:
            token = own_lock_token(common)
        if token is not None and still_holds(common, token):
            rel = lock_cli(top, "release", "--token", token)
            if rel.returncode != 0:
                say(f"could not release the lock: {rel.stderr.strip()}")
        for s, h in old.items():
            signal.signal(s, h)
    return code


if __name__ == "__main__":
    sys.exit(main())
