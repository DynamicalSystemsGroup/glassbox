#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml==6.0.3"]
# ///
"""The watchdog: a mechanical check, run at all times, so that silence is never read as health.

It reads the records and the limits file, and stamps its last run only when every check completed. It takes no merge lock
and commits nothing (S0/WP22-R4): its heartbeat, its local failure line and its notification are local and immediate, and
its record for the repository is a request in a spool (org/tools/recordslib/spool.py) that the merge gate commits at its
next merge (`--drain-spool`, run by the gate on the merged tree). Specification: org/signals.yaml (`watchdog`),
org/PROTOCOL.md section 13, ops/work-packages/S0/WP1a-scope-of-work.md (R8, R9, R12, R13),
ops/work-packages/S0/WP22-scope-of-work.md (R3, R4).

Run by a launchd user agent as `uv run --script --locked --offline watchdog.py --sync` from a dedicated clean worktree of
dev (`--sync` fetches and fast-forwards that worktree, a git call that needs no lock). `--commit` and `--push` are still
accepted, as no-ops with a note on stderr, because an installed agent may pass them.

Order of a run: read the records and run the checks; the moment they finish stamp the heartbeat, queue each entry raised or
escalated as a `watchdog-entry` request, and notify (nothing in between can wait on another party). A failed run writes
its failure the same way (the local watchdog-failures.log line, the `watchdog-failed` request) and notifies at once.

Entries: one per check (source watchdog, kind escalation, refs ["watchdog:<check>"]), updated in place, never a second
one for the same check while it is open. For that the run reads the open entries of ops/inbox/chief-engineer.yaml in its
worktree and the requests already queued. The entry's text carries the check, the age of the oldest offender and `count N`,
N being the notification steps (gates.watchdog_notify_hours) reached. A request is written only when an entry is raised or
reaches its next step; between steps a run changes nothing. A missing register-auditor exception is copied the same way,
as a request for the ACE's inbox. The drain applies a request by its check ref: an open item with that ref is updated in
place only when the request's count is greater, else nothing changes, so applying twice is one entry.

The spool is a per-user directory beside the heartbeat (`--spool-dir`, else GLASSBOX_SPOOL_DIR, else `spool/` next to
`--state-file`), never inside the repository. When its oldest request is older than gates.gate_pm_silent_hours (nobody is
merging) the run says so locally, once per notification step, with the count and the age; it writes nothing to the
repository.

CI (S0/WP24-R3): each run reads the `ci` workflow's runs on dev once, with `gh` (bounded by GH_TIMEOUT, failing safe). `ci-red`
is raised when the red streak (from the first failing run back to the last success) is older than alarms.dev_red_hours and
no dev-red alarm is open: one alarm item for the ACE's inbox (pile now), never the chief engineer's. `ci-unreadable` is
raised at the next run after any read that fails, and is never green.

Gate PM activity is the latest commit touching ops/inbox/ACE.yaml that the watchdog did not make (the gate's drain commit
carries the watchdog's identity, AUTHOR); a stamp committed by someone else is indistinguishable from the gate PM's (the
known limitation of the kill test). Work is moving if any commit other than the watchdog's, or any worklog line, is newer
than gates.moving_hours.

`--check-heartbeat` is the stand-up's check, not a watchdog run: it prints whether the heartbeat is fresh, stale or
missing (older than HEARTBEAT_PERIODS periods of cadence.watchdog) and appends one alarm (source watchdog, kind alarm, ref
watchdog:heartbeat-stale, pile now) to ops/inbox/ACE.yaml, never a second while one is open; it edits the file on disk and
leaves the commit to the round. It reads the local heartbeat file, never the spool.
Every git call has a timeout (GIT_TIMEOUT), so a hung fetch fails the run loudly.
"""

import argparse
import contextlib
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml


