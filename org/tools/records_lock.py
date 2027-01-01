"""The merge lock: `merge-lock take | release | status` (S0/WP2b, R1 to R3; org/PROTOCOL.md section 12).

One lock, one file, for every worktree of a clone on one machine: `<git common dir>/glassbox-merge.lock`. A PM takes it
for the short merge step (fetch, re-merge, affected tests, push) and releases it. Run as

    uv run python org/tools/records_lock.py take --as <name> [--wait <seconds>] [--ttl <minutes>]
    uv run python org/tools/records_lock.py release --token <token>
    uv run python org/tools/records_lock.py status [--ttl <minutes>]
    uv run python org/tools/records_lock.py waits [--since <ts>]

`take` prints one JSON line on stdout (token, holder, worktree, pid, host, acquired_at, expires_at); the lock file holds
exactly that line. The token is the credential `release` needs. `status` prints `free` or the holder and never changes
anything. The tool never runs git beyond `rev-parse` and never writes outside the git common directory.

Exit statuses: 0 success (also `release` of a lock nobody holds, which it notes); 2 usage or configuration error (also
a directory that is not in a git repository, a bad `--ttl`, a bad limit); 3 `take` refused because the lock is held
(the holder, its worktree and the time it took the lock are named; `--wait` retries until the time is up); 4 `release`
refused because the token is not the holder's. Nothing else is ever returned and nothing ends in a traceback: a failure
of the file system (a full disk, say) is reported as exit 2 with its message.

The queue (S0/WP22-R1, R2). Takers get the lock in the order they arrived, through one helper, `acquire`, that `take` and
`records.py append --wait` both call. A taker takes a ticket, a file `glassbox-merge.lock.q-<sequence>-<random>` in the
common directory holding one JSON line (`name`, `pid`, `host`, `worktree`, `arrived_at`, `seen_at`); the sequence is the
largest in the queue plus one, given under the short `flock` (never a clock reading). Only the head of the queue tries
the lock, and removes its own ticket as it takes it; a waiter polls every 0.2 s and refreshes `seen_at`. `take` without
`--wait` refuses at once (exit 3, naming the holder and the number ahead) when the lock is held or anyone is ahead, and
leaves no ticket. Every exit path removes the taker's own ticket (acquisition, timeout, SIGTERM, SIGHUP, any
exception). A ticket left by a killed taker is swept by the next taker to read the queue, reported on stderr: at once
when its host is this host and its pid is gone, else when `seen_at` is older than the time to live; a `seen_at` that is
not a time or is more than a minute ahead of the sweeper's clock is stale too. A `.q-` name that is a directory, or
whose content is not the record, is never removed unless it is a regular file of the tool's name older than an hour.

The wait measure (S0/WP22-R5). Every call of `acquire` (one that waited, one that gave up, one that took the lock at once)
appends one JSON line to `lock-waits.jsonl` in the per-user directory beside the watchdog's heartbeat and spool
(`~/.glassbox`, or the parent of `GLASSBOX_SPOOL_DIR`: the spool's own setting, read by `measure_dir`), never a tracked
file and never the common directory, so one user's measure is one file across clones and worktrees: `n` (one more than
the last line's, given under a `flock` on that directory), `ts` (UTC, at the end of the call), `taker`
(the `--as` name), `kind` (`merge-gate`, `append` or `other`, from the name), `wait_seconds` (arrival to the end of the call, on
the monotonic clock), `position` (tickets ahead at arrival), `holder` (who held the lock at arrival, or null) and `outcome`
(`acquired` or `gave-up`). It is written after the ticket is removed; a failure to write it is a note on stderr and never
changes the outcome. The last 10,000 lines are kept (`n` continues). `waits [--since <ts>]` prints per kind the count, the
median (the mean of the two middle values for an even count), the 95th percentile (nearest rank), the largest wait and the
gave-up count; it reads only. The merge gate folds the lines into `ops/logs/lock-waits.jsonl` (merge_gate.py `fold_waits`).

Time to live: `--ttl` (minutes) over `time_boxes.merge_lock_ttl_minutes` in the taker's worktree's ops/limits.yaml over
the built-in 10. A lock is stale when it is older than the TAKER's time to live (the holder's own `expires_at` is
information, not the test) or when it was taken on this host by a process that no longer exists (a pid means nothing
for another host's lock). A stale lock is reclaimed by `take`, reported on stderr with the previous record. The time to
live is a number of minutes above 0 and at most 1440, else exit 2 naming `--ttl` or the key. A taker's very small
`--ttl` is allowed (it only makes that taker readier to reclaim). There is no renewal, by design: a merge that runs longer
than the time to live can be reclaimed while it is still running.

The pid recorded. `take` exits at once, usually from a short-lived `sh -c` or `uv run`, so its own pid and its parent
would be dead within moments and a fresh lock would look crashed. The recorded pid is the nearest ancestor that is not a
short-lived wrapper (`uv`, `uvx`, `env`, `nohup`, `timeout`, or a shell run with `-c`): in practice the PM's session or
login shell, which lives as long as the work the lock protects. When the whole chain is wrappers up to init
(`( sh -c "uv run ... take" & )`, cron, launchd), every process in it exits as `take` returns, so no pid is usable and
`pid` is `null`: such a lock is bounded by the time to live alone (no dead-process reclaim). The direct parent is
recorded only when it cannot be read at all. A shell is a wrapper only when its own `-c` option comes before its first
non-option word (`bash build.sh -c x` is not one; `bash -o pipefail -c x` is). The cost: a holder that forgets to release is held up by its time to live, not by its death,
for as long as that session lives.

Why two holders cannot occur. Creation is `os.link` of a private temporary file, atomic and failing if the name exists,
and the file never appears half written. Everything that can change the lock (take, reclaim, release) runs inside a
short `flock` on the git common directory, so among users of this tool the read-decide-act steps are serialised, and
stale reclaim cannot remove a lock another taker just made. Beneath that, reclaim and release remove a file only by
the safe sequence: rename the observed file to a unique name, check that what was moved is the observed file (same inode
and the same bytes, hence the same token), delete it if so; if it is something else (a fresh lock moved by mistake), put
it back with `os.link` and treat the take as lost. That second layer covers the programs that do not take the `flock`
(the watchdog creates the same file name with O_EXCL); with such a writer a put-back that finds the name retaken is
reported on stderr as a displaced lock, loudly, because no POSIX call can delete a file only if it is still a given
file. `status` takes no `flock` (it is read-only), so it may report `free` during the microseconds of a reclaim.

A legacy lock (a directory, or anything that is not a regular file, as the old `mkdir` convention leaves) is held by an
unknown holder: `take` exits 3 naming it, `status` prints it as held, `release` exits 4, and none is ever reclaimed or
removed. Temporary files (`glassbox-merge.lock.tmp-*`, `.reclaim-*`) are removed on any failure, and those older than an
hour (left by a kill) are swept by the next `take`.

A lock file this tool did not write (the watchdog's `watchdog pid N`, or an empty file being written) is treated as held;
its age is the file's mtime and only the time to live can make it stale.
"""

