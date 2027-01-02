"""The merge gate (S0/WP2b, R11; org/PROTOCOL.md section 12): the one way a unit branch enters `dev`.

    uv run org/tools/merge_gate.py --message "<S>/WPn-Uk: <summary>" [--wait SECONDS] [--remote origin] [--base dev] <branch>...

Run it from the PM's own worktree. In order: refuse a bad command line (before any lock), take the merge lock
(`records_lock.py take`, waiting at most `--wait` seconds), `git fetch <remote>`, detach on `<remote>/<base>`, require a
clean tree, merge `<remote>/main` first if it has commits the base lacks (`merge_upstream`: a commit of its own,
`S0/records: main into dev (automatic)`, so governance the chief engineer merges to `main` reaches `dev` with the next run;
a `main` that does not merge cleanly is skipped and said; the early pass does not include it, the verdict does), `git
merge --no-ff -m <message>` each named branch, require a clean tree again, classify the merge, run the
checks of the tier it falls in (CHECKS holds the ones the full tier runs: the steps of .github/workflows/ci.yml), and if they are all green (in a fresh checkout of the merged commit, for a real run), push the merged
commit to `<base>`, then fast-forward the repository's main checkout to it (`fast_forward_main_checkout`: only when it is
on `<base>` and the update touches none of its work; otherwise it is left as it is and said).

Two passes (S0/WP24-R1). Before the lock is taken, and before the taker enters the queue, an early pass merges the branches
as given onto the local view of `<remote>/<base>` (no fetch) in a separate scratch clone (its own git directory, never a
worktree of the real repository), removed after a green, red or SIGTERM run, and runs the tier's checks there: an early signal, not a verdict. A red check stops the gate there (exit 5, the
check named, the lock never taken); a pass decides nothing. Under the lock only the fresh-checkout pass runs, on the merged
commit that is pushed, and it is the verdict: it runs every check of the tier. Every real run makes both; only a test run
(`--checks-file`) can leave them out (`fresh_pass_required`).

The checks are CI's (S0/WP24-R1). Each runs in an environment the gate builds, not the caller's (`scrubbed_env`: a fixed PATH,
a fresh empty HOME made for the run and removed after it, no global git configuration, `PYTHONDONTWRITEBYTECODE` unset, and
only uv's cache and Python directories and LANG passed through), so a defect the developer's shell hides is red here as it is
in CI. The gate's own git calls keep the caller's environment. Under the lock the checks run in a fresh checkout of the
merged commit, in a separate clone made by `git init` and a local fetch (so no check can reach the real repository's lock,
queue or spool through the git common directory), removed after the run, with the clean-tree and unchanged-HEAD rules, so a
file that is ignored or untracked in the merging worktree cannot make a check pass. Each scratch directory (`glassbox-gate-
early-*`, `-fresh-*`, `-home-*`) carries a marker file with the gate's signature, pid and host; a gate sweeps at its start the
ones whose owner is dead (a SIGKILL cannot clean up), by the lock tool's own pid rule, and nothing else. What the gate does not run of CI, it
names on stderr at every run (CI_ONLY, with why): the amd64 runner, the architecture echo, the checkout and uv setup, the
markdown listing. The link check runs the pinned `lychee` when it is on PATH; else the gate says `link-check: not run (lychee
absent)`, never a silent pass. A test compares the gate's steps with ci.yml's, so a step added to CI fails it until the gate
runs the step or lists it in CI_ONLY. The lock is released in every case, on normal exit, on an exception, and on SIGTERM and SIGINT (the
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
is the time from entering the queue to holding the lock (to the refusal when it is never held; the early pass is not in it), hold the time from holding it to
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
The lock waits (S0/WP22-R5), only with `--fold-lock-waits`, which the stand-up's records merge passes (every two hours;
org/tools/scheduled/jobs/standup.yaml): an ordinary merge folds nothing, makes no summary commit and keeps the measure
file growing for the next fold, so the per-merge path carries no extra work. Right after the drain, `fold_waits` writes one summary line of the local wait measure (the
lock helper's `lock-waits.jsonl` in the per-user directory beside the spool) into `ops/logs/lock-waits.jsonl`: a `lock-wait-summary` request is made
from the lines above the last folded `n` (the log's last line records it), queued in the spool and applied in process
through the append tool's library path (`recordslib/append.py`) with this gate's lock token, and the gate commits the log as a commit of its
own. Requests left by an earlier merge are applied first; the files are deleted after the push like the drain's. A line
that `append` refuses for its `ts` or the lock stays in the spool for the next merge; another refusal moves it to `rejected/`.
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
that the tests need not run the real checks, and it prints a loud `TEST MODE` line on stderr. Nothing sets it by accident:
it is an option, there is no environment variable, and the real list is the module constant. With it the fresh-checkout
re-run is off unless `--with-fresh-checkout` is given (also for the tests only); a real run always makes it.

Not registered in records.py: this is a standalone tool.
"""

