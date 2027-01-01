"""The merge gate (S0/WP2b, R11; org/PROTOCOL.md section 12): the one way a unit branch enters `dev`.

    uv run org/tools/merge_gate.py --message "<S>/WPn-Uk: <summary>" [--wait SECONDS] [--remote origin] [--base dev] <branch>...

Run it from the PM's own worktree. In order: refuse a bad command line (before any lock), take the merge lock
(`records_lock.py take`, waiting at most `--wait` seconds), `git fetch <remote>`, detach on `<remote>/<base>`, require a
clean tree, `git merge --no-ff -m <message>` each named branch, require a clean tree again, classify the merge, run the
checks of the tier it falls in (CHECKS holds the five the full tier runs), and if they are all green push the merged
commit to `<base>`. The lock is released in every case, on normal exit, on an exception, and on SIGTERM and SIGINT (the
running check is stopped too), but only if the script still holds it.

The tiers (S0/WP20, R2 and R3). `ops/limits.yaml`, `testing.merge_gate_tiers`, maps each of the tiers `records` <
`scheduled` < `full` to the path prefixes it owns (a directory ends in `/`, a file is a whole name) and the names of the
checks it runs; `testing.merge_gate_pytest_workers` is the `pytest` check's `-n` count. The merged head's diff against
`<remote>/<base>` (`git diff --name-only --no-renames -z`: a rename is a delete and an add) is classified path by path by
the longest prefix, the highest tier touched wins, a path with no prefix is `full`, and so are an empty diff and a diff
git cannot produce. The gate then runs exactly the checks of the tier, in the order of CHECKS; a red one in any tier is
exit 5. The map that classifies is read from the base tree (`git show <remote>/<base>:ops/limits.yaml`), never from the
branches being merged, so a merge cannot narrow its own checks; a map that is absent, unreadable or invalid there runs
every check with one worker and says so on stderr. A merge that touches any path of FORCED_FULL (the map, its schema and
this file) is `full` whatever the map says. Before it takes the lock the gate validates the map in its own worktree's
`ops/limits.yaml` and refuses a bad one (a tier naming a check that does not exist, a `full` tier that lacks one, a
prefix in two tiers, a tier running checks the next higher one lacks, a tier that does not run `records-check`) with
exit 2. The workers argument is put on a copy of the `pytest` check's argv; CHECKS itself is never changed.

The last line of stderr, printed after the lock is released, is `merge-gate: tier=<t> wait=<s> hold=<s> exit=<n>`: wait
is the time from the start to holding the lock (to the refusal when it is never held), hold the time from holding it to
the end (0 when never held), tier is `none` for a run that ends before it classifies (exit 2, 3, 4 or a signal).

`--message` (`-m`) is required and is never defaulted: it is the merge commit subject, `S<n>/WP<id>-U<k>: <summary>` for a
unit, `S<n>/WP<id>: <summary>` for a package or `S<n>/records: <summary>` for a records merge, checked against MESSAGE_RE (the one place the form is written). With
several branches the same message is used for each merge. A missing or malformed message exits 2 before the lock is taken.

A branch is a LOCAL branch name only: it is resolved as `refs/heads/<name>`, so a tag, a sha, `HEAD` or a remote ref
(`origin/x`) is refused (exit 2). `--base main` is refused (exit 2): merges to main are the chief engineer's.

The tree must be clean (`git status --porcelain`: untracked files count, ignored ones do not) after the detach and again
after the merges, else exit 2 "dirty tree" and nothing is checked: a check must not pass on content that is never pushed.
The spool (S0/WP22-R3). After the merges and the clean-tree check, and before the checks, the gate runs the merged tree's
`watchdog.py --drain-spool --root <top>` (this interpreter, at most DRAIN_TIMEOUT seconds), which applies the requests the
watchdog queued in its per-user spool, oldest first; the gate commits the inbox files that changed as a commit of its own
(the watchdog's identity), so the checks run on the tree that is pushed. The applied request files are deleted only after the
push succeeded: a red, lost or refused merge leaves every request in the spool. A request that cannot be applied is moved
to `rejected/` and reported; a drain that fails or is too slow is reported and the merge goes on with the spool untouched.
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
import importlib.util
import itertools
import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import UTC, datetime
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
DRAIN_SCRIPT = "org/tools/scheduled/watchdog.py"  # the merged tree's, run with `--drain-spool` (S0/WP22-R3)
DRAIN_TIMEOUT = 60  # seconds: a slower drain is abandoned and the merge goes on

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


# The tiers (S0/WP20-R2, R3), lowest to highest. The map is data, `testing.merge_gate_tiers` of ops/limits.yaml, the ACE's;
# the names of the checks are those of CHECKS; this file holds only what the ACE's map cannot lower.
TIERS = ("records", "scheduled", "full")
LIMITS_FILE = "ops/limits.yaml"
# A merge that touches any of these paths is `full` whatever the map says: the map, its schema and the gate itself.
FORCED_FULL = (
    "ops/limits.yaml",
    "org/schemas/limits.schema.yaml",
    "org/tools/merge_gate.py",
)
# No tier may skip this check: a map whose tier does not run it is refused (it is the one that keeps the records whole).
NEVER_SKIPPED = "records-check"
FAILSAFE = "running every check with one worker"


class MapError(ValueError):
    """The tier map is unusable. `refuse` is True for a map that is there and wrong (a typo that would skip a check):
    the gate exits 2 on it before the lock; False for one that is absent or unreadable, or a bad workers count, which
    only makes the gate run every check with one worker."""

    def __init__(self, message, refuse=False, unreadable=False):
        super().__init__(message)
        self.refuse = refuse
        self.unreadable = unreadable  # the file is there but is not YAML: the worktree's is refused, the base's runs full


@dataclass(frozen=True)
class TierMap:
    tiers: dict  # tier name -> (tuple of path prefixes, tuple of check names)
    workers: int


def _names_list(value, what):
    ok = isinstance(value, list) and all(isinstance(v, str) and v for v in value)
    if not ok:
        raise MapError(f"{what} must be a list of non-empty strings", refuse=True)
    return value


def _validate_tiers(raw, names):
    """The tiers of `raw` checked against the check names `names`; returns {tier: (paths, checks)} or raises MapError."""
    unknown = sorted(set(raw) - set(TIERS), key=str)
    if unknown:
        raise MapError(f"merge_gate_tiers names unknown tiers {unknown}", refuse=True)
    for tier in TIERS:
        if tier not in raw:
            raise MapError(f"merge_gate_tiers has no `{tier}` tier", refuse=True)
    tiers, owner = {}, {}
    for tier in TIERS:
        entry = raw[tier]
        if not isinstance(entry, dict):
            raise MapError(
                f"tier {tier} must be a mapping of paths and checks", refuse=True
            )
        paths = _names_list(entry.get("paths"), f"tier {tier}: paths")
        checks = _names_list(entry.get("checks"), f"tier {tier}: checks")
        for p in paths:
            if p.startswith("/") or ".." in p.split("/"):
                raise MapError(
                    f"tier {tier}: path {p!r} is not inside the repository", refuse=True
                )
            if p in owner:
                raise MapError(
                    f"the prefix {p!r} is listed in tiers {owner[p]} and {tier}",
                    refuse=True,
                )
            owner[p] = tier
        if not checks or len(set(checks)) != len(checks):
            raise MapError(
                f"tier {tier}: checks must be a non-empty list without repeats",
                refuse=True,
            )
        missing = [c for c in checks if c not in names]
        if missing:
            raise MapError(
                f"tier {tier} names checks that do not exist: {missing}", refuse=True
            )
        if NEVER_SKIPPED in names and NEVER_SKIPPED not in checks:
            raise MapError(
                f"tier {tier} does not run {NEVER_SKIPPED}, which no tier may skip",
                refuse=True,
            )
        tiers[tier] = (tuple(paths), tuple(checks))
    lacking = [n for n in names if n not in tiers["full"][1]]
    if lacking:
        raise MapError(
            f"tier full lacks the checks {lacking}: it runs every check", refuse=True
        )
    for lower, higher in itertools.pairwise(TIERS):
        extra = [c for c in tiers[lower][1] if c not in tiers[higher][1]]
        if extra:
            raise MapError(
                f"tier {lower} runs {extra}, which tier {higher} lacks: a lower tier's checks must be a subset of the next higher tier's",
                refuse=True,
            )
    return tiers


def load_map(text, names):
    """The tier map and workers count of the limits file `text`, validated against the check names `names`.

    Raises MapError: with `refuse` for a tier map that is present and wrong; without it for a `testing` block that is
    absent or unreadable, or a `merge_gate_pytest_workers` that is not a whole number of one or more (a YAML `true` is
    not one): the caller then runs every check with one worker."""
    import yaml

    try:
        doc = yaml.safe_load(text)
    except (
        yaml.YAMLError,
        ValueError,
        RecursionError,
    ) as e:  # an impossible date is a ValueError
        raise MapError(
            f"{LIMITS_FILE} is not readable YAML ({e})", unreadable=True
        ) from e
    block = doc.get("testing") if isinstance(doc, dict) else None
    if not isinstance(block, dict):
        raise MapError(f"{LIMITS_FILE} has no `testing` block")
    raw = block.get("merge_gate_tiers")
    if not isinstance(raw, dict):
        raise MapError("testing.merge_gate_tiers is absent or not a mapping")
    tiers = _validate_tiers(raw, list(names))
    workers = block.get("merge_gate_pytest_workers", 1)
    if type(workers) is not int or workers < 1:
        raise MapError(
            f"testing.merge_gate_pytest_workers must be a whole number of one or more, not {workers!r}"
        )
    return TierMap(tiers, workers)


def tier_of(path, tier_map):
    """The tier of one path: that of the longest prefix it starts with, `full` when there is none."""
    best, best_len = "full", -1
    for tier in TIERS:
        for prefix in tier_map.tiers[tier][0]:
            hit = path.startswith(prefix) if prefix.endswith("/") else path == prefix
            if hit and len(prefix) > best_len:
                best, best_len = tier, len(prefix)
    return best


def classify(paths, tier_map):
    """The tier of a merge's paths: the highest tier any path falls in. `full` for no paths (an empty diff, or a diff
    git could not produce: None) and for any path of FORCED_FULL, which the map cannot lower."""
    if not paths or any(p in FORCED_FULL for p in paths):
        return "full"
    return max((tier_of(p, tier_map) for p in paths), key=TIERS.index)


def checks_for_tier(checks, tier_map, tier):
    """The checks of `tier` out of `checks`, in the order of `checks`."""
    wanted = set(tier_map.tiers[tier][1])
    return [c for c in checks if c["name"] in wanted]


def with_workers(checks, workers):
    """`checks` with `-n <workers>` on a copy of the `pytest` check's argv when workers is above one; nothing else
    changes and `checks` itself (CHECKS, in the real run) is never modified."""
    if workers <= 1:
        return checks
    return [
        {**c, "argv": [*c["argv"], "-n", str(workers)]} if c["name"] == "pytest" else c
        for c in checks
    ]


def diff_paths(top, remote, base, head="HEAD"):
    """The paths `head` changed against `<remote>/<base>`, renames counted as a delete and an add; None when git cannot
    produce the diff."""
    r = subprocess.run(
        [
            "git",
            "diff",
            "--name-only",
            "--no-renames",
            "-z",
            f"{remote}/{base}..{head}",
        ],
        cwd=str(top),
        capture_output=True,
        check=False,
    )
    if r.returncode != 0:
        return None
    return [p.decode("utf-8", "surrogateescape") for p in r.stdout.split(b"\0") if p]


def validate_worktree_map(top, names):
    """Refuse (MapError with `refuse`) a tier map in this worktree's ops/limits.yaml that is present and wrong, before the
    lock; an absent file or block, or a bad workers count, is left to the run (fail safe), as `records_lock` reads the ttl."""
    path = Path(top) / LIMITS_FILE
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return
    try:
        load_map(text, names)
    except MapError as e:
        if (
            e.refuse or e.unreadable
        ):  # a present-but-wrong file is refused early, as it always was
            raise MapError(f"{LIMITS_FILE} in this worktree: {e}", refuse=True) from e


def choose_checks(top, remote, base, all_checks, paths):
    """(tier, checks to run) for a merge whose paths are `paths` (None: no diff could be produced; [] none changed).

    The map is read from `<remote>/<base>`, never from the merged tree. An absent or invalid map runs every check with one
    worker, and the stderr line says why."""
    names = [c["name"] for c in all_checks]
    try:
        r = subprocess.run(
            ["git", "show", f"{remote}/{base}:{LIMITS_FILE}"],
            cwd=str(top),
            capture_output=True,
            check=False,
        )
        if r.returncode:
            why = r.stderr.decode("utf-8", "replace").strip()
            raise MapError(
                f"{remote}/{base} has no readable {LIMITS_FILE}: {tail(why, 2)}"
            )
        try:
            text = r.stdout.decode("utf-8")
        except UnicodeDecodeError as e:
            raise MapError(f"{LIMITS_FILE} is not UTF-8 text ({e})") from e
        tier_map = load_map(text, names)
    except (
        MapError,
        OSError,
        ValueError,
        RecursionError,
    ) as e:  # never a crash: the fail-safe is a full run
        say(f"the tier map of {remote}/{base} is unusable ({e}); {FAILSAFE}")
        return "full", all_checks
    tier = classify(paths, tier_map)
    if paths is None:
        say("git could not produce the diff of the merge; it is full")
    elif not paths:
        say("the merge changes no path; it is full")
    say(f"tier {tier}: {len(paths or [])} path(s) changed, workers {tier_map.workers}")
    return tier, with_workers(
        checks_for_tier(all_checks, tier_map, tier), tier_map.workers
    )


class Run:
    """The clock of one run, for the summary line (S0/WP20-R4)."""

    def __init__(self):
        self.started = time.monotonic()
        self.locked = None
        self.tier = "none"

    def line(self, code):
        end = time.monotonic()
        wait = (self.locked if self.locked is not None else end) - self.started
        hold = 0.0 if self.locked is None else end - self.locked
        return (
            f"merge-gate: tier={self.tier} wait={wait:.1f} hold={hold:.1f} exit={code}"
        )


class Stopped(BaseException):
    """A SIGTERM or SIGINT arrived; unwinds through the `finally` that releases the lock."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _on_signal(signum, _frame):
    # when, which, and who the parent is: the record an unexplained 143 lacked (stderr only, never a tracked file)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    say(f"received {signal.Signals(signum).name} at {now} (parent pid {os.getppid()})")
    raise Stopped(128 + signum)