import argparse
import contextlib
import errno
import fcntl
import json
import os
import re
import secrets
import signal
import socket
import stat
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

LOCK_NAME = "glassbox-merge.lock"
DEFAULT_TTL_MINUTES = 10  # the built-in; ops/limits.yaml time_boxes.merge_lock_ttl_minutes overrides it, --ttl both
LIMIT_KEY = "time_boxes.merge_lock_ttl_minutes"
GUARD_SECONDS = 15  # how long one attempt waits for the short flock
TS_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
WRAPPER_PROGRAMS = {"uv", "uvx", "env", "nohup", "timeout"}
SHELLS = {"sh", "bash", "zsh", "dash", "ash", "ksh", "fish"}
SHELL_OPTIONS_WITH_ARGUMENT = {"-o", "+o", "-O", "+O", "--rcfile", "--init-file"}

POLL_SECONDS = 0.2  # a waiter's poll (S0/WP22-R1)
TICKET_INFIX = ".q-"
TICKET_NAME = re.compile(rf"^{re.escape(LOCK_NAME)}\.q-(\d{{8}})-([0-9a-f]{{12}})$")
TICKET_TS_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"
FUTURE_SLACK = timedelta(
    minutes=1
)  # a ticket dated later than this past the sweeper's clock is stale (R2c)
DEBRIS_SECONDS = 3600  # a regular file of the tool's name that is not a record goes only when older than this (R2d)
WAITS_NAME = "lock-waits.jsonl"  # in the per-user directory beside the spool, never the common directory; the local measure of every call of `acquire` (S0/WP22-R5)
WAITS_KEEP = 10000  # lines kept in it

EXIT_OK, EXIT_USAGE, EXIT_HELD, EXIT_NOT_HOLDER = 0, 2, 3, 4


class ConfigError(Exception):
    """A usage or configuration problem: exit status 2."""


class Held(Exception):
    """`acquire` gave up: the lock is held (`seen`, None when it is free or was just released) or others are ahead."""

    def __init__(self, seen, ahead, names=()):
        super().__init__("the merge lock is held")
        self.seen = seen
        self.ahead = ahead
        self.names = list(names)  # who is ahead in the queue, by the name each gave

    @property
    def queue_note(self):
        """`; 2 ahead in the queue (pm-a, pm-b)` or nothing: the number ahead and who they are."""
        if not self.ahead:
            return ""
        who = f" ({', '.join(map(str, self.names))})" if self.names else ""
        return f"; {self.ahead} ahead in the queue{who}"

    @property
    def holder(self):
        if self.seen:
            return self.seen.describe()
        return (
            "no one (the lock is free)"
            if self.ahead
            else "someone who has just released it"
        )


# ------------------------------------------------------------------------------------------------------- the clock
def fmt(dt):
    return dt.astimezone(UTC).strftime(TS_FORMAT)


def parse_ts(text):
    try:
        return datetime.strptime(text, TS_FORMAT).replace(tzinfo=UTC)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------------ the process
