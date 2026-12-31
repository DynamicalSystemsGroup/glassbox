#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml==6.0.3"]
# ///
"""The watchdog: a mechanical check, run at all times, so that silence is never read as health.

It reads the records and the limits file, writes only its own entries (and copies a missing register-auditor exception
into the ACE's inbox), and stamps its last run only when every check completed. Specification: org/signals.yaml
(`watchdog`), org/PROTOCOL.md section 13, ops/work-packages/S0/WP1a-scope-of-work.md (R8, R9, R12, R13).

Run by a launchd user agent as `uv run --script --locked --offline watchdog.py --sync --commit --push` from a dedicated
clean worktree of dev. Without --sync/--commit/--push it only reads and (when an entry is due) edits the files on disk,
which is how the fixtures and the tests run it.

Entries: one per check in ops/inbox/chief-engineer.yaml (source watchdog, kind escalation, refs ["watchdog:<check>"]),
updated in place, never a second one for the same check while it is open. The entry's text carries the check, the
age of the oldest offender and `count N`, N being the notification steps (gates.watchdog_notify_hours) reached. The
file is written, committed and pushed only when an entry is raised or reaches its next step; between steps a run
changes nothing, so the worktree stays clean and dev takes no commit to record a run.

Gate PM activity is the latest commit touching ops/inbox/ACE.yaml that the watchdog did not make; a stamp committed by
someone else is indistinguishable from the gate PM's (the known limitation of the kill test). Work is moving if any
commit other than the watchdog's, or any worklog line, is newer than gates.moving_hours.

The merge lock is taken and released through org/tools/records_lock.py (a token): a SIGKILL (or power loss) while the
run holds it leaves a lock that records the watchdog's pid, so the next taker reclaims it as soon as that process is
dead, or after the time to live. Only a legacy mkdir directory at the lock name still needs a person to remove it
(after checking that no merge is in progress); until then every run fails closed on the lock wait, with the alarm and
the notification of any failed run.
A run that has an entry to commit waits for a lock another party holds (a merge-gate hold) up to LOCK_WAIT_SECONDS,
25 minutes, retrying; the wait is not the hold (the run takes the lock only to commit and push). Past the wait it fails
as any failed run does (the failure entry waits once more, so a run is bounded well inside the launchd interval).
`--check-heartbeat` is the stand-up's check, not a watchdog run: it prints whether the heartbeat is fresh, stale or
missing (older than HEARTBEAT_PERIODS periods of cadence.watchdog) and appends one alarm (source watchdog, kind alarm, ref
watchdog:heartbeat-stale, pile now) to ops/inbox/ACE.yaml, never a second while one is open; it edits the file on disk and
leaves the commit to the round.
Every git call has a timeout (GIT_TIMEOUT), so a hung fetch or push fails the run loudly instead of holding the lock.
"""

import argparse
import contextlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml

AUTHOR = "glassbox-watchdog"
AUTHOR_EMAIL = "glassbox-watchdog@localhost"
LOCK_WAIT_SECONDS = 1500  # how long a run waits for a merge-gate hold: 25 min, inside the hourly period (docstring)
COMMIT_DATE = None  # set from --now: the date of the commits the run makes (the tests); unset in real runs
HEARTBEAT_STALE = "heartbeat-stale"
HEARTBEAT_PERIODS = 2  # the stand-up check: a heartbeat older than this many watchdog periods is an alarm
DEFAULT_STEPS = [0, 4, 24]
FAILED = "watchdog-failed"
GIT_TIMEOUT = 120  # seconds, for every git call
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
        a["alarm_open_hours"], c["register_audit"], h["chief_engineer_silent_days"]
    except (KeyError, TypeError):
        raise WatchdogError(f"the limits file {path} lacks a key the checks read")
    return doc