def _load_spool():
    """The one spool module (org/tools/recordslib/spool.py), loaded by path: this file runs as a `uv run --script`."""
    path = Path(__file__).resolve().parent.parent / "recordslib" / "spool.py"
    spec = importlib.util.spec_from_file_location("glassbox_spool", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("glassbox_spool", mod)
    spec.loader.exec_module(mod)
    return mod


spool = _load_spool()


def _load_redact():
    """The shared redaction (org/tools/redact.py), loaded by path like the spool."""
    path = Path(__file__).resolve().parent.parent / "redact.py"
    spec = importlib.util.spec_from_file_location("glassbox_redact", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("glassbox_redact", mod)
    spec.loader.exec_module(mod)
    return mod


redact = _load_redact()

AUTHOR = "glassbox-watchdog"
AUTHOR_EMAIL = "glassbox-watchdog@localhost"
ENTRY = "watchdog-entry"  # the kind of request this file writes and applies
SPOOL_NOTICE = (
    "spool-stale"  # the check name of the local notice for a spool nobody has drained
)
NOTICE_STATE = (
    "watchdog-spool-notified"  # beside the heartbeat: the step of the last spool notice
)
HEARTBEAT_STALE = "heartbeat-stale"
HEARTBEAT_PERIODS = 2  # the stand-up check: a heartbeat older than this many watchdog periods is an alarm
DEFAULT_STEPS = [0, 4, 24]
FAILED = "watchdog-failed"
GIT_TIMEOUT = 120  # seconds, for every git call
GH_TIMEOUT = 60  # seconds, for the one `gh` call that reads CI
CI_RED = "ci-red"
CI_UNREADABLE = "ci-unreadable"
GH_RUN_LIST = [
    "gh",
    "run",
    "list",
    "--branch",
    "dev",
    "--workflow",
    "ci",
    "--json",
    "databaseId,headSha,status,conclusion,createdAt,updatedAt",
    "--limit",
    "50",
]
GIT = "/usr/bin/git" if os.path.exists("/usr/bin/git") else "git"
OSASCRIPT = "/usr/bin/osascript"
CE = "ops/inbox/chief-engineer.yaml"
ACE = "ops/inbox/ACE.yaml"


class WatchdogError(Exception):
    pass


# ---------------------------------------------------------------- time ----------------------------------------------
def parse_ts(v):
    if isinstance(v, datetime):
        return v.replace(tzinfo=UTC) if v.tzinfo is None else v.astimezone(UTC)
    if not isinstance(v, str):
        # callers catch ValueError for every bad timestamp
        raise ValueError(f"not a timestamp: {v!r}")  # noqa: TRY004
    for fmt in (
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%MZ",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
    ):
        try:
            return datetime.strptime(v, fmt).replace(tzinfo=UTC)
        except ValueError:
            pass
    raise ValueError(f"not a timestamp: {v!r}")


def iso(dt):
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def hours(delta):
    return delta.total_seconds() / 3600.0


def interval_hours(text, cadence, _depth=0):
    """A cadence value of ops/limits.yaml, in hours: hourly, daily, weekly, every N hours or minutes, each <other cadence>."""
    t = str(text).strip().lower()
    if t == "hourly":
        return 1
    if t == "daily":
        return 24
    if t == "weekly":
        return 168
    m = re.match(r"every\s+(\d+(?:\.\d+)?)\s+(hours?|minutes?)\Z", t)
    if m:
        n = float(m.group(1))
        n = n if m.group(2).startswith("hour") else n / 60.0
        return int(n) if n == int(n) else n
    if t == "each reporting window" and _depth == 0 and "reporting_window" in cadence:
        return interval_hours(cadence["reporting_window"], cadence, 1)
    raise WatchdogError(f"cannot read the cadence {text!r}")


# ---------------------------------------------------------------- reading -------------------------------------------
def read_yaml(path):
    try:
        with open(path) as f:
            return yaml.safe_load(f)
    except (OSError, yaml.YAMLError) as e:
        raise WatchdogError(
            f"cannot read {path}: {str(e).splitlines()[0] if str(e) else type(e).__name__}"
        )


def read_jsonl(path):
    out = []
    try:
        with open(path) as f:
            for n, line in enumerate(f, 1):
                if line.strip():
                    try:
                        out.append(json.loads(line))
                    except ValueError as e:
                        raise WatchdogError(f"cannot read {path} line {n}: {e}")
    except OSError as e:
        raise WatchdogError(f"cannot read {path}: {e}")
    return out


def load_limits(path):
    doc = read_yaml(path)
    try:
        g, a, c, h = doc["gates"], doc["alarms"], doc["cadence"], doc["human"]
        for k in (
            "queue_max_hours",
            "gate_pm_silent_hours",
            "moving_hours",
            "latency_target_hours",
            "watchdog_notify_hours",
        ):
            g[k]
        a["alarm_open_hours"], a["dev_red_hours"]
        c["register_audit"], h["chief_engineer_silent_days"]
    except (KeyError, TypeError):
        raise WatchdogError(f"the limits file {path} lacks a key the checks read")
    return doc


# ---------------------------------------------------------------- git -----------------------------------------------
def git(root, *args, check=True):
    try:
        r = subprocess.run(
            [GIT, *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise WatchdogError(
            "git {} timed out after {} s".format(" ".join(args[:2]), GIT_TIMEOUT)
        ) from None
    except OSError as e:
        raise WatchdogError(f"git could not run: {e}") from e
    if check and r.returncode != 0:
        raise WatchdogError(
            "git {} failed: {}".format(
                " ".join(args[:2]), r.stderr.strip() or r.stdout.strip()
            )
        )
    return r.stdout.strip() if check else r


def commits(root, *paths):
    """(time, author) of each commit reachable from HEAD, newest first by time, optionally limited to paths."""
    args = ["log", "--format=%ct%x09%an"]
    if paths:
        args += ["--"] + list(paths)
    out = git(root, *args)
    res = []
    for line in out.splitlines():
        t, a = line.split("\t", 1)
        res.append((datetime.fromtimestamp(int(t), UTC), a))
    return sorted(res, key=lambda x: x[0], reverse=True)


def last_not_ours(root, *paths):
    for t, a in commits(root, *paths):
        if a != AUTHOR:
            return t
    return None


# ---------------------------------------------------------------- notification --------------------------------------
def default_notify_argv(title, message):
    def q(s):
        return str(s).replace("\\", "\\\\").replace('"', '\\"')

    return [
        OSASCRIPT,
        "-e",
        f'display notification "{q(message)}" with title "{q(title)}"',
    ]


def notify(prefix, title, message):
    """Send one desktop notification; prefix is the injectable command (it receives title and message), or None for the
    host's own notifier. Returns whether it was sent; a failed notification never stops a run."""
    argv = (
        list(prefix) + [title, message]
        if prefix
        else default_notify_argv(title, message)
    )
    try:
        r = subprocess.run(
            argv, capture_output=True, text=True, timeout=30, check=False
        )
        if r.returncode != 0:
            print(f"notification failed: {r.stderr.strip()}", file=sys.stderr)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError) as e:
        print(f"notification failed: {e}", file=sys.stderr)
        return False


# ---------------------------------------------------------------- checks --------------------------------------------
@dataclass
class Finding:
    check: str
    detail: str
    age_h: float
    n: int = 1
    # the inbox the entry is queued for, and the item fields beyond the escalation's (the ci-red alarm's kind and pile)
    file: str = CE
    extra: dict | None = None


def mentions(item, key):
    pat = re.compile(r"(?<![\w-])" + re.escape(key) + r"(?![\w-])")
    return bool(pat.search(str(item.get("text", "")))) or any(
        pat.search(str(r)) for r in item.get("refs") or []
    )


def items_of(doc, what):
    items = (doc or {}).get("items")
    if items is None:
        return []
    if not isinstance(items, list):
        raise WatchdogError(f"{what} has no list of items")
    return items


def read_ci(root):
    """CI's runs of the `ci` workflow on dev, newest first, as `gh` lists them: (runs, None), or (None, why) when they
    cannot be read (no gh, an error, a timeout, output that is not a list of runs). Reads no token and prints none; the
    directory of git is appended to gh's PATH because the launchd agent's PATH is the uv directory alone."""
    path = os.environ.get("PATH", "")
    git_dir = os.path.dirname(GIT)
    if git_dir and git_dir not in path.split(os.pathsep):
        path = path + os.pathsep + git_dir if path else git_dir
    try:
        r = subprocess.run(
            GH_RUN_LIST,
            cwd=str(root),
            env=dict(os.environ, PATH=path),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=GH_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None, f"gh timed out after {GH_TIMEOUT} s"
    except OSError:
        return None, "gh is absent or could not run"
    # gh's own words (stderr) are never kept: they are committed to a public repository
    if r.returncode != 0:
        return None, f"gh exited with status {r.returncode}"
    try:
        runs = json.loads(r.stdout)
    except ValueError:
        return None, "gh printed text that is not JSON"
    if not isinstance(runs, list):
        return None, "gh printed JSON that is not a list of runs"
    try:
        for run in runs:
            for k in ("databaseId", "headSha", "status", "conclusion", "updatedAt"):
                run[k]
            parse_ts(run["updatedAt"])
        # newest first, by creation time and then run id, whatever order gh lists them in
        runs.sort(
            key=lambda run: (parse_ts(run["createdAt"]), int(run["databaseId"])),
            reverse=True,
        )
    except (ValueError, KeyError, TypeError):
        return None, "gh printed runs that lack the fields the check reads"
    return runs, None


# The one classification of a run's conclusion (S0/WP24, the ACE's ruling). Anything else is unknown: ignored for the
# streak, and named in the ci-unreadable entry. U3's reader (org/tools/recordslib/ci_status.py) imports these.
CONCLUSION_RED = frozenset(
    {"failure", "timed_out", "startup_failure", "action_required"}
)
CONCLUSION_GREEN = frozenset({"success"})
CONCLUSION_NEITHER = frozenset({"cancelled", "skipped", "neutral", "stale"})


def red_streak(runs):
    """(streak, unknown): the red runs from the newest completed one back to the last green one, newest first, and
    whether a completed run of an unknown conclusion was passed on the way. Pending runs and runs of a NEITHER or an
    unknown conclusion neither clear nor extend a red. The streak is empty when the newest classified run is green."""
    streak, unknown = [], False
    for run in runs:
        if run["status"] != "completed":
            continue
        conclusion = run["conclusion"]
        # from outside: a value that is not a string is unknown, never a crash
        if not isinstance(conclusion, str):
            unknown = True
            continue
        if conclusion in CONCLUSION_NEITHER:
            continue
        if conclusion in CONCLUSION_GREEN:
            break
        if conclusion in CONCLUSION_RED:
            streak.append(run)
        else:
            unknown = True
    return streak, unknown


class Records:
    """What the checks read, read once."""

    def __init__(self, root, limits, now):
        self.root, self.limits, self.now = Path(root), limits, now
        self.g, self.a, self.c, self.h = (
            limits["gates"],
            limits["alarms"],
            limits["cadence"],
            limits["human"],
        )
        self.ace = items_of(read_yaml(self.root / ACE), ACE)
        self.ce_doc = read_yaml(self.root / CE)
        self.ce = items_of(self.ce_doc, CE)
        logs = self.root / "ops" / "logs"
        self.alarms = read_jsonl(logs / "alarms.jsonl")
        self.register = read_jsonl(logs / "register.jsonl")
        self.channel = read_jsonl(logs / "channel.jsonl")
        self.worklog = read_jsonl(logs / "worklog.jsonl")
        # the lines the readers skip, counted once per run per file, here and not in each reader (S0/WP24-U11)
        self.unreadable = {
            name: sum(1 for line in lines if _when(line) is None)
            for name, lines in (
                ("alarms", self.alarms),
                ("channel", self.channel),
                ("worklog", self.worklog),
                ("register", self.register),
            )
        }
        self._moving = None
        self._ci = None

    def ci(self):
        """(runs, None) or (None, why), read once per run."""
        if self._ci is None:
            self._ci = read_ci(self.root)
        return self._ci

    def age(self, ts):
        return hours(self.now - parse_ts(ts))

    def open_alarms(self):
        # a line that is not a record, or has no readable ts, is skipped (S0/WP24-U11)
        alarms = [r for r in self.alarms if _when(r) is not None]
        closed = {r.get("closes") for r in alarms if r.get("state") == "closed"}
        return [
            r for r in alarms if r.get("state") == "open" and r.get("id") not in closed
        ]

    def moving(self):
        if self._moving is None:
            stamps = []
            last = last_not_ours(self.root)
            if last:
                stamps.append(last)
            stamps += [w for w in map(_when, self.worklog) if w is not None]
            self._moving = (
                bool(stamps) and hours(self.now - max(stamps)) <= self.g["moving_hours"]
            )
        return self._moving


def check_inbox_stale(r):
    old = [
        (r.age(i["ts"]), i)
        for i in r.ace
        if i.get("pile") == "queue" and i.get("state") == "open"
    ]
    old = [(a, i) for a, i in old if a > r.g["queue_max_hours"]]
    if not old:
        return None
    a, i = max(old, key=lambda x: x[0])
    return Finding(
        "inbox-stale",
        f"{len(old)} item(s) in the ACE's queue pile older than "
        f"{r.g['queue_max_hours']} h; oldest {i['id']}",
        a,
        len(old),
    )


def check_alarm_stale(r):
    stale = []
    for al in r.open_alarms():
        a = r.age(al["ts"])
        if a > r.a["alarm_open_hours"]:
            reached = any(
                i.get("pile") == "now" and mentions(i, al["id"]) for i in r.ace
            )
            if not reached:
                stale.append((a, al["id"]))
    if not stale:
        return None
    return Finding(
        "alarm-stale",
        f"{len(stale)} open alarm(s) older than {r.a['alarm_open_hours']} h "
        f"not in the ACE's now pile: {', '.join(i for _, i in stale)}",
        max(a for a, _ in stale),
        len(stale),
    )


def gate_pm_last(r):
    return last_not_ours(r.root, ACE)


def check_gate_pm_silent(r):
    if not r.moving():
        return None
    last = gate_pm_last(r)
    limit = r.g["gate_pm_silent_hours"]
    if last is None:
        return Finding(
            "gate-pm-silent",
            f"work is moving and no commit has ever touched {ACE}",
            0.0,
        )
    a = hours(r.now - last)
    if a <= limit:
        return None
    return Finding(
        "gate-pm-silent",
        f"work is moving and no commit has touched {ACE} for {a:.1f} h (limit {limit} h; last {iso(last)})",
        a,
    )


def missing_from_ace(r):
    """Sources addressed to the ACE and older than the latency target that are not in its inbox: (kind, key, text, record)."""
    lat = r.g["latency_target_hours"]
    out = []
    for al in r.open_alarms():
        if r.age(al["ts"]) > lat and not any(mentions(i, al["id"]) for i in r.ace):
            out.append(("alarm", al["id"], "alarm {}".format(al["id"]), al))
    for e in r.register:
        if not isinstance(e, dict) or _when(e) is None:  # a malformed line is skipped
            continue
        if (
            e.get("decision") == "audit-exception"
            and r.age(e["ts"]) > lat
            and not any(mentions(i, e["ts"]) for i in r.ace)
        ):
            out.append(
                (
                    "audit-exception",
                    e["ts"],
                    "register audit exception of {}".format(e["ts"]),
                    e,
                )
            )
    for p in r.channel:
        if _when(p) is None:  # a malformed line is skipped
            continue
        to = p.get("to")
        to = [to] if isinstance(to, str) else (to or [])
        if (
            p.get("topic") == "blocker"
            and "ACE" in to
            and r.age(p["ts"]) > lat
            and not any(mentions(i, p["ts"]) for i in r.ace)
        ):
            out.append(
                (
                    "escalation",
                    p["ts"],
                    "blocker post of {} from {}".format(p["ts"], p.get("from")),
                    p,
                )
            )
    return out


def check_inbox_incomplete(r):
    miss = missing_from_ace(r)
    if not miss:
        return None
    return Finding(
        "inbox-incomplete",
        f"{len(miss)} event(s) addressed to the ACE not in its inbox after "
        f"{r.g['latency_target_hours']} h: {'; '.join(m[2] for m in miss)}",
        max(r.age(m[3]["ts"]) for m in miss),
        len(miss),
    )


def _when(entry):
    """The entry's `ts` as a time, or None when it is not a record or has no ts, or one that cannot be read."""
    if not isinstance(entry, dict):
        return None
    try:
        return parse_ts(entry.get("ts"))
    except ValueError:
        return None


def check_audit_missed(r):
    if not r.moving():
        return None
    interval = interval_hours(r.c["register_audit"], r.c)
    # a PM approval older than the cadence that no audit entry cites in `corrects` (the register's own citation, S0/WP24-R5)
    entries = [
        e for e in r.register if isinstance(e, dict)
    ]  # a malformed line is skipped, not read
    cited = {
        e["corrects"]
        for e in entries
        if isinstance(e.get("corrects"), str)
        and (
            e.get("by") == "auditor"
            or e.get("decision") in ("audit-exception", "audit-held")
        )
    }
    unaudited = []  # (ts as a time, the entry's ts)
    for e in entries:
        when = _when(e)
        if (
            e.get("by") == "PM"
            and e.get("decision") == "approved"
            and when is not None
            and e["ts"] not in cited
            and hours(r.now - when) > interval
        ):
            unaudited.append((when, e["ts"]))
    if unaudited:
        oldest = min(unaudited)
        return Finding(
            "audit-missed",
            f"work is moving and {len(unaudited)} PM approval(s) older than {interval} h have no audit entry citing them; oldest {oldest[1]}",
            hours(r.now - oldest[0]),
            len(unaudited),
        )
    runs = [
        when
        for when in (_when(e) for e in entries if e.get("by") == "auditor")
        if when is not None
    ]
    if runs:
        a = hours(r.now - max(runs))
        if a <= interval:
            return None
        return Finding(
            "audit-missed",
            f"work is moving and no register audit ran for {a:.1f} h (cadence {interval} h)",
            a,
        )
    return Finding(
        "audit-missed",
        f"work is moving and no register audit has run (cadence {interval} h)",
        0.0,
    )


def check_chief_engineer_waiting(r):
    limit = r.h["chief_engineer_silent_days"] * 24
    waiting = []
    for i in r.ce:
        if i.get("source") == "watchdog" or i.get("state") not in ("open", "delegated"):
            continue
        blocks = i.get("kind") == "gate" or any(
            str(x).startswith("gate:") for x in i.get("refs") or []
        )
        a = r.age(i["ts"])
        if blocks and a > limit:
            waiting.append((a, i["id"]))
    if not waiting:
        return None
    a, iid = max(waiting)
    return Finding(
        "chief-engineer-waiting",
        f"{len(waiting)} phase-blocking item(s) have waited longer than "
        f"{r.h['chief_engineer_silent_days']} days; oldest {iid}",
        a,
        len(waiting),
    )


def check_ci_red(r):
    """A pass certifies: CI's latest completed run on dev is green, or it has been red for no longer than
    alarms.dev_red_hours, or an open dev-red alarm already says so (or CI could not be read: ci-unreadable says that)."""
    runs, _why = r.ci()
    if runs is None or any(a.get("trigger") == "dev-red" for a in r.open_alarms()):
        return None
    streak, _unknown = red_streak(runs)
    if not streak:
        return None
    # the red began when the first failing run of the streak completed
    age = hours(r.now - parse_ts(streak[-1]["updatedAt"]))
    if age <= r.a["dev_red_hours"]:
        return None
    newest = streak[0]
    return Finding(
        CI_RED,
        f"CI on dev is red: run {newest['databaseId']} at commit {newest['headSha']}, "
        f"{len(streak)} run(s) red since {iso(parse_ts(streak[-1]['updatedAt']))}",
        age,
        len(streak),
        ACE,
        {"kind": "alarm", "pile": "now"},
    )


def check_ci_unreadable(r):
    """A pass certifies: CI's result on dev was read in this run and every run it counted had a recognised conclusion.
    Never passes on a read that failed."""
    runs, why = r.ci()
    if runs is not None:
        if not red_streak(runs)[1]:
            return None
        return Finding(
            CI_UNREADABLE,
            "CI on dev has an unrecognised CI conclusion, ignored for the streak; the classes are CONCLUSION_RED, "
            "CONCLUSION_GREEN and CONCLUSION_NEITHER in org/tools/scheduled/watchdog.py",
            0.0,
        )
    return Finding(
        CI_UNREADABLE,
        f"CI on dev could not be read ({why}); only the merge gate reads it until this clears",
        0.0,
    )


def _unreadable_check(name):
    """The check that says how many lines of one log the readers skipped: a fixed phrase, no line content (S0/WP24-U11).
    Queued like every other finding, as an escalation for the chief engineer's inbox."""

    def check(r):
        n = r.unreadable[name]
        if not n:
            return None
        return Finding(
            f"unreadable-{name}", f"{name}: {n} unreadable line(s) skipped", 0.0, n
        )

    check.__name__ = f"check_unreadable_{name}"
    return check


CHECKS = [
    check_inbox_stale,
    check_alarm_stale,
    check_gate_pm_silent,
    check_inbox_incomplete,
    check_audit_missed,
    check_chief_engineer_waiting,
    check_ci_red,
    check_ci_unreadable,
    *(_unreadable_check(n) for n in ("alarms", "channel", "worklog", "register")),
]


def run_checks(rec):
    """Every check on its own: one that raises becomes a single finding naming it (never the exception or the records'
    content), and the others and the heartbeat still run (S0/WP24-U6)."""
    out = []
    for c in CHECKS:
        try:
            f = c(rec)
        except Exception:  # noqa: BLE001 - any failure of one check is contained, whatever it is
            name = c.__name__.removeprefix("check_").replace("_", "-")
            f = Finding(
                name,
                f"the {name} check could not run on the records as they stand; read the records it reads",
                0.0,
            )
        if f:
            out.append(f)
    return out


# ---------------------------------------------------------------- entries -------------------------------------------
class Pending:
    """File texts as they will be written; nothing touches the disk until `write`."""

    def __init__(self, root):
        self.root = Path(root)
        self.texts = {}
        self.originals = {}

    def text(self, rel):
        if rel not in self.texts:
            try:
                self.originals[rel] = self.texts[rel] = (self.root / rel).read_text()
            except OSError as e:
                raise WatchdogError(f"cannot read {rel}: {e}")
        return self.texts[rel]

    def items(self, rel):
        return items_of(yaml.safe_load(self.text(rel)), rel)

    def dirty(self):
        return [p for p in self.texts if self.texts[p] != self.originals[p]]

    def write_item(self, rel, item):
        """Append the item, or replace the one with its id, in place; the rest of the file is untouched.

        Every string of the item is redacted first: an error or a lock holder's description carries paths and a host name
        that must not enter a committed inbox."""
        item = redact.redact_json(item, self.root)
        text = self.text(rel)
        block = yaml.safe_dump([item], sort_keys=False, width=120, allow_unicode=True)
        lines = text.splitlines(keepends=True)
        start = next(
            (
                n
                for n, l in enumerate(lines)
                if l.startswith("- id: " + item["id"])
                and l.strip() == "- id: " + item["id"]
            ),
            None,
        )
        if start is not None:
            end = start + 1
            while end < len(lines) and lines[end][0:1] in (" ", "\t"):
                end += 1
            new = "".join(lines[:start]) + block + "".join(lines[end:])
        elif re.search(r"^items:[ \t]*\[\][ \t]*$", text, re.MULTILINE):
            new = re.sub(
                r"^items:[ \t]*\[\][ \t]*$",
                lambda m: "items:\n" + block.rstrip("\n"),
                text,
                count=1,
                flags=re.MULTILINE,
            )
            new = new if new.endswith("\n") else new + "\n"
        else:
            new = text if text.endswith("\n") else text + "\n"
            new += block
        loaded = items_of(yaml.safe_load(new), rel)
        if not any(i.get("id") == item["id"] for i in loaded):
            raise WatchdogError("could not place {} in {}".format(item["id"], rel))
        self.texts[rel] = new

    def write(self):
        for rel in self.dirty():
            tmp = self.root / (rel + ".watchdog-tmp")
            tmp.write_text(self.texts[rel])
            os.replace(str(tmp), str(self.root / rel))

    def restore(self):
        for rel, t in self.originals.items():
            (self.root / rel).write_text(t)


def next_id(items, prefix):
    nums = [
        int(m.group(1))
        for i in items
        for m in [re.match(prefix + r"-(\d+)\Z", str(i.get("id", "")))]
        if m
    ]
    return f"{prefix}-{max(nums, default=0) + 1}"


def entry_text(check, detail, age_h, count):
    return f"watchdog {check}: {detail}; age {age_h:.1f} h; count {count}"


def count_of(text):
    m = re.search(r"count (\d+)", str(text))
    return int(m.group(1)) if m else 1


def open_item(items, ref):
    return next(
        (
            i
            for i in items
            if ref in (i.get("refs") or []) and i.get("state") not in ("done", "moved")
        ),
        None,
    )


def entry_request(ref, count, text, file=CE, extra=None):
    """The payload of a `watchdog-entry` request: the inbox file, the check ref, the count and the item to create."""
    item = {
        "source": "watchdog",
        "kind": "escalation",
        "text": text,
        "refs": [ref],
        "state": "open",
    }
    item.update(extra or {})
    return {"file": file, "ref": ref, "count": count, "item": item}


def queue_entry(
    sdir,
    ce_items,
    now,
    steps,
    check,
    detail,
    age_h,
    file=CE,
    extra=None,
    root=None,
):
    """Queue the check's entry, or its next notification step, as a request. Returns the notification text or None.

    An entry already open in the inbox (as this worktree has it) or already queued is not raised again: it is escalated,
    in place, only when a notification step was reached since. `ce_items` are the items of `file`. The request, which
    becomes committed text, carries `detail` redacted against `root` (this run's checkout); the returned notification,
    which stays on this machine, does not."""
    ref = "watchdog:" + check
    shown = detail
    detail = redact.redact(detail, root)
    item = open_item([i for i in ce_items if i.get("source") == "watchdog"], ref)
    queued = spool.find(sdir, ENTRY, check)
    seen, first = 0, None
    if item:
        seen, first = count_of(item.get("text")), parse_ts(item["ts"])
    if queued:
        seen = max(seen, int(queued.doc["payload"].get("count", 1)))
        first = first or parse_ts(queued.doc["ts"])
    if first is None:
        spool.write(
            sdir,
            ENTRY,
            check,
            iso(now),
            entry_request(ref, 1, entry_text(check, detail, age_h, 1), file, extra),
        )
        return f"raised {check}: {shown}"
    open_h = hours(now - first)
    due = sum(1 for s in steps if s <= open_h)
    if due <= seen:
        return None
    spool.write(
        sdir,
        ENTRY,
        check,
        iso(now),
        entry_request(ref, due, entry_text(check, detail, age_h, due), file, extra),
    )
    return f"{check} still open after {open_h:.0f} h (step {due}): {shown}"


def missing_ref(m):
    """The ref the copy of a missing event carries: an alarm's id, else the register line's place."""
    return m[1] if m[0] == "alarm" else "ops/logs/register.jsonl@" + m[1]


def alarm_pile(root, trigger):
    """The pile an alarm's item belongs in: `now` for a trigger of triage `now` in org/signals.yaml, else `office`;
    `now` when the file cannot be read (the ACE sees it the sooner)."""
    try:
        signals = yaml.safe_load((Path(root) / "org" / "signals.yaml").read_text())
        triage = {a["id"]: a.get("triage") for a in signals["alarms"]}[trigger]
    except (OSError, yaml.YAMLError, KeyError, TypeError):
        return "now"
    return "now" if triage == "now" else "office"


def queue_exceptions(sdir, now, missing, root):
    """Queue the copy of each missing auditor exception, and the item of each open alarm with none, into the ACE's
    inbox, once."""
    for kind, key, _text, rec in missing:
        if kind not in ("audit-exception", "alarm"):
            continue
        name = ("alarm-item-" if kind == "alarm" else "audit-exception-") + key
        if spool.find(sdir, ENTRY, name):
            continue
        if kind == "alarm":
            text = "alarm {} ({}) raised by {} at {}, item written by the watchdog: {}".format(
                key,
                rec.get("trigger"),
                rec.get("raised_by"),
                rec["ts"],
                rec.get("text", ""),
            )
            extra = {"kind": "alarm", "pile": alarm_pile(root, rec.get("trigger"))}
        else:
            text = "register auditor exception of {} copied by the watchdog: {}".format(
                key, rec.get("note", "")
            )
            extra = {"kind": "audit-exception", "pile": "queue"}
        payload = entry_request(missing_ref((kind, key)), 1, text, ACE, extra)
        spool.write(sdir, ENTRY, name, iso(now), payload)


def queued_refs(sdir):
    reqs, _ = spool.read_all(sdir)
    return {
        r.doc["payload"].get("ref")
        for r in reqs
        if r.doc["kind"] == ENTRY and r.doc["v"] == spool.VERSION
    }


# ---- the drain: what the merge gate runs on the merged tree ------------------------------------------------------------
ITEM_KINDS = ("escalation", "audit-exception", "alarm")


def check_request(payload):
    """Refuse a request the inbox could not take (the schema's required keys, the kinds this tool writes)."""
    bad = None
    item = payload.get("item") if isinstance(payload, dict) else None
    if not isinstance(item, dict):
        bad = "no item"
    elif payload.get("file") not in (CE, ACE):
        bad = f"file {payload.get('file')!r} is not an inbox this tool writes"
    elif not isinstance(payload.get("ref"), str) or not isinstance(
        payload.get("count"), int
    ):
        bad = "ref must be a string and count an integer"
    elif item.get("source") != "watchdog" or item.get("state") != "open":
        bad = "the item must be an open item of source watchdog"
    elif item.get("kind") not in ITEM_KINDS:
        bad = f"item kind {item.get('kind')!r} is not one of {ITEM_KINDS}"
    elif not isinstance(item.get("text"), str) or not item["text"]:
        bad = "the item has no text"
    elif not isinstance(item.get("refs"), list) or payload["ref"] not in item["refs"]:
        bad = "the item's refs do not carry the request's ref"
    elif payload["file"] == ACE and item.get("pile") not in ("office", "queue", "now"):
        bad = "an ACE inbox item needs a pile"
    if bad:
        raise spool.Reject(bad)


def apply_entry(pending, req):
    """Apply one `watchdog-entry` request to the inbox files in `pending`; applying it again changes nothing."""
    p = req.doc["payload"]
    check_request(p)
    rel, ref, item = p["file"], p["ref"], p["item"]
    items = pending.items(rel)
    existing = open_item(items, ref)
    if existing:
        if p["count"] <= count_of(existing.get("text")):
            return
        new = dict(existing)
        new["text"] = item["text"]
        pending.write_item(rel, new)
        return
    if any(
        ref in (i.get("refs") or []) and i.get("ts") == req.doc["ts"] for i in items
    ):
        return  # this very request was applied before and its item has since been closed
    new = {
        "id": next_id(items, "IN-CE" if rel == CE else "IN-ACE"),
        "ts": req.doc["ts"],
        "source": item["source"],
        "kind": item["kind"],
        "text": item["text"],
        "refs": list(item["refs"]),
    }
    if "pile" in item:
        new["pile"] = item["pile"]
    new["state"] = "open"
    pending.write_item(rel, new)


def drain_spool(args, root):
    """Apply every queued request, oldest first, to the inbox files of `root` (on disk only) and print what was done as
    JSON: the applied files (the caller deletes them after its push), the repository paths changed, the rest."""
    state = heartbeat_path(args.state_file)
    sdir = spool_dir(args, state)
    spool.refuse_inside(sdir, root)
    reqs, problems = spool.read_all(sdir)
    pending = Pending(root)
    if reqs or problems:
        pending.text(
            CE
        )  # a tree whose inboxes cannot be read fails the drain, and every request stays
        pending.text(ACE)

    def applier(req):
        before = dict(pending.texts)
        try:
            apply_entry(pending, req)
        except Exception:
            pending.texts = before  # one refused request leaves no half-applied edit
            raise

    res = spool.drain(sdir, {ENTRY: applier})
    changed = sorted(pending.dirty())
    pending.write()
    print(
        json.dumps(
            {
                "spool_dir": str(sdir),
                "applied": res.applied,
                "changed": changed,
                "rejected": res.rejected,
                "left": res.left,
                "author": AUTHOR,
                "email": AUTHOR_EMAIL,
            }
        )
    )
    return 0


def stale_spool_notice(sdir, state, now, limits, steps):
    """The local notice for a spool nobody has drained (no merge): the text, once per notification step, else None.

    The repository record is a mirror; the heartbeat and the notification are the immediate record, so this only says
    the mirror is late. The step last announced is kept beside the heartbeat and forgotten when the spool empties."""
    marker = state.parent / NOTICE_STATE
    reqs, _ = spool.read_all(sdir)
    limit = limits["gates"]["gate_pm_silent_hours"]
    oldest = max((hours(now - parse_ts(r.doc["ts"])) for r in reqs), default=0.0)
    if not reqs or oldest <= limit:
        with contextlib.suppress(OSError):
            marker.unlink()
        return None
    due = sum(1 for s in steps if s <= oldest - limit)
    try:
        last = int(marker.read_text().strip())
    except (OSError, ValueError):
        last = 0
    if due <= last:
        return None
    marker.write_text(f"{due}\n")
    return (
        f"{len(reqs)} queued request(s) not yet in the repository; the oldest is {oldest:.1f} h old "
        f"(nobody has merged for longer than {limit} h; the heartbeat and this notice are the record meanwhile)"
    )


# ---------------------------------------------------------------- the run -------------------------------------------
def heartbeat_path(state):
    """Where the heartbeat is: the one function that locates it, and the spool's default place is computed from it."""
    s = Path(os.path.abspath(os.path.expanduser(str(state))))
    return s.parent.resolve() / s.name


def spool_dir(args, state):
    """The spool: `--spool-dir`, else GLASSBOX_SPOOL_DIR, else `spool/` beside the heartbeat `state`."""
    return spool.resolve_dir(args.spool_dir, os.environ, state)


def check_state_file(root, state):
    top = Path(git(root, "rev-parse", "--show-toplevel")).resolve()
    s = heartbeat_path(state)
    if s == top or top in s.parents:
        raise WatchdogError(f"the heartbeat file {s} is inside the repository {top}")
    return s


def checked_spool_dir(args, root, state):
    """The spool directory, refused if it is inside the repository (the worktree or its git toplevel)."""
    sdir = spool_dir(args, state)
    tops = {Path(root).resolve()}
    with contextlib.suppress(WatchdogError):
        tops.add(Path(git(root, "rev-parse", "--show-toplevel")).resolve())
    try:
        for top in tops:
            spool.refuse_inside(sdir, top)
    except spool.SpoolError as e:
        raise WatchdogError(str(e)) from e
    return sdir


def stamp(state_path, now):
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_name(state_path.name + ".tmp")
    tmp.write_text(iso(now) + "\n")
    os.replace(str(tmp), str(state_path))


def check_heartbeat(args, root, now):
    """The stand-up's check: a heartbeat missing or older than HEARTBEAT_PERIODS watchdog periods (cadence.watchdog of
    the limits file) appends one alarm to ACE.yaml, unless an open one is there already. Writes the file on disk only."""
    limits = load_limits(args.limits or root / "ops" / "limits.yaml")
    limit_h = HEARTBEAT_PERIODS * interval_hours(
        limits["cadence"]["watchdog"], limits["cadence"]
    )
    state = Path(os.path.expanduser(str(args.state_file)))
    try:
        age_h = hours(now - parse_ts(state.read_text().strip()))
        why = (
            None
            if age_h <= limit_h
            else f"last run {age_h:.1f} h ago, limit {limit_h:g} h"
        )
    except (OSError, ValueError):
        age_h, why = 0.0, "no readable heartbeat file"
    if why is None:
        print(f"heartbeat: fresh ({age_h:.1f} h old)")
        return 0
    print(f"heartbeat: {'missing' if age_h == 0.0 else 'stale'} ({why})")
    ref = "watchdog:" + HEARTBEAT_STALE
    pending = Pending(root)
    items = pending.items(ACE)
    if any(
        ref in (i.get("refs") or []) and i.get("state") not in ("done", "moved")
        for i in items
    ):
        print("an open alarm for it is in ops/inbox/ACE.yaml already")
        return 0
    pending.write_item(
        ACE,
        {
            "id": next_id(items, "IN-ACE"),
            "ts": iso(now),
            "source": "watchdog",
            "kind": "alarm",
            "text": f"watchdog {HEARTBEAT_STALE}: {why}; the watchdog's hourly run is not completing, so its checks are blind",
            "refs": [ref],
            "pile": "now",
            "state": "open",
        },
    )
    pending.write()
    print("alarm written to ops/inbox/ACE.yaml")
    return 0


def run(args, root, now, notices):
    if not root.is_dir():
        raise WatchdogError(f"the records root {root} does not exist")
    state = check_state_file(root, args.state_file)
    sdir = checked_spool_dir(args, root, state)
    if args.sync:  # a failed fetch must never stop the heartbeat: the run goes on with the tree it has
        try:
            fetched = git(root, "fetch", "-q", "origin", check=False)
            why = fetched.stderr.strip() if fetched.returncode != 0 else None
            if why is None:
                git(
                    root,
                    "merge",
                    "-q",
                    "--ff-only",
                    "origin/" + args.branch,
                    check=False,
                )
        except WatchdogError as e:  # a hung fetch (timeout) too
            why = str(e)
        if why is not None:
            print(
                f"watchdog: git fetch failed, running on the current tree: {why}",
                file=sys.stderr,
            )
    limits = load_limits(args.limits or root / "ops" / "limits.yaml")
    steps = list(limits["gates"]["watchdog_notify_hours"])
    rec = Records(root, limits, now)
    findings = run_checks(rec)
    # the checks are done: the heartbeat first, then the requests, then (in main) the notification, nothing in between
    # that can wait on another party
    stamp(state, now)
    notes = []
    for f in findings:
        n = queue_entry(
            sdir,
            rec.ace if f.file == ACE else rec.ce,
            now,
            steps,
            f.check,
            f.detail,
            f.age_h,
            f.file,
            f.extra,
            root,
        )
        if n:
            notes.append((f.check, n))
    queued = queued_refs(sdir)
    try:
        copied = [m for m in missing_from_ace(rec) if missing_ref(m) not in queued]
    except Exception:  # noqa: BLE001 - the copies are lost for this run, the rest of the run goes on
        print(
            "watchdog: could not read the records for the missing-from-ACE copies",
            file=sys.stderr,
        )
        copied = []
    if copied:
        queue_exceptions(sdir, now, copied, root)
    notices.extend(notes)
    late = stale_spool_notice(sdir, state, now, limits, steps)
    if late:
        notices.append((SPOOL_NOTICE, late))


def fail(args, root, now, exc, notices):
    msg = f"{type(exc).__name__}: {exc}"
    print("watchdog failed: " + msg, file=sys.stderr)
    state = heartbeat_path(args.state_file)
    inside = False
    with contextlib.suppress(
        Exception
    ):  # no log file in a repository: it would dirty the worktree
        inside = state.parent.resolve().is_relative_to(root.resolve())
    if not inside:
        with contextlib.suppress(OSError):
            state.parent.mkdir(parents=True, exist_ok=True)
            with open(state.parent / "watchdog-failures.log", "a") as f:
                f.write(f"{iso(now)} {msg}\n")
    persisted = False
    try:
        sdir = checked_spool_dir(args, root, state)
        try:
            steps = list(
                load_limits(args.limits or root / "ops" / "limits.yaml")["gates"][
                    "watchdog_notify_hours"
                ]
            )
        except WatchdogError:
            steps = DEFAULT_STEPS
        try:  # the open entries of this worktree, for the deduplication; unreadable means none to see
            ce_items = items_of(read_yaml(root / CE), CE)
        except WatchdogError:
            ce_items = []
        note = queue_entry(sdir, ce_items, now, steps, FAILED, msg, 0.0, root=root)
        persisted = True
        if note:
            notices.append((FAILED, "run failed: " + msg))
    except Exception as e:  # noqa: BLE001 - the request cannot be queued: the log above and the notification are what is left
        print(
            f"the failure could not be queued for the repository: {e}",
            file=sys.stderr,
        )
    if not persisted:
        notices.append((FAILED, "run failed: " + msg))
    return 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[3],
        help="the records root (a git worktree)",
    )
    p.add_argument(
        "--limits", type=Path, help="the limits file (default: <root>/ops/limits.yaml)"
    )
    p.add_argument(
        "--state-file",
        type=Path,
        default=Path("~/.glassbox/watchdog-last-run"),
        help="the heartbeat, outside the repository (the failures log sits beside it)",
    )
    p.add_argument(
        "--notify-cmd",
        help="a command that receives the title and the message (default: the host's notifier)",
    )
    p.add_argument("--now", help="UTC time to act as (tests)")
    p.add_argument("--branch", default="dev")
    p.add_argument(
        "--sync",
        action="store_true",
        help="fetch and fast-forward to origin/<branch> before the run",
    )
    p.add_argument(
        "--commit",
        action="store_true",
        help="accepted and ignored (a no-op): the run commits nothing, its record is a queued request",
    )
    p.add_argument(
        "--push",
        action="store_true",
        help="accepted and ignored (a no-op): the run pushes nothing",
    )
    p.add_argument(
        "--spool-dir",
        help="the spool of queued requests (default: GLASSBOX_SPOOL_DIR, else spool/ beside --state-file); never inside the repository",
    )
    p.add_argument(
        "--drain-spool",
        action="store_true",
        help="the merge gate's step, not a run: apply the queued requests, oldest first, to the inbox files of --root "
        "(on disk) and print what was applied as JSON; deletes nothing",
    )
    p.add_argument(
        "--check-heartbeat",
        action="store_true",
        help="the stand-up's check: print whether the heartbeat is stale and, if so, append an alarm to ops/inbox/ACE.yaml "
        "(on disk only; the round commits it)",
    )
    args = p.parse_args(argv)
    now = parse_ts(args.now) if args.now else datetime.now(UTC).replace(microsecond=0)
    root = args.root.resolve() if args.root.exists() else args.root
    prefix = shlex.split(args.notify_cmd) if args.notify_cmd else None
    notices = []
    if args.commit or args.push:
        print(
            "watchdog: --commit and --push are accepted and are no-ops: the record for the repository is a queued "
            "request that the merge gate commits",
            file=sys.stderr,
        )
    if args.drain_spool:
        try:
            return drain_spool(args, root)
        except Exception as e:  # noqa: BLE001 - the gate goes on without a drain: say what failed, leave the spool
            print(f"drain failed: {type(e).__name__}: {e}", file=sys.stderr)
            return 1
    if args.check_heartbeat:
        try:
            return check_heartbeat(args, root, now)
        except Exception as e:  # noqa: BLE001 - a read-only check: say what failed and exit non-zero
            print(f"heartbeat check failed: {type(e).__name__}: {e}", file=sys.stderr)
            return 1
    try:
        run(args, root, now, notices)
        rc = 0
    except Exception as e:  # noqa: BLE001 - top level: every failure is logged and notified
        rc = fail(args, root, now, e, notices)
    for check, text in notices:
        notify(prefix, "glassbox watchdog: " + check, text[:200])
    return rc


if __name__ == "__main__":
    sys.exit(main())