def pid_alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _proc_info(pid):
    """(parent pid, argv) of a process, or None. /proc where there is one, else ps (macOS, minimal Linux)."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
        ppid = int(stat[stat.rindex(")") + 2 :].split()[1])
        raw = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
        return ppid, [a.decode("utf-8", "replace") for a in raw if a]
    except (OSError, ValueError):
        pass
    try:
        out = subprocess.run(
            ["ps", "-o", "ppid=", "-o", "args=", "-p", str(pid)],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        ).stdout.strip()
        head, _, args = out.partition(" ")
        return int(head), (args.split() if args else [])
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _is_wrapper(argv):
    if not argv:
        return False
    prog = os.path.basename(argv[0]).lstrip("-")
    if prog in WRAPPER_PROGRAMS:
        return True
    if prog in SHELLS:
        args = iter(argv[1:])
        for a in args:
            if a == "--" or a == "-" or not a.startswith(("-", "+")):
                return False  # the first non-option word: a script or command, no -c of the shell's own before it
            if a in SHELL_OPTIONS_WITH_ARGUMENT:
                next(args, None)  # its argument is not a script
            elif a.startswith("-") and not a.startswith("--") and "c" in a:
                return True
    return False


def long_lived_pid():
    """The pid to record: the nearest ancestor that is not a short-lived wrapper, or None.

    None when every ancestor up to init is a wrapper (`( sh -c "uv run ... take" & )`, cron, launchd) or the chain
    cannot be followed past a wrapper: each of those exits as `take` returns, so any pid recorded would only name a dead
    process; the time to live alone then bounds the lock. The direct parent is used only when it cannot be read at all."""
    parent = os.getppid()
    if parent <= 1:
        return None
    pid = parent
    seen_wrapper = False
    for _ in range(12):
        info = _proc_info(pid)
        if info is None:
            return None if seen_wrapper else parent
        ppid, argv = info
        if not _is_wrapper(argv):
            return pid
        seen_wrapper = True
        if ppid <= 1:
            return None
        pid = ppid
    return None


# ------------------------------------------------------------------------------------------------------ git, limits
def git_out(cwd, *args):
    try:
        r = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise ConfigError(f"cannot run git: {e}") from e
    if r.returncode != 0:
        raise ConfigError(
            f"not in a git repository ({r.stderr.strip() or 'git failed'})"
        )
    return r.stdout.strip()


def locate(cwd):
    """(worktree top level, absolute git common directory), both real paths."""
    top = Path(git_out(cwd, "rev-parse", "--show-toplevel")).resolve()
    common = Path(git_out(cwd, "rev-parse", "--git-common-dir"))
    if not common.is_absolute():
        common = Path(cwd) / common
    return top, common.resolve()


MAX_TTL_MINUTES = 1440


def positive_number(value, what):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not 0 < value <= MAX_TTL_MINUTES  # false for nan, inf and any huge number
    ):
        raise ConfigError(
            f"{what} must be a number of minutes above 0 and at most {MAX_TTL_MINUTES}, got {value!r}"
        )
    return float(value)


def ttl_minutes(top, flag):
    """--ttl over the worktree's ops/limits.yaml over the built-in."""
    if flag is not None:
        return positive_number(flag, "--ttl")
    path = Path(top) / "ops" / "limits.yaml"
    if path.is_file():
        import yaml

        try:
            doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as e:
            raise ConfigError(f"cannot read {path}: {e}") from e
        value = (
            ((doc or {}).get("time_boxes") or {}).get("merge_lock_ttl_minutes")
            if isinstance(doc, dict)
            else None
        )
        if value is not None:
            return positive_number(value, LIMIT_KEY)
    return float(DEFAULT_TTL_MINUTES)


# ------------------------------------------------------------------------------------------------------ the record
@dataclass
class Seen:
    """What one look at the lock file found: its bytes, its identity, and the record parsed from it if it is ours."""

    raw: bytes
    ident: tuple
    mtime: datetime
    rec: dict | None
    legacy: bool = False

    @property
    def holder(self):
        return str(self.rec.get("holder")) if self.rec else "unknown"

    def describe(self):
        if self.legacy:
            return f"unknown (a legacy lock, not a regular file: the old mkdir convention; modified {fmt(self.mtime)})"
        if self.rec:
            r = self.rec
            return (
                f"{r.get('holder')} (worktree {r.get('worktree')}, pid {r.get('pid')}, host {r.get('host')}) "
                f"took it at {r.get('acquired_at')}, expires {r.get('expires_at')}"
            )
        text = self.raw.decode("utf-8", "replace").strip()
        return f"unknown (a lock file not written by take: {text!r}; modified {fmt(self.mtime)})"

    def acquired(self):
        return (
            parse_ts(self.rec.get("acquired_at")) if self.rec else None
        ) or self.mtime