import argparse
import contextlib
import importlib.util
import io
import itertools
import json
import os
import re
import shutil
import signal
import socket
import stat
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
UPSTREAM = "main"  # merged into the base first when it is ahead (merge_upstream)
UPSTREAM_SUBJECT = "S0/records: main into dev (automatic)"
FF_TIMEOUT = 60  # seconds: the main checkout's fast-forward, its own hooks included (fast_forward_main_checkout)
DRAIN_SCRIPT = "org/tools/scheduled/watchdog.py"  # the merged tree's, run with `--drain-spool` (S0/WP22-R3)
DRAIN_TIMEOUT = 60  # seconds: a slower drain is abandoned and the merge goes on
LOCK_WAITS_LOG = "ops/logs/lock-waits.jsonl"  # folded by `fold_waits` (S0/WP22-R5)
GATE_WRITER = "S0-gate"  # the writer org/records.yaml lists for that log
FOLD_AUTHOR, FOLD_EMAIL = "glassbox-merge-gate", "glassbox-merge-gate@localhost"

# The environment of a check is built, never inherited (S0/WP24-R1): `env -i` in effect. Fixed values, the few variables
# passed through from the caller (the checks run without downloading), and a fresh HOME made for the run. Nothing else
# reaches a check, PYTHONDONTWRITEBYTECODE least of all; a check that needs another variable is a defect of that check.
CHECK_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"  # with the directories of `uv` and `lychee`, found on the caller's PATH
CHECK_ENV_FIXED = {
    "UV_PYTHON_PREFERENCE": "only-managed",  # ci.yml's job environment
    "GIT_CONFIG_GLOBAL": "/dev/null",  # no global or system git configuration, so no identity
    "GIT_CONFIG_SYSTEM": "/dev/null",
}
CHECK_ENV_PASSED = ("LANG", "UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR")
UV_DIRS = {
    "UV_CACHE_DIR": ["cache", "dir"],
    "UV_PYTHON_INSTALL_DIR": ["python", "dir"],
}  # asked of uv when unset
GATE_ARCH = "arm64"  # the architecture the gate runs; the other architectures of ci.yml's matrix are in CI_ONLY
LYCHEE_VERSION = (
    "0.24.2"  # the version ci.yml pins (`lycheeVersion`); a test compares the two
)
LYCHEE_FLAGS = (
    "--no-progress",
    "--offline",
    "--include-fragments",
)  # ci.yml's args, less the file list
LINK_CHECK = "link-check"

# The gate's scratch directories (S0/WP24-R1) each carry a marker file, so that a later gate can remove the ones a dead gate
# left (a SIGKILL cannot clean up) and nothing else: see `scratch_dir` and `sweep_stale`.
GATE_MARKER = ".glassbox-gate-owner"
GATE_SIGNATURE = "glassbox-merge-gate/1"
MARKER_MAX = 4096  # bytes; a marker is a few dozen
SCRATCH_PREFIXES = (
    "glassbox-gate-early-",
    "glassbox-gate-fresh-",
    "glassbox-gate-home-",
)