def describe_exit(status):
    """(signal name or None, exit status as a shell shows it): a negative status is a signal, 128+N is read as one."""
    sig = None
    if status < 0:
        sig, status = -status, 128 - status
    elif 128 < status < 128 + 65:
        sig = status - 128
    try:
        return (signal.Signals(sig).name if sig else None), status
    except ValueError:
        return None, status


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


def _spool_module():
    """The one spool module (org/tools/recordslib/spool.py), loaded by path, used here only to delete applied files."""
    path = Path(__file__).resolve().parent / "recordslib" / "spool.py"
    spec = importlib.util.spec_from_file_location("glassbox_spool_gate", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def restore_tree(top, merged):
    """Put the tree back on the merged commit, clean: what a failed drain may have left half written is removed."""
    git(top, "reset", "-q", "--hard", merged)
    git(top, "clean", "-fdq")


def drain(top, merged):
    """S0/WP22-R3: apply the spool's requests, under the lock the gate holds, as a commit of its own on the merged head.

    Runs the merged tree's `watchdog.py --drain-spool --root <top>` with this interpreter, bounded by DRAIN_TIMEOUT. The
    paths it changed are committed as the watchdog (its identity comes from the drain's output), so the checks run on the
    tree that is pushed. Returns (head, applied): the head to check and push, and (spool directory, applied file names) to
    delete after the push, or None. A drain that fails, is too slow or leaves the tree unreadable never stops the merge: the
    tree goes back to `merged` and the spool stays for the next merge."""
    script = top / DRAIN_SCRIPT
    base = merged
    if not script.is_file():
        return merged, None
    try:
        r = subprocess.run(
            [sys.executable, "-B", str(script), "--drain-spool", "--root", str(top)],
            cwd=str(top),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=DRAIN_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        say(
            f"the drain of the spool timed out after {DRAIN_TIMEOUT} s; the spool is left for the next merge"
        )
        restore_tree(top, merged)
        return merged, None
    except (OSError, ValueError) as e:  # ValueError: output that is not text
        say(
            f"the drain of the spool could not run ({e}); the spool is left for the next merge"
        )
        restore_tree(top, merged)
        return merged, None
    try:
        if r.returncode != 0:
            raise ValueError(f"exit status {r.returncode}: {tail(r.stderr, 5)}")
        out = json.loads(r.stdout)
        changed = [str(p) for p in out["changed"]]
        if any(p.startswith(("/", "..")) or ".." in Path(p).parts for p in changed):
            raise ValueError(f"paths outside the tree: {changed}")
        for name, why in out["rejected"]:
            say(f"spool: {name} rejected, moved to rejected/ ({why})")
        for name, why in out["left"]:
            say(f"spool: {name} left in place ({why})")
        if changed:
            identity = [
                "-c",
                f"user.name={out['author']}",
                "-c",
                f"user.email={out['email']}",
            ]
            msg = f"S0/records: drain {len(out['applied'])} queued request(s) of the watchdog\n\nqueued in the local spool, committed by the merge gate under its lock"
            for step in (
                ["add", "--", *changed],
                [
                    *identity,
                    "-c",
                    "commit.gpgsign=false",
                    "commit",
                    "-q",
                    "-m",
                    msg,
                    "--",
                    *changed,
                ],
            ):
                rc, text = git(top, *step)
                if rc:
                    raise ValueError(f"git {step[0]} failed: {text}")
            merged = git(top, "rev-parse", "HEAD")[1]
        if (state := dirty(top)) != "":
            raise ValueError(f"the drain left a dirty tree:\n{state}")
        return merged, (out["spool_dir"], [str(n) for n in out["applied"]])
    except (ValueError, KeyError, TypeError) as e:
        say(
            f"the drain of the spool failed ({e}); the spool is left for the next merge"
        )
        restore_tree(top, base)  # also drops a drain commit made before the failure
        return base, None


def gate(args, top, common, token, run=None):
    """Everything between take and release; returns the exit status. `run` (a Run) is told the tier once it is known."""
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
    # the merge's own diff, taken before the drain's commit: an otherwise empty merge stays empty, so it stays `full`
    paths = diff_paths(top, remote, base, merged)
    drained_from = merged
    merged, drained = drain(
        top, merged
    )  # a commit of its own, before the checks: the tree checked is the tree pushed
    if (
        paths and merged != drained_from
    ):  # the drain's paths (inbox files) are classified with the merge's
        paths = diff_paths(top, remote, base, merged)
    tier, checks = choose_checks(top, remote, base, checks_for(args.checks_file), paths)
    if run is not None:
        run.tier = tier
    for check in checks:
        say(f"running {check['name']}: {' '.join(check['argv'])}")
        status, last = run_check(top, check)
        signame, shown = describe_exit(status)
        if signame:
            say(f"check {check['name']} ended by {signame} (exit status {shown})")
        else:
            say(f"check {check['name']} exited with status {shown}")
        status = shown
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
    if (
        drained
    ):  # only after the push: a red or refused merge leaves every request in the spool
        try:
            _spool_module().delete(*drained)
        except OSError as e:
            say(
                f"the applied requests could not be deleted ({e}); a later drain applies them again, to no effect"
            )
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
    run = Run()
    code = 1  # what Python's own exit status is for an exception nobody handled
    report = True
    try:
        try:
            args = build_parser().parse_args(argv)
        except SystemExit as e:  # argparse's usage error (2) still ends with the summary line; --help (0) does not
            if not e.code:
                report = False
                raise
            code = e.code if isinstance(e.code, int) else EXIT_USAGE
            return code
        code = _main(args, run)
    finally:
        if report:
            print(
                run.line(code), file=sys.stderr, flush=True
            )  # the last line, after the lock is released
    return code


def _main(args, run):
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
        names = [c["name"] for c in checks_for(args.checks_file)]
        top, common = records_lock.locate(Path.cwd())
        validate_worktree_map(top, names)  # a bad map is refused here, before the lock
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
        run.locked = time.monotonic()
        try:
            token = json.loads(r.stdout)["token"]
        except (ValueError, KeyError, TypeError):
            say(f"the lock tool's take printed no readable token: {r.stdout!r}")
            return EXIT_USAGE
        return gate(args, top, common, token, run)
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