def look(path):
    """Read the lock file once, through one descriptor, so identity and bytes are of the same file. None if absent."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return None
    except OSError as e:
        if e.errno == errno.ELOOP:  # a symbolic link: not ours
            st = os.lstat(path)
            return Seen(
                b"",
                (st.st_dev, st.st_ino),
                datetime.fromtimestamp(st.st_mtime, UTC),
                None,
                True,
            )
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            mtime = datetime.fromtimestamp(st.st_mtime, UTC)
            os.close(fd)
            return Seen(b"", (st.st_dev, st.st_ino), mtime, None, True)
        f = os.fdopen(fd, "rb")
    except BaseException:
        with contextlib.suppress(OSError):
            os.close(fd)
        raise
    with f:
        raw = f.read()
    rec = None
    try:
        doc = json.loads(raw)
        if isinstance(doc, dict) and "token" in doc:
            rec = doc
    except ValueError:
        pass
    return Seen(
        raw, (st.st_dev, st.st_ino), datetime.fromtimestamp(st.st_mtime, UTC), rec
    )


def staleness(seen, ttl, now):
    """Why the lock is stale, or None when it is live: the taker's ttl, or a dead process on this host."""
    if seen.legacy:
        return None  # a legacy directory is never reclaimed
    age = now - seen.acquired()
    if age > timedelta(minutes=ttl):
        return f"older than the time to live ({ttl:g} minutes; age {int(age.total_seconds())} s)"
    rec = seen.rec
    if rec and rec.get("host") == socket.gethostname():
        pid = rec.get("pid")
        if (
            isinstance(pid, int)
            and not isinstance(pid, bool)
            and pid > 0
            and not pid_alive(pid)
        ):
            return f"its process {pid} on this host no longer exists"
    return None


# ------------------------------------------------------------------------------------------------ the file operations
@contextlib.contextmanager
def guard(common):
    """A short flock on the common directory: serialises take, reclaim and release among users of this tool."""
    try:
        fd = os.open(common, os.O_RDONLY)
    except OSError as e:
        raise ConfigError(f"cannot open {common}: {e}") from e
    try:
        deadline = time.monotonic() + GUARD_SECONDS
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as e:
                if e.errno not in (errno.EWOULDBLOCK, errno.EAGAIN, errno.EACCES):
                    raise ConfigError(f"cannot flock {common}: {e}") from e
                if time.monotonic() >= deadline:
                    raise ConfigError(
                        f"the guard on {common} stayed busy for {GUARD_SECONDS} s"
                    ) from e
                time.sleep(0.01)
        yield
    finally:
        os.close(fd)  # closing drops the flock


def _unique(common, what):
    return Path(common) / f"{LOCK_NAME}.{what}-{os.getpid()}-{secrets.token_hex(6)}"


def remove_observed(common, seen):
    """Remove the lock file only if it still is `seen`. True when removed; False when it was gone or was another file.

    Rename to a unique name (atomic: of racers over one file only one rename succeeds), then check from the moved
    file that it is the observed one; if it is not, a fresh lock was moved, so put it back with os.link."""
    lock_path = Path(common) / LOCK_NAME
    moved = _unique(common, "reclaim")
    try:
        os.rename(lock_path, moved)
    except FileNotFoundError:
        return False
    try:
        try:
            st = os.stat(moved)
            same = (
                st.st_dev,
                st.st_ino,
            ) == seen.ident and moved.read_bytes() == seen.raw
        except OSError:
            same = False
        if same:
            return True
        try:
            os.link(moved, lock_path)
        except FileExistsError:
            now = look(moved)
            print(
                "merge-lock: WARNING: a lock file that was not the stale one was moved aside and the name has been "
                f"taken again before it could be restored; the displaced record was: {now.raw.decode('utf-8', 'replace') if now else '?'}",
                file=sys.stderr,
            )
        return False
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(moved)


def write_private(common, text):
    path = _unique(common, "tmp")
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        try:
            os.write(fd, text.encode("utf-8"))
            os.fsync(fd)
        finally:
            os.close(fd)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(path)
        raise
    return path


def sweep(common, older_than=3600):
    """Remove this tool's own debris (temporary and reclaim files) older than an hour: a kill leaves them."""
    cutoff = time.time() - older_than
    for p in Path(common).glob(f"{LOCK_NAME}.*"):
        if p.name.startswith((f"{LOCK_NAME}.tmp-", f"{LOCK_NAME}.reclaim-")):
            with contextlib.suppress(OSError):
                if p.is_file() and p.stat().st_mtime < cutoff:
                    p.unlink()


# ------------------------------------------------------------------------------------------------------- commands
def attempt(common, top, name, ttl):
    """One try at the lock. (record, None) when taken, (None, seen) when held by a live lock; reports a reclaim."""
    lock_path = Path(common) / LOCK_NAME
    now = datetime.now(UTC).replace(microsecond=0)
    rec = {
        "token": secrets.token_hex(16),
        "holder": name,
        "worktree": str(top),
        "pid": long_lived_pid(),
        "host": socket.gethostname(),
        "acquired_at": fmt(now),
        "expires_at": fmt(now + timedelta(minutes=ttl)),
    }
    text = json.dumps(rec)
    with guard(common):
        sweep(common)
        tmp = write_private(common, text + "\n")
        try:
            for _ in range(5):
                try:
                    os.link(tmp, lock_path)
                    return rec, None
                except FileExistsError:
                    pass
                seen = look(lock_path)
                if seen is None:
                    continue  # released between the link and the look: try the link again
                why = staleness(seen, ttl, datetime.now(UTC))
                if why is None:
                    return None, seen
                if remove_observed(common, seen):
                    print(
                        f"merge-lock: reclaimed a stale lock ({why}); previous holder: "
                        f"{seen.raw.decode('utf-8', 'replace').strip()}",
                        file=sys.stderr,
                    )
                # whether or not we removed it, the next link decides: of many reclaimers only one link succeeds
            seen = look(lock_path)
            return None, seen
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(tmp)