# The checks, the only place they are written down (S0/WP2b-R11), so that two PMs cannot drift. They are the steps of
# `.github/workflows/ci.yml` that run here (S0/WP24-R1; a test compares the two), each written as CI writes it. Each runs
# as its own process, from the top of the worktree, in the environment `scrubbed_env` builds; its exit status alone decides.
CHECKS = [
    {"name": "uv-lock", "argv": ["uv", "lock", "--check"]},
    {"name": "ruff-check", "argv": ["uv", "run", "ruff", "check"]},
    {"name": "ruff-format", "argv": ["uv", "run", "ruff", "format", "--check"]},
    {"name": "pin-check", "argv": ["uv", "run", "build/ci/pin_check.py"]},
    {
        "name": "pin-tests",
        "argv": ["uv", "run", "pytest", "build/ci/tests", "-q"],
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
        "name": "design-tests",
        "argv": ["uv", "run", "pytest", "tests/design", "-q"],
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
    {
        "name": "link-check",
        "argv": [
            "sh",
            "-c",
            # the listing goes to a file first, as in CI, and a failing `git ls-files` stops the `&&` (a pipe would hide it);
            # the file is in the check's own HOME, which the gate removes after the pass
            (
                "git ls-files '*.md' > \"$HOME/markdown-files.txt\" && "
                f'lychee {" ".join(LYCHEE_FLAGS)} --files-from "$HOME/markdown-files.txt"'
            ),
        ],
    },
]

# What CI runs that the gate does not, each with why (S0/WP24-R1). A key is a `run:` command of ci.yml as written, `uses:<action>`,
# or `matrix:<arch>`; a test requires that every step and architecture of ci.yml is a CHECKS argv or a key here, and that no
# key is stale. The gate names them on stderr at every run.
CI_ONLY = {
    "matrix:amd64": "CI runs amd64 on a hosted runner; the gate runs on the developer's arm64 machine, and CI's result is the only check of amd64",
    "uname -m": "CI echoes the runner's architecture for its log; nothing to check here",
    "uses:actions/checkout": "CI checks the tree out on its runner; the gate works in the merged worktree and then a fresh checkout of it",
    "uses:astral-sh/setup-uv": "CI installs uv on its runner; the gate uses the uv already on the machine",
    "git ls-files '*.md' > \"$RUNNER_TEMP/markdown-files.txt\"": "CI lists the tracked markdown for its link check; the gate writes the same listing to a file in its own HOME and gives that file to lychee",
}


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
        self.started = None  # set where the taker enters the queue: the early pass before it is not waiting
        self.locked = None
        self.tier = "none"

    def line(self, code):
        end = time.monotonic()
        if self.started is None:
            wait = 0.0
        else:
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


def _uv_dir(name, caller):
    """The uv directory `name` of the caller: its own setting, else what `uv` says it is; None when neither answers."""
    if caller.get(name):
        return caller[name]
    try:
        r = subprocess.run(
            ["uv", *UV_DIRS[name]],
            capture_output=True,
            text=True,
            env=caller,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def scrubbed_env(home, caller=None):
    """The environment of every check (S0/WP24-R1): built from CHECK_PATH, CHECK_ENV_FIXED, the few variables of
    CHECK_ENV_PASSED, uv's two directories (so that nothing is downloaded), and `home`. The gate's own git calls keep the
    caller's environment; only the checks are scrubbed."""
    caller = dict(os.environ if caller is None else caller)
    path = CHECK_PATH.split(":")
    for tool in (
        "uv",
        "lychee",
    ):  # found where the caller has them, and only their directories are added
        found = shutil.which(tool, path=caller.get("PATH"))
        if found and str(Path(found).parent) not in path:
            path.append(str(Path(found).parent))
    env = {"PATH": ":".join(path), "HOME": str(home), **CHECK_ENV_FIXED}
    for name in CHECK_ENV_PASSED:
        value = _uv_dir(name, caller) if name in UV_DIRS else caller.get(name)
        if value:
            env[name] = value
    return env


def link_check_skip(env):
    """Why the link check cannot run here, or None when the pinned lychee is on the checks' PATH."""
    exe = shutil.which("lychee", path=env["PATH"])
    if exe is None:
        return "lychee absent"
    try:
        r = subprocess.run(
            [exe, "--version"],
            capture_output=True,
            text=True,
            env=env,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "lychee could not be run"  # a fixed phrase: no caller path, no system error text on stderr
    if r.returncode != 0:
        return f"lychee could not be run (exit status {r.returncode})"
    words = r.stdout.split()
    found = (
        words[-1]
        if words and re.fullmatch(r"\d+\.\d+\.\d+", words[-1])
        else "of unknown version"
    )
    if found != LYCHEE_VERSION:
        return f"lychee {found} found, ci.yml pins {LYCHEE_VERSION}"
    return None


def run_check(top, check, env=None):
    """Run one check in its own process group, in `env` (the caller's, when None); (exit status, last lines of its output).
    Never reads output for a verdict."""
    with tempfile.TemporaryFile() as out:
        try:
            proc = subprocess.Popen(
                check["argv"],
                cwd=str(top),
                env=env,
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


def _log_lines(top):
    """The readable lines of the tracked lock-waits log in the tree."""
    try:
        text = (Path(top) / LOCK_WAITS_LOG).read_text(encoding="utf-8")
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        try:
            doc = json.loads(line)
        except ValueError:
            continue
        if isinstance(doc, dict):
            out.append(doc)
    return out


def _append_summary(top, token, doc):
    """Append the summary of one request to the log through the append tool's library path (`recordslib/append.py`), in process, with the
    gate's lock token. Returns ("written", None), ("known", None), ("rejected", reason) or ("left", reason): a refusal on
    the line's `ts` (a gate clock ahead) or on the lock or the file system is left for the next drain; any other refusal
    is final."""
    from recordslib import append as records_append

    if any(x.get("id") == doc["id"] for x in _log_lines(top)):
        return (
            "known",
            None,
        )  # applied before: a line with that id is never written twice
    payload = doc["payload"]
    line = {"ts": doc["ts"], "id": doc["id"], **payload}
    out, err = io.StringIO(), io.StringIO()
    argv = [
        LOCK_WAITS_LOG,
        json.dumps(line),
        "--as",
        GATE_WRITER,
        "--root",
        str(top),
        "--lock-token",
        token,
        "--wait",
        "0",
    ]
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = records_append.main(argv)
    why = err.getvalue().strip().replace("\n", "; ")
    if code == 0:
        return "written", None
    if code == 1 and "/ts" not in why:
        return "rejected", why
    return "left", why


def fold_waits(top, token, spool_dir, now=None):
    """S0/WP22-R5: fold the local lock-wait measure into `ops/logs/lock-waits.jsonl`, through the spool, under the lock held.

    First the `lock-wait-summary` requests already in the spool (left by a merge that did not push) are applied, oldest
    first; then, from the measure file's lines with `n` above the last folded one (the last `last_n` in the tracked log, or
    in a request still waiting), one new request is written to the spool and applied. Returns (paths changed in the tree,
    names of the request files applied: the caller deletes them after its push). It never raises: a request the log
    refuses for its `ts` or for the lock stays in the spool for the next drain; any other refusal moves it to `rejected/`.

    A request whose `last_n` the log already covers is dropped (deleted after the push), never appended: a run killed
    between its push and its deletion replays safely. Known limit: after a reset of the measure file (its `n` starts again
    at 1) the fold starts from the file's start, and a new range whose id `LW-<first n>-<last n>` equals an already folded
    one is taken as applied, so a reset can drop lines on such an id collision; a generation marker in the id and the
    measure lines would be the real fix and is not built.

    A second documented limit, an undetected reset: a reset is seen only while the file's highest `n` is below the last
    folded one. If the reset file regrows past that before the next fold runs, it is not seen, and the new era's lines 1
    to the old last folded `n` are never folded (last folded 6, then 8 new lines, gives `LW-1-6` and `LW-7-8`). It matters
    most early in the log's life, when the last folded `n` is small and a regrowth passes it quickly. This is a measure,
    not a control, and a generation marker would be the real fix; no detection is added here."""
    top = Path(top)
    if not (top / "org" / "records.yaml").is_file():
        return [], []  # not a records tree: nothing to fold into
    sp = _spool_module()
    changed, applied = [], []
    try:
        sp.refuse_inside(spool_dir, top)
        reqs, _ = sp.read_all(spool_dir)
    except (sp.SpoolError, OSError) as e:
        say(f"the lock-wait fold was skipped: {e}")
        return [], []

    def settle(req):
        """True when the fold may go on after this request."""
        try:
            state, why = _append_summary(top, token, req.doc)
        except Exception as e:  # noqa: BLE001 - the fold never stops the merge
            state, why = "left", f"{type(e).__name__}: {e}"
        if state in ("written", "known"):
            if state == "written" and LOCK_WAITS_LOG not in changed:
                changed.append(LOCK_WAITS_LOG)
            applied.append(req.name)
            return True
        if state == "rejected":
            say(f"spool: {req.name} rejected, moved to rejected/ ({why})")
            sp.reject(spool_dir, req.name, why)
            return False
        say(f"spool: {req.name} left in place for the next drain ({why})")
        return False

    def last_folded():
        """The `last_n` of the log's last line (the record the next fold starts above), 0 for an empty log."""
        kept = [
            x["last_n"] for x in _log_lines(top) if isinstance(x.get("last_n"), int)
        ]
        return kept[-1] if kept else 0

    # the measure file is in the per-user directory beside the spool: the same setting finds both
    valid = records_lock.read_waits(
        Path(spool_dir).parent
    )  # poisoned lines are not in it
    reset = bool(valid) and max(x["n"] for x in valid) < last_folded()
    if reset:
        say(
            f"the lock-wait measure was reset (its last n is {max(x['n'] for x in valid)}, below the log's last "
            f"folded n {last_folded()}): folding from its start"
        )
    lowest = min((x["n"] for x in valid), default=None)
    pending = sorted(
        (r for r in reqs if r.doc["kind"] == sp.LOCK_WAIT and r.doc["v"] == sp.VERSION),
        key=lambda r: (r.doc["ts"], r.doc["id"], r.name),
    )

    def absorbable(r):
        """A leftover request whose lines are all still in the measure file and above the folded ones: the one new
        summary covers it, so one append call does the work of all (the request file is deleted after the push)."""
        p = r.doc["payload"]
        first = p.get("first_n")
        return (
            not reset
            and lowest is not None
            and isinstance(first, int)
            and lowest <= first
            and first > last_folded()
        )

    absorbed = []
    for r in pending:
        covered = r.doc["payload"].get("last_n")
        if not reset and isinstance(covered, int) and covered <= last_folded():
            applied.append(
                r.name
            )  # the log already covers it (a killed run left the file): dropped, never appended
        elif absorbable(r):
            absorbed.append(r)
        elif not settle(r):
            return changed, applied
    last = 0 if reset else last_folded()
    rows = [x for x in valid if x["n"] > last]
    stamp = records_lock.fmt((now or (lambda: datetime.now(UTC)))())
    made = sp.lock_wait_request(rows, stamp)
    if made is None:
        for r in absorbed:  # nothing valid is left to summarise: each is settled on its own, none stays stranded
            if not settle(r):
                break
        return changed, applied
    rid, payload = made
    path = sp.write(spool_dir, sp.LOCK_WAIT, rid, stamp, payload)
    req = next(
        (r for r in sp.read_all(spool_dir)[0] if r.path == path), None
    )  # what was written, read back as the drain reads it
    if req is not None and settle(req):
        applied.extend(r.name for r in absorbed if r.name not in applied)
    return changed, applied


def fold(top, common, token, merged, drained):
    """The fold as a step of the gate: a commit of its own on the merged head, before the checks.

    Returns (head, drained): the head to check and push, and the spool's applied request files to delete after the push
    (the watchdog drain's and the fold's). Never stops the merge: a failure puts the tree back and leaves the spool."""
    spool_dir = (
        Path(drained[0])
        if drained
        else _spool_module().resolve_dir(
            None, os.environ, Path("~/.glassbox/watchdog-last-run").expanduser()
        )
    )
    try:
        changed, applied = fold_waits(top, token, spool_dir)
        if not changed:
            return merged, _joined(drained, spool_dir, applied)
        msg = "S0/records: fold the lock waits into ops/logs/lock-waits.jsonl\n\nthe summary of the local wait measure, queued in the spool and written through the append tool under the merge lock"
        identity = [
            "-c",
            f"user.name={FOLD_AUTHOR}",
            "-c",
            f"user.email={FOLD_EMAIL}",
            "-c",
            "commit.gpgsign=false",
        ]
        for step in (
            ["add", "--", *changed],
            [*identity, "commit", "-q", "-m", msg, "--", *changed],
        ):
            rc, text = git(top, *step)
            if rc:
                raise ValueError(f"git {step[0]} failed: {text}")
        head = git(top, "rev-parse", "HEAD")[1]
        if (state := dirty(top)) != "":
            raise ValueError(f"the fold left a dirty tree:\n{state}")
        return head, _joined(drained, spool_dir, applied)
    except Exception as e:  # noqa: BLE001 - the fold never stops the merge, whatever it raises
        say(
            f"the fold of the lock waits failed ({type(e).__name__}: {e}); the spool is left for the next merge"
        )
        restore_tree(top, merged)
        return merged, drained


def _joined(drained, spool_dir, applied):
    if not applied:
        return drained
    names = list(drained[1]) if drained else []
    return (drained[0] if drained else str(spool_dir)), names + applied


def run_checks(top, checks, merged, env, skipped, where=""):
    """Run `checks` one by one in `top`, each in `env`; EXIT_OK, or EXIT_RED at the first check that is red, moves HEAD off
    `merged` or leaves the tree dirty. `skipped` maps a check name to why it is not run (already said on stderr); `where`
    names the checkout when it is not the merging worktree."""
    for check in checks:
        name = f"{check['name']}{where}"
        if check["name"] in skipped:
            continue
        say(f"running {name}: {' '.join(check['argv'])}")
        status, last = run_check(top, check, env)
        signame, shown = describe_exit(status)
        if signame:
            say(f"check {name} ended by {signame} (exit status {shown})")
        else:
            say(f"check {name} exited with status {shown}")
        status = shown
        if status != 0:
            say(f"check {name} was red (exit status {status}); last lines:")
            say(last or "(no output)")
            return EXIT_RED
        if git(top, "rev-parse", "HEAD")[1] != merged:
            say(
                f"check {name} moved HEAD off the merged commit {merged}; nothing is pushed"
            )
            return EXIT_RED
        if (state := dirty(top)) != "":
            say(f"check {name} left a dirty tree; nothing is pushed:\n{state}")
            return EXIT_RED
    return EXIT_OK


def scratch_dir(prefix):
    """A new temp directory that carries the gate's marker (its signature, pid and host), so that a later gate can tell a
    directory left by a dead gate from anything else (`sweep_stale`)."""
    d = Path(tempfile.mkdtemp(prefix=prefix))
    marker = {
        "signature": GATE_SIGNATURE,
        "pid": os.getpid(),
        "host": socket.gethostname(),
    }
    (d / GATE_MARKER).write_text(json.dumps(marker), encoding="utf-8")
    return d


def sweep_stale(top):
    """Remove the scratch directories of gates that died (a SIGKILL cannot clean up after itself): only a directory whose
    name has one of SCRATCH_PREFIXES, that carries this gate's own marker (its signature, this host) and whose owner pid is
    dead by the lock tool's own rule (`records_lock.pid_alive`). Nothing is removed by name alone; a directory without the
    marker, of another host or with a live owner is left. The marker is read only when it is a regular file (not a symlink,
    FIFO, socket or device) of at most MARKER_MAX bytes, and anything odd about a directory leaves that directory: the sweep
    never raises, and says only fixed phrases, never what a marker holds. It registers and prunes no worktree (the passes are
    clones). Returns the names removed, those that are gone after the removal."""
    swept = []
    left = 0
    try:
        entries = sorted(Path(tempfile.gettempdir()).iterdir())
    except OSError:
        return swept
    for d in entries:
        try:
            if not d.name.startswith(SCRATCH_PREFIXES) or d.is_symlink():
                continue
            if not d.is_dir() or not dead_gate_marker(d):
                continue
            shutil.rmtree(d, ignore_errors=True)
            if d.exists():
                left += 1
            else:
                swept.append(d.name)
        except Exception:  # noqa: BLE001, S112 - one odd directory must not stop the sweep, or the gate
            continue
    if swept or left:
        say(
            f"swept {len(swept)} scratch directory(ies) of dead gates: {', '.join(swept) or 'none'}"
            + (f"; left {left} that could not be removed" if left else "")
        )
    return swept


def dead_gate_marker(d):
    """True when `d` carries this gate's marker, of this host, naming a pid that is dead. Reads the marker only as a regular
    file of at most MARKER_MAX bytes, opened without following a symlink or blocking; False for anything else."""
    marker = d / GATE_MARKER
    st = os.lstat(marker)
    if not stat.S_ISREG(st.st_mode) or st.st_size > MARKER_MAX:
        return False
    fd = os.open(marker, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        raw = f.read(MARKER_MAX + 1)
    if len(raw) > MARKER_MAX:
        return False
    doc = json.loads(raw.decode("utf-8"))
    if not isinstance(doc, dict):
        return False
    pid = doc.get("pid")
    return (
        doc.get("signature") == GATE_SIGNATURE
        and doc.get("host") == socket.gethostname()
        and type(pid) is int
        and 1 < pid < 2**31
        and not records_lock.pid_alive(pid)
    )


def clone_into(top, path, refspecs):
    """A separate clone of `top`'s objects and the refs in `refspecs`, in `path` (S0/WP24-R1): its git directory is its own, so
    nothing a check runs there can resolve the real repository's lock, queue or spool through the git common directory. It is
    made by `git init` and a fetch (a local, copying one), never by `git worktree add`. Returns (status, output)."""
    rc, out = git(top, "init", "-q", str(path))
    if rc:
        return rc, out
    return git(
        path,
        "fetch",
        "-q",
        "--no-tags",
        "--upload-pack=git -c uploadpack.allowAnySHA1InWant=true upload-pack",
        str(top),
        *refspecs,
    )


def fresh_checkout_run(top, checks, merged, env, skipped):
    """The checks again, in a separate clone holding the merged commit, checked out detached, removed after the run
    (S0/WP24-R1): a file that is ignored or untracked in the merging worktree cannot make a check pass here, and no check
    shares the real repository's git directory. The clean-tree and unchanged-HEAD rules of `run_checks` apply to it too."""
    parent = scratch_dir("glassbox-gate-fresh-")
    path = parent / "tree"
    try:
        rc, out = clone_into(top, path, [merged, "+refs/remotes/*:refs/remotes/*"])
        if rc == 0:
            rc, out = git(path, "checkout", "-q", "--detach", merged)
        if rc:
            say(f"the fresh clone could not be made:\n{out}")
            return EXIT_USAGE
        say(f"the checks again, in a fresh clone of {merged}")
        return run_checks(path, checks, merged, env, skipped, " (fresh checkout)")
    finally:
        shutil.rmtree(parent, ignore_errors=True)


def fresh_pass_required(args):
    """True for every real run, whatever its flags: only `--checks-file` (tests) can make the two-pass design optional, and
    then `--with-fresh-checkout` asks for it again."""
    return args.checks_file is None or args.with_fresh_checkout


def in_built_env(fn):
    """Call `fn(env, skipped)` with the checks' built environment and a HOME made for the call and removed after it. Names
    on stderr what CI runs that the gate does not, and the link check when it cannot run."""
    for key, why in CI_ONLY.items():
        say(f"CI only, not run here: {key} ({why})")
    parent = scratch_dir(
        "glassbox-gate-home-"
    )  # the marker sits beside HOME, so that HOME itself stays empty
    home = parent / "home"
    home.mkdir()
    try:
        env = scrubbed_env(home)
        skipped = {}
        if why := link_check_skip(env):
            skipped[LINK_CHECK] = why
            say(f"{LINK_CHECK}: not run ({why})")
        return fn(env, skipped)
    finally:
        shutil.rmtree(parent, ignore_errors=True)


def verify(top, args, merged, checks):
    """S0/WP24-R1, under the lock: the verdict. A real run (`fresh_pass_required`) runs the checks only in a fresh checkout of
    `merged`; a test-mode run without `--with-fresh-checkout` runs them in the merging worktree, as it always did."""
    if fresh_pass_required(args):
        return in_built_env(
            lambda env, skipped: fresh_checkout_run(top, checks, merged, env, skipped)
        )
    return in_built_env(
        lambda env, skipped: run_checks(top, checks, merged, env, skipped)
    )


def early_pass(args, top, run=None):
    """S0/WP24-R1, before the lock: an early local signal and not a verdict. The branches as given are merged onto the local
    view of `<remote>/<base>` (no fetch) in a scratch clone of their own, removed after the run whatever its end, and the
    checks of the tier run there in the built environment. A red check is EXIT_RED, named, and the gate stops before the lock
    is taken; a pass decides nothing, the fresh pass under the lock still runs every check. Anything that stops the setup (no
    such ref, a conflict) is said and skipped: the locked run reports it as it always did."""
    if not fresh_pass_required(args):
        return EXIT_OK
    remote, base = args.remote, args.base
    base_ref = f"refs/remotes/{remote}/{base}"
    for branch in args.branches:
        if git(top, "rev-parse", "-q", "--verify", f"refs/heads/{branch}^{{commit}}")[
            0
        ]:
            say(f"no early pass: no such local branch {branch}")
            return EXIT_OK
    if git(top, "rev-parse", "-q", "--verify", f"{base_ref}^{{commit}}")[0]:
        say(f"no early pass: no {remote}/{base} here")
        return EXIT_OK
    parent = scratch_dir("glassbox-gate-early-")
    path = parent / "tree"
    try:
        # a separate clone: the base as the local view has it, and the named branches, under refs of its own
        wants = [f"{base_ref}:{base_ref}"] + [
            f"refs/heads/{b}:refs/gate/{i}" for i, b in enumerate(args.branches)
        ]
        rc, out = clone_into(top, path, wants)
        if rc == 0:
            rc, out = git(path, "checkout", "-q", "--detach", base_ref)
        if rc:
            say(f"no early pass: the scratch clone could not be made:\n{out}")
            return EXIT_OK
        identity = [
            "-c",
            f"user.name={FOLD_AUTHOR}",
            "-c",
            f"user.email={FOLD_EMAIL}",
            "-c",
            "commit.gpgsign=false",
        ]
        for i, branch in enumerate(args.branches):
            rc, out = git(
                path,
                *identity,
                "merge",
                "--no-ff",
                "-m",
                args.message,
                f"refs/gate/{i}",
            )
            if rc:
                git(path, "merge", "--abort")
                say(f"no early pass: the merge of {branch} does not go through here")
                return EXIT_OK
        merged = git(path, "rev-parse", "HEAD")[1]
        paths = diff_paths(path, remote, base, merged)
        tier, checks = choose_checks(
            path, remote, base, checks_for(args.checks_file), paths
        )
        if run is not None:
            run.tier = tier
        say(
            f"the early pass, before the lock: the checks of tier {tier} on the merge in a scratch clone"
        )
        code = in_built_env(
            lambda env, skipped: run_checks(
                path, checks, merged, env, skipped, " (early pass)"
            )
        )
        if code == EXIT_RED:
            sha = git(top, "rev-parse", base_ref)[1]
            say(
                f"early pass on {remote}/{base} {sha}: a stale local view can give a false red: git fetch first"
            )
        return code
    finally:
        shutil.rmtree(parent, ignore_errors=True)


def merge_upstream(top, remote, base):
    """Bring `<remote>/main` into the base first when it has commits the base lacks: governance reaches `main` by the chief
    engineer's merge, and the sessions read `dev`. A commit of its own, checked and pushed with the units (a red check
    pushes neither). A `main` that does not merge cleanly is aborted, said, and left to a person; the units still merge.
    No `main` on the remote, or a `main` already in the base: nothing. (A base of `main` never gets here: the parser
    refuses `--base main` before the lock.)"""
    ref = f"refs/remotes/{remote}/{UPSTREAM}"
    if git(top, "rev-parse", "-q", "--verify", f"{ref}^{{commit}}")[0]:
        return
    if git(top, "merge-base", "--is-ancestor", ref, "HEAD")[0] == 0:
        return
    sha = git(top, "rev-parse", ref)[1]
    rc, out = git(
        top, "merge", "--no-ff", "-m", f"{UPSTREAM_SUBJECT} at {sha[:12]}", ref
    )
    if rc:
        if git(top, "rev-parse", "-q", "--verify", "MERGE_HEAD")[0] == 0:
            git(top, "merge", "--abort")
        say(
            f"{UPSTREAM} does not merge into {base} cleanly at {sha[:12]}; skipped, the units merge without it, a person "
            f"resolves it:\n{tail(out)}"
        )
        return
    say(
        f"{UPSTREAM} into {base}: merged {remote}/{UPSTREAM} at {sha[:12]} first, as a commit of its own"
    )


def fast_forward_main_checkout(top, base, merged):
    """After a push: the sessions read settings and role files from the repository's main checkout, so bring it to the
    pushed commit when it is on the base branch and the update cannot touch work there. `git merge --ff-only`: never a
    merge commit, a rebase or a reset; git itself refuses when an uncommitted edit would be overwritten, and keeps the
    others. Any other state is left as it is and said. A gate run from the main checkout itself has nothing to do.
    The push has happened: nothing here may change the gate's exit or hide the pushed sha, so any failure is one line.
    The merge runs the checkout's own hooks (post-merge), while the lock is held, so it is stopped at FF_TIMEOUT."""
    try:
        _fast_forward_main_checkout(top, base, merged)
    except Exception as e:  # noqa: BLE001 - after the push: said, never raised
        say(f"main checkout: not fast-forwarded ({type(e).__name__}); pull it yourself")


def _ff_merge(main, merged):
    """`git merge --ff-only` in the main checkout, in a session of its own so a hung hook and its children are killed at
    FF_TIMEOUT; output to a file, not a pipe, so a child left holding it cannot block the read. None on a timeout."""
    with tempfile.TemporaryFile() as out:
        p = subprocess.Popen(
            ["git", "merge", "--ff-only", "-q", merged],
            cwd=str(main),
            stdout=out,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            rc = p.wait(timeout=FF_TIMEOUT)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            return None
        out.seek(0)
        return rc, out.read().decode("utf-8", errors="replace").strip()


def _fast_forward_main_checkout(top, base, merged):
    common = Path(
        git(top, "rev-parse", "--path-format=absolute", "--git-common-dir")[1]
    )
    main = common.parent
    if common.name != ".git" or main.resolve() == Path(top).resolve():
        return
    branch = git(main, "symbolic-ref", "-q", "HEAD")[1]
    if branch != f"refs/heads/{base}":
        say(
            f"main checkout: not fast-forwarded, it is on {branch or 'a detached HEAD'}, not {base}; pull it yourself"
        )
        return
    result = _ff_merge(main, merged)
    if result is None:
        say(
            f"main checkout: not fast-forwarded cleanly, stopped after {FF_TIMEOUT} s (a hook of its own hung); check it yourself"
        )
        return
    rc, out = result
    if rc:
        say(
            f"main checkout: not fast-forwarded (its work would be touched); pull it yourself:\n{tail(out)}"
        )
        return
    say(f"main checkout: fast-forwarded to {merged[:12]}")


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
    merge_upstream(top, remote, base)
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
        args.fold_lock_waits
    ):  # only the stand-up's records merge: never the per-merge path (S0/WP22-R5)
        merged, drained = fold(top, common, token, merged, drained)
    if (
        paths and merged != drained_from
    ):  # the drain's and the fold's paths (inbox files, the lock-waits log) are classified with the merge's
        paths = diff_paths(top, remote, base, merged)
    tier, checks = choose_checks(top, remote, base, checks_for(args.checks_file), paths)
    if run is not None:
        run.tier = tier
    if (code := verify(top, args, merged, checks)) != EXIT_OK:
        return code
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
    fast_forward_main_checkout(top, base, merged)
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
    p.add_argument(
        "--fold-lock-waits",
        action="store_true",
        help="also fold the local lock-wait measure into ops/logs/lock-waits.jsonl (the stand-up's records merge, every "
        "two hours; a merge without it folds nothing and makes no summary commit)",
    )
    p.add_argument(
        "--with-fresh-checkout",
        action="store_true",
        help="for the tests only: a run with --checks-file skips the fresh-checkout re-run unless this is given; a real run always makes it",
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
        try:
            sweep_stale(top)
        except Exception:  # noqa: BLE001 - a failed sweep warns and never stops a gate
            say("the sweep of stale scratch directories failed; going on without it")
        if (code := early_pass(args, top, run)) != EXIT_OK:
            return code
        code = EXIT_USAGE
        run.started = time.monotonic()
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