# ---------------------------------------------------------------- git -----------------------------------------------
def git(root, *args, check=True, ident=False):
    cmd = [GIT]
    if ident:
        cmd += [
            "-c",
            "user.name=" + AUTHOR,
            "-c",
            "user.email=" + AUTHOR_EMAIL,
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.hooksPath=/dev/null",
        ]
    env = None
    if ident and COMMIT_DATE:
        env = dict(
            os.environ, GIT_AUTHOR_DATE=COMMIT_DATE, GIT_COMMITTER_DATE=COMMIT_DATE
        )
    try:
        r = subprocess.run(
            cmd + list(args),
            cwd=str(root),
            capture_output=True,
            text=True,
            env=env,
            timeout=GIT_TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise WatchdogError(
            "git {} timed out after {} s".format(" ".join(args[:2]), GIT_TIMEOUT)
        ) from None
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


RECORDS_LOCK = (
    Path(__file__).resolve().parent.parent / "records_lock.py"
)  # the same worktree's, never another's
LOCK_HELD = 3  # records_lock's exit status for a lock held by another


def tool_path():
    """The PATH for the lock tool: absolute entries only, never "." or an empty entry (which mean the repository).

    The directory of the git the watchdog uses (resolved now, only when absolute), then /usr/bin and /bin as fallbacks,
    then the inherited PATH's absolute entries."""
    entries = []
    found = shutil.which(GIT)
    if found and os.path.isabs(found):
        entries.append(str(Path(found).parent))
    entries += ["/usr/bin", "/bin"]
    entries += [
        e
        for e in os.environ.get("PATH", "").split(os.pathsep)
        if e and os.path.isabs(e)
    ]
    return os.pathsep.join(dict.fromkeys(entries))


def lock_tool(root, *args):
    """Run `records_lock.py <args>` in `root`, with the interpreter that runs the watchdog.

    The launchd agent's PATH is the uv directory alone, so the tool is given the git and ps it needs (it runs bare `git`
    and `ps`); a hung tool fails the run on the timeout like any git call."""
    env = dict(os.environ)
    env["PATH"] = tool_path()
    try:
        return subprocess.run(
            [sys.executable, str(RECORDS_LOCK), *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT,
            env=env,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise WatchdogError(f"the merge lock tool could not run: {e}") from e


@contextlib.contextmanager
def merge_lock(root, timeout):
    """Take the merge lock through records_lock (a token), keep it for the block, release it by that token.

    A lock held by anyone else, a legacy directory included, is waited for (retrying every 0.25 s) until the timeout.
    If the lock was reclaimed meanwhile (held past the time to live), the release is refused by the tool and nothing
    is deleted: the new holder's lock stays."""
    deadline = time.monotonic() + timeout
    while True:
        r = lock_tool(root, "take", "--as", f"watchdog pid {os.getpid()}")
        if r.returncode == 0:
            try:
                # (if the tool took the lock but printed no token, the run fails with the lock held until its ttl)
                token = json.loads(r.stdout)["token"]
            except (ValueError, KeyError, TypeError) as e:
                raise WatchdogError(
                    f"the merge lock tool printed no token: {r.stdout!r}"
                ) from e
            break
        if r.returncode != LOCK_HELD:
            raise WatchdogError(
                f"the merge lock could not be taken (exit {r.returncode}): {r.stderr.strip()}"
            )
        if time.monotonic() >= deadline:
            raise WatchdogError(f"the merge lock is held: {r.stderr.strip()}")
        time.sleep(0.25)
    try:
        yield
    finally:
        # a failed release is a warning, never an exception that masks the block's own
        try:
            rel = lock_tool(root, "release", "--token", token)
            problem = (
                None
                if rel.returncode == 0
                else f"exit {rel.returncode}: {rel.stderr.strip()}"
            )
        except WatchdogError as e:
            problem = str(e)
        if problem:
            print(
                f"watchdog: the merge lock was not released by this run ({problem})",
                file=sys.stderr,
            )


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
        self._moving = None

    def age(self, ts):
        return hours(self.now - parse_ts(ts))

    def open_alarms(self):
        closed = {r.get("closes") for r in self.alarms if r.get("state") == "closed"}
        return [
            r
            for r in self.alarms
            if r.get("state") == "open" and r.get("id") not in closed
        ]

    def moving(self):
        if self._moving is None:
            stamps = []
            last = last_not_ours(self.root)
            if last:
                stamps.append(last)
            for r in self.worklog:
                try:
                    stamps.append(parse_ts(r["ts"]))
                except (KeyError, ValueError):
                    pass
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


def check_audit_missed(r):
    if not r.moving():
        return None
    interval = interval_hours(r.c["register_audit"], r.c)
    runs = [parse_ts(e["ts"]) for e in r.register if e.get("by") == "auditor"]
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


CHECKS = [
    check_inbox_stale,
    check_alarm_stale,
    check_gate_pm_silent,
    check_inbox_incomplete,
    check_audit_missed,
    check_chief_engineer_waiting,
]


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
        """Append the item, or replace the one with its id, in place; the rest of the file is untouched."""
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


def upsert(pending, now, steps, check, detail, age_h):
    """Raise the check's entry, or move it to its next notification step. Returns the notification text or None."""
    ref = "watchdog:" + check
    existing = [
        i
        for i in pending.items(CE)
        if i.get("source") == "watchdog"
        and ref in (i.get("refs") or [])
        and i.get("state") != "done"
    ]
    if not existing:
        item = {
            "id": next_id(pending.items(CE), "IN-CE"),
            "ts": iso(now),
            "source": "watchdog",
            "kind": "escalation",
            "text": entry_text(check, detail, age_h, 1),
            "refs": [ref],
            "state": "open",
        }
        pending.write_item(CE, item)
        return f"raised {check}: {detail}"
    item = dict(existing[0])
    m = re.search(r"count (\d+)", str(item.get("text", "")))
    count = int(m.group(1)) if m else 1
    open_h = hours(now - parse_ts(item["ts"]))
    due = sum(1 for s in steps if s <= open_h)
    if due <= count:
        return None
    item["text"] = entry_text(check, detail, age_h, due)
    pending.write_item(CE, item)
    return f"{check} still open after {open_h:.0f} h (step {due}): {detail}"


def copy_exceptions(pending, now, missing):
    for kind, key, text, rec in missing:
        if kind != "audit-exception":
            continue
        item = {
            "id": next_id(pending.items(ACE), "IN-ACE"),
            "ts": iso(now),
            "source": "watchdog",
            "kind": "audit-exception",
            "text": "register auditor exception of {} copied by the watchdog: {}".format(
                key, rec.get("note", "")
            ),
            "refs": ["ops/logs/register.jsonl@" + key],
            "pile": "queue",
            "state": "open",
        }
        pending.write_item(ACE, item)


# ---------------------------------------------------------------- the run -------------------------------------------
def publish(args, root, pending, message):
    """Write the pending files; with --commit, under the merge lock, commit them (and with --push push, never forced)."""
    if not pending.dirty():
        return False
    if not args.commit:
        pending.write()
        return True
    files = sorted(pending.dirty())
    own = None  # the SHA of the commit this run made
    try:
        wait = LOCK_WAIT_SECONDS if args.lock_timeout is None else args.lock_timeout
        with merge_lock(root, wait):
            pending.write()
            git(root, "add", "--", *files)
            git(root, "commit", "-q", "-m", message, "--", *files, ident=True)
            own = git(root, "rev-parse", "HEAD")
            if args.push:
                push(root, args.branch)
    except BaseException:
        if own:
            git(
                root, "rebase", "--abort", check=False
            )  # a conflicted rebase leaves HEAD at the upstream commit
            if git(root, "rev-parse", "HEAD", check=False).stdout.strip() == own:
                git(root, "reset", "-q", "--hard", "HEAD~1", check=False)
        pending.restore()
        git(root, "checkout", "-q", "--", *files, check=False)
        raise
    return True


def push(root, branch):
    r = git(root, "push", "-q", "origin", "HEAD:" + branch, check=False)
    if r.returncode == 0:
        return
    git(root, "fetch", "-q", "origin")
    git(
        root, "rebase", "-q", "origin/" + branch
    )  # on conflict publish() aborts it; only its own unpushed commit moves; dev is never rewritten
    git(root, "push", "-q", "origin", "HEAD:" + branch)


def check_state_file(root, state):
    top = Path(git(root, "rev-parse", "--show-toplevel")).resolve()
    s = Path(os.path.abspath(os.path.expanduser(str(state))))
    s = s.parent.resolve() / s.name
    if s == top or top in s.parents:
        raise WatchdogError(f"the heartbeat file {s} is inside the repository {top}")
    return s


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
    if args.commit and git(root, "status", "--porcelain"):
        raise WatchdogError(f"the worktree {root} is not clean")
    if args.sync:
        git(root, "fetch", "-q", "origin")
        git(root, "merge", "-q", "--ff-only", "origin/" + args.branch)
    limits = load_limits(args.limits or root / "ops" / "limits.yaml")
    steps = list(limits["gates"]["watchdog_notify_hours"])
    rec = Records(root, limits, now)
    findings = [f for f in (c(rec) for c in CHECKS) if f]
    pending = Pending(root)
    notes = []
    for f in findings:
        n = upsert(pending, now, steps, f.check, f.detail, f.age_h)
        if n:
            notes.append((f.check, n))
    copied = missing_from_ace(rec)
    if copied:
        copy_exceptions(pending, now, copied)
    if pending.dirty():
        what = ", ".join(c for c, _ in notes) or "auditor exception copied"
        publish(
            args,
            root,
            pending,
            f"S0/records: watchdog entry for {what}\n\nraised or escalated by the watchdog",
        )
    notices.extend(notes)
    stamp(state, now)


def fail(args, root, now, exc, notices):
    msg = f"{type(exc).__name__}: {exc}"
    print("watchdog failed: " + msg, file=sys.stderr)
    state = Path(os.path.expanduser(str(args.state_file)))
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
        if not root.is_dir():
            raise WatchdogError("no records root")
        if args.commit and git(root, "status", "--porcelain"):
            raise WatchdogError("worktree not clean")
        if args.push:  # catch up with upstream (fast-forward only) so that the entry is written on its latest text
            git(root, "fetch", "-q", "origin", check=False)
            git(root, "merge", "-q", "--ff-only", "origin/" + args.branch, check=False)
        try:
            steps = list(
                load_limits(args.limits or root / "ops" / "limits.yaml")["gates"][
                    "watchdog_notify_hours"
                ]
            )
        except WatchdogError:
            steps = DEFAULT_STEPS
        pending = Pending(root)
        pending.items(CE)
        note = upsert(pending, now, steps, FAILED, msg, 0.0)
        publish(args, root, pending, f"S0/records: watchdog entry for {FAILED}")
        persisted = True
        if note:
            notices.append((FAILED, "run failed: " + msg))
    except Exception as e:  # noqa: BLE001 - the inbox is not writable: the log above and the notification are what is left
        print(
            f"the failure could not be entered in the inbox: {e}",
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
        help="commit an entry that is raised or escalated, under the merge lock",
    )
    p.add_argument(
        "--push",
        action="store_true",
        help="push the commit to origin/<branch> (never forced)",
    )
    p.add_argument(
        "--lock-timeout",
        type=float,
        default=None,
        help="seconds to wait for the merge lock (default: LOCK_WAIT_SECONDS)",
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
    global COMMIT_DATE
    COMMIT_DATE = iso(now) if args.now else None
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