# ------------------------------------------------------------------------------------------------------- the queue
def fmt_ticket(dt):
    return dt.astimezone(UTC).strftime(TICKET_TS_FORMAT)


def parse_ticket_ts(text):
    """A ticket's time: millisecond form as written here, or the plain form of the lock's own records; None if neither."""
    if not isinstance(text, str):
        return None
    try:
        return datetime.strptime(text, TICKET_TS_FORMAT).replace(tzinfo=UTC)
    except ValueError:
        return parse_ts(text)


@contextlib.contextmanager
def terminating():
    """While a ticket may exist, SIGTERM and SIGHUP end the run as SystemExit (143, 129), so `finally` removes it.

    Main thread only (a handler cannot be installed elsewhere); the previous handlers are restored."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return

    def stop(signum, _frame):
        raise SystemExit(128 + signum)

    previous = {}
    try:
        for sig in (signal.SIGTERM, signal.SIGHUP):
            previous[sig] = signal.signal(sig, stop)
        yield
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


@dataclass
class Ticket:
    name: str
    seq: int
    rec: dict


def _ticket_stale(rec, ttl, now):
    """Why a ticket is stale, or None: unreadable or future-dated time, older than the ttl, or its process is gone.

    The pid is the polling process itself, so on this host a dead pid is decisive; the ttl covers another host's
    ticket and a reused pid. A live waiter refreshes `seen_at` on every poll, so it is never older than the ttl."""
    seen = parse_ticket_ts(rec.get("seen_at"))
    if seen is None:
        return "its seen_at is not a time"
    if seen - now > FUTURE_SLACK:
        return f"its seen_at {rec.get('seen_at')} is dated in the future"
    if now - seen > timedelta(minutes=ttl):
        return f"not refreshed for longer than the time to live ({ttl:g} minutes)"
    pid = rec.get("pid")
    if (
        rec.get("host") == socket.gethostname()
        and isinstance(pid, int)
        and not isinstance(pid, bool)
        and pid > 0
        and not pid_alive(pid)
    ):
        return f"its process {pid} on this host no longer exists"
    return None


def _read_ticket(path):
    """The ticket's record, or None when the content is not one (not JSON, not an object, lacking the fields)."""
    try:
        with open(path, "rb") as f:
            doc = json.loads(f.read(65536))
    except (OSError, ValueError):
        return None
    if isinstance(doc, dict) and {"name", "pid", "host", "seen_at"} <= set(doc):
        return doc
    return None


def _queue(common, ttl, now):
    """The live tickets in order of sequence, after sweeping the stale ones. Call under `guard(common)`.

    A stale ticket is removed and reported on stderr. A `.q-` name that does not match the tool's, a directory, or
    content that is not the record is never removed unless it is a regular file of the tool's name older than an hour,
    and none of those is in the queue."""
    live = []
    for p in sorted(Path(common).glob(f"{LOCK_NAME}{TICKET_INFIX}*")):
        m = TICKET_NAME.match(p.name)
        if not m:
            continue
        try:
            st = os.lstat(p)
        except OSError:
            continue
        if not stat.S_ISREG(st.st_mode):
            continue
        rec = _read_ticket(p)
        if rec is None:
            if st.st_mtime < time.time() - DEBRIS_SECONDS:
                with contextlib.suppress(OSError):
                    p.unlink()
                print(
                    f"merge-lock: swept {p.name}: a file of the queue's name that is not a ticket, older than an hour",
                    file=sys.stderr,
                )
            continue
        why = _ticket_stale(rec, ttl, now)
        if why:
            with contextlib.suppress(FileNotFoundError):
                p.unlink()
            print(
                f"merge-lock: swept a stale ticket {p.name} ({why}); its record: {json.dumps(rec)}",
                file=sys.stderr,
            )
            continue
        live.append(Ticket(p.name, int(m.group(1)), rec))
    live.sort(key=lambda t: (t.seq, t.name))
    return live


def _write_ticket(common, name, rec):
    """Create or replace a ticket atomically: a private temporary name, then rename."""
    tmp = write_private(common, json.dumps(rec) + "\n")
    try:
        os.rename(tmp, Path(common) / name)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def _new_ticket(common, top, name, live, now):
    seq = max((t.seq for t in live), default=0) + 1
    ticket = f"{LOCK_NAME}.q-{seq:08d}-{secrets.token_hex(6)}"
    stamp = fmt_ticket(now)
    _write_ticket(
        common,
        ticket,
        {
            "name": name,
            "pid": os.getpid(),
            "host": socket.gethostname(),
            "worktree": str(top),
            "arrived_at": stamp,
            "seen_at": stamp,
        },
    )
    return ticket


def _drop_ticket(common, ticket):
    try:
        os.unlink(Path(common) / ticket)
    except FileNotFoundError:
        pass
    except OSError as e:
        print(f"merge-lock: could not remove its ticket {ticket}: {e}", file=sys.stderr)


# --------------------------------------------------------------------------------------------------- the wait measure
def kind_of(name):
    """The kind of a taker from the name it gives: `merge-gate`, `append` (`append --as <writer>`) or `other`."""
    word = str(name).split(" ", 1)[0]
    return word if word in ("merge-gate", "append") else "other"


def _last_n(raw):
    """The `n` of the last readable line of the measure file's bytes, else 0."""
    for line in reversed(raw[-8192:].splitlines()):
        try:
            doc = json.loads(line)
        except ValueError:
            continue
        n = doc.get("n") if isinstance(doc, dict) else None
        if isinstance(n, int) and not isinstance(n, bool):
            return n
    return 0


def measure_dir(env=None):
    """The per-user directory of the wait measure: the parent of the spool directory, found by the spool's own setting.

    There is one function for both: recordslib/spool.py's `resolve_dir` (the environment variable `GLASSBOX_SPOOL_DIR`,
    else `spool/` beside the watchdog's default heartbeat `~/.glassbox/watchdog-last-run`), made absolute, and this
    takes its parent. A watchdog run with its own `--spool-dir` or `--state-file` is not followed: the lock helper
    cannot know that option (the gate, which reads the spool directory it worked in, folds from that directory's parent)."""
    import importlib

    env = os.environ if env is None else env
    heartbeat = Path(os.path.expanduser("~/.glassbox/watchdog-last-run"))
    return (
        importlib.import_module("recordslib.spool")
        .resolve_dir(None, env, heartbeat)
        .parent
    )


def write_wait(directory, line):
    """Append one measure line (S0/WP22-R5) with the next `n`, under a short flock; keep the last WAITS_KEEP lines.

    The flock is the one on the per-user `directory` itself (every clone of this user shares the file, so the guard is
    the file's own directory, not a clone's common directory). One O_APPEND write; when the file is over the bound it is
    rewritten (a private name, written and fsynced, then a rename) with `n` kept. A missing directory is made. A
    temporary file left by a crash between the write and the rename is swept here once it is a day old."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / WAITS_NAME
    with guard(directory):
        cutoff = time.time() - 86400
        for stale in directory.glob(f"{WAITS_NAME}.tmp-*"):
            with contextlib.suppress(OSError):
                if stale.is_file() and stale.stat().st_mtime < cutoff:
                    stale.unlink()
        try:
            raw = path.read_bytes()
        except FileNotFoundError:
            raw = b""
        doc = {"n": _last_n(raw) + 1, **line}
        data = (json.dumps(doc) + "\n").encode("utf-8")
        if raw and not raw.endswith(b"\n"):
            data = b"\n" + data  # a torn last line is never joined to ours
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, data)
        finally:
            os.close(fd)
        rows = (raw + data).splitlines(keepends=True)
        if len(rows) > WAITS_KEEP:
            tmp = directory / f"{WAITS_NAME}.tmp-{os.getpid()}-{secrets.token_hex(6)}"
            try:
                fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
                try:
                    os.write(fd, b"".join(rows[-WAITS_KEEP:]))
                    os.fsync(fd)
                finally:
                    os.close(fd)
                os.replace(tmp, path)
            except BaseException:
                with contextlib.suppress(OSError):
                    os.unlink(tmp)
                raise


def record_wait(directory, name, outcome, info, started, monotonic, now):
    """Write the measure line of one call of `acquire`; a failure is a note on stderr and never changes the outcome."""
    try:
        holder = info.get("holder")
        write_wait(
            directory,
            {
                "ts": fmt(now()),
                "taker": str(name),
                "kind": kind_of(name),
                "wait_seconds": round(max(0.0, monotonic() - started), 3),
                "position": info.get("position", 0),
                "holder": holder,
                "outcome": outcome,
            },
        )
    except Exception as e:  # noqa: BLE001 - a measure failure of any kind never changes the take
        print(
            f"merge-lock: could not record the wait measure ({e}); the take is not affected",
            file=sys.stderr,
        )


def read_waits(directory=None):
    """The readable lines of the measure file of the per-user `directory` (default `measure_dir()`), in file order (a
    missing file is none; a malformed line is skipped)."""
    directory = measure_dir() if directory is None else directory
    try:
        text = (Path(directory) / WAITS_NAME).read_text(
            encoding="utf-8", errors="replace"
        )
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        try:
            doc = json.loads(line)
        except ValueError:
            continue
        if not isinstance(doc, dict):
            continue
        n, w = doc.get("n"), doc.get("wait_seconds")
        if (
            isinstance(n, int)
            and not isinstance(n, bool)
            and n > 0
            and doc.get("kind") in ("merge-gate", "append", "other")
            and parse_ts(doc.get("ts")) is not None
            and isinstance(w, (int, float))
            and not isinstance(w, bool)
            and 0 <= w < float("inf")  # false for nan, a negative or an infinite wait
        ):
            out.append(doc)
    return out


def acquire(
    common, top, name, ttl, wait, *, now=None, sleep=None, monotonic=None, poll=None
):
    """`_acquire`, and one line of the wait measure for the call (S0/WP22-R5): acquired or gave up.

    The line is written after the ticket is removed (`_acquire` has returned or raised). An interrupt or an error of the
    file system writes none (a SIGTERM or an interrupt while waiting ends the call with no line: the wait did not
    finish). A failure of the measure itself, an error or an interrupt while it is written, never changes the lock: an
    error is a note on stderr, an interrupt releases the lock just taken and propagates. Returns the lock record;
    raises `Held` as `_acquire` does."""
    now = now or (lambda: datetime.now(UTC))
    monotonic = monotonic or time.monotonic
    info = {}
    try:
        directory = measure_dir()
    except Exception:  # noqa: BLE001 - no measure, the take goes on (record_wait says so)
        directory = None
    started = monotonic()
    started = monotonic()
    try:
        rec = _acquire(
            common,
            top,
            name,
            ttl,
            wait,
            now=now,
            sleep=sleep,
            monotonic=monotonic,
            poll=poll,
            info=info,
        )
    except Held:
        record_wait(directory, name, "gave-up", info, started, monotonic, now)
        raise
    try:
        record_wait(directory, name, "acquired", info, started, monotonic, now)
    except (
        BaseException
    ):  # an interrupt while the measure is written: the lock is never left held by it
        _release_own(common, rec["token"])
        raise
    return rec


def _release_own(common, token):
    """Remove the lock if it is still the one with `token`; never raises."""
    with contextlib.suppress(Exception), guard(common):
        seen = look(Path(common) / LOCK_NAME)
        if seen is not None and seen.rec and seen.rec.get("token") == token:
            remove_observed(common, seen)


def _acquire(
    common,
    top,
    name,
    ttl,
    wait,
    *,
    now=None,
    sleep=None,
    monotonic=None,
    poll=None,
    info=None,
):
    """Take the lock in the order of arrival (S0/WP22-R1, R2): the one helper every taker of the lock uses.

    A taker takes a ticket (`glassbox-merge.lock.q-<sequence>-<random>`, the sequence the largest in the queue plus one,
    given under the short flock); only the head of the queue tries the lock, by `attempt`; the head removes its own
    ticket as it takes the lock. Every exit path removes the ticket: acquisition, timeout (`Held` is raised), an
    interrupt (SIGTERM and SIGHUP end the run as SystemExit) and any exception. A ticket left by a killed taker is
    swept by the next taker to read the queue (`_queue`). With wait 0 the taker refuses at once, leaving no ticket,
    when anyone is ahead. `now`, `sleep` and `monotonic` are injectable for tests. Returns the lock record.
    """
    now = now or (lambda: datetime.now(UTC))
    sleep = sleep or time.sleep
    monotonic = monotonic or time.monotonic
    poll = POLL_SECONDS if poll is None else poll
    info = {} if info is None else info
    lock_path = Path(common) / LOCK_NAME
    deadline = monotonic() + wait
    ticket = None
    with terminating():
        try:
            with guard(common):
                live = _queue(common, ttl, now())
                try:
                    arrival = look(lock_path)  # who held the lock at arrival
                except OSError:
                    arrival = None
                info["position"] = len(live)
                info["holder"] = arrival.holder if arrival else None
                if wait <= 0 and live:
                    raise Held(
                        look(lock_path), len(live), [t.rec["name"] for t in live]
                    )
                ticket = _new_ticket(common, top, name, live, now())
            while True:
                with guard(common):
                    live = _queue(common, ttl, now())
                    mine = next(
                        (i for i, t in enumerate(live) if t.name == ticket), None
                    )
                    if (
                        mine is None
                    ):  # swept or removed by someone: the place is lost, take one at the back
                        ticket = _new_ticket(common, top, name, live, now())
                        print(
                            "merge-lock: its ticket was gone; took a new place at the back of the queue",
                            file=sys.stderr,
                        )
                        continue
                    live[mine].rec["seen_at"] = fmt_ticket(now())
                    _write_ticket(common, ticket, live[mine].rec)
                seen = None
                if mine == 0:
                    rec, seen = attempt(common, top, name, ttl)
                    if rec is not None:
                        return rec
                if monotonic() >= deadline:
                    raise Held(
                        seen or look(lock_path),
                        mine,
                        [t.rec["name"] for t in live[:mine]],
                    )
                sleep(min(poll, max(0.0, deadline - monotonic())))
        finally:
            if ticket is not None:
                _drop_ticket(common, ticket)


def cmd_take(args):
    top, common = locate(Path.cwd())
    ttl = ttl_minutes(top, args.ttl)
    if args.wait < 0:
        raise ConfigError("--wait must be 0 or more seconds")
    try:
        rec = acquire(common, top, args.name, ttl, args.wait)
    except Held as e:
        print(
            f"merge-lock: refused, the lock is held by {e.holder}{e.queue_note}",
            file=sys.stderr,
        )
        return EXIT_HELD
    print(json.dumps(rec))
    return EXIT_OK


def cmd_release(args):
    _top, common = locate(Path.cwd())
    lock_path = Path(common) / LOCK_NAME
    with guard(common):
        seen = look(lock_path)
        if seen is None:
            print("merge-lock: no lock is held; nothing to release")
            return EXIT_OK
        if not seen.rec or seen.rec.get("token") != args.token:
            print(
                f"merge-lock: refused, that token is not the holder's; the lock is held by {seen.describe()}",
                file=sys.stderr,
            )
            return EXIT_NOT_HOLDER
        if remove_observed(common, seen):
            print(f"merge-lock: released the lock held by {seen.holder}")
        else:
            print("merge-lock: the lock was already gone; nothing to release")
        return EXIT_OK


def cmd_status(args):
    top, common = locate(Path.cwd())
    ttl = ttl_minutes(top, args.ttl)
    seen = look(Path(common) / LOCK_NAME)
    if seen is None:
        print("free")
        return EXIT_OK
    why = staleness(seen, ttl, datetime.now(UTC))
    line = f"held by {seen.describe()}"
    if why:
        line += f" [stale: {why}; the next take reclaims it]"
    print(line)
    return EXIT_OK


def _median(xs):
    xs = sorted(xs)
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def _p95(xs):
    """The nearest rank: the ceil(0.95 n)-th smallest."""
    xs = sorted(xs)
    return xs[-(-95 * len(xs) // 100) - 1]


def cmd_waits(args):
    """Per kind: the count, the median, the 95th percentile, the largest wait and the gave-up count. Read-only."""
    since = None  # the measure is per user: no repository is needed to read it
    if args.since is not None:
        since = parse_ts(args.since)
        if since is None:
            raise ConfigError(
                f"--since {args.since!r} is not a UTC time (YYYY-MM-DDTHH:MM:SSZ)"
            )
    rows = read_waits()
    if since is not None:
        rows = [r for r in rows if (parse_ts(r.get("ts")) or since) >= since]
    if not rows:
        print("no waits recorded" + (f" since {args.since}" if since else ""))
        return EXIT_OK
    kinds = {}
    for r in rows:
        kinds.setdefault(r["kind"], []).append(r)
    order = [k for k in ("merge-gate", "append", "other") if k in kinds]
    for kind in order + sorted(set(kinds) - set(order)):
        rs = kinds[kind]
        ws = [float(r["wait_seconds"]) for r in rs]
        gave = sum(1 for r in rs if r.get("outcome") == "gave-up")
        print(
            f"{kind}: count {len(rs)}, median {round(_median(ws), 3)} s, p95 {round(_p95(ws), 3)} s, "
            f"max {round(max(ws), 3)} s, gave-up {gave}"
        )
    return EXIT_OK


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        print(f"{self.prog}: error: {message}", file=sys.stderr)
        raise SystemExit(EXIT_USAGE)


def build_parser(prog=None):
    p = Parser(
        prog=prog or "records_lock.py",
        description="The merge lock (org/PROTOCOL.md section 12).",
    )
    sub = p.add_subparsers(dest="cmd", required=True, parser_class=Parser)
    t = sub.add_parser(
        "take", help="take the lock, or refuse (exit 3) naming the holder"
    )
    t.add_argument(
        "--as", dest="name", required=True, help="who takes it (a PM's name)"
    )
    t.add_argument(
        "--wait",
        type=float,
        default=0.0,
        metavar="SECONDS",
        help="keep trying this long (default 0)",
    )
    t.add_argument(
        "--ttl",
        type=float,
        default=None,
        metavar="MINUTES",
        help="time to live, over limits.yaml",
    )
    r = sub.add_parser("release", help="release the lock with the token take printed")
    r.add_argument("--token", required=True)
    s = sub.add_parser("status", help="print the holder or 'free'; changes nothing")
    s.add_argument(
        "--ttl",
        type=float,
        default=None,
        metavar="MINUTES",
        help="time to live for the stale note",
    )
    w = sub.add_parser(
        "waits",
        help="per kind of taker, the count, median, p95, largest wait and gave-ups; changes nothing",
    )
    w.add_argument(
        "--since",
        default=None,
        metavar="TS",
        help="only lines from this UTC time (YYYY-MM-DDTHH:MM:SSZ)",
    )
    return p


def main(argv=None, prog=None):
    args = build_parser(prog).parse_args(argv)
    try:
        return {
            "take": cmd_take,
            "release": cmd_release,
            "status": cmd_status,
            "waits": cmd_waits,
        }[args.cmd](args)
    except ConfigError as e:
        print(f"merge-lock: {e}", file=sys.stderr)
        return EXIT_USAGE
    except OSError as e:
        print(f"merge-lock: file system error: {e}", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
