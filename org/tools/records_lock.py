"""The merge lock: `merge-lock take | release | status` (S0/WP2b, R1 to R3; org/PROTOCOL.md section 12).

One lock, one file, for every worktree of a clone on one machine: `<git common dir>/glassbox-merge.lock`. A PM takes it
for the short merge step (fetch, re-merge, affected tests, push) and releases it. Run as

    uv run python org/tools/records_lock.py take --as <name> [--wait <seconds>] [--ttl <minutes>]
    uv run python org/tools/records_lock.py release --token <token>
    uv run python org/tools/records_lock.py status [--ttl <minutes>]

`take` prints one JSON line on stdout (token, holder, worktree, pid, host, acquired_at, expires_at); the lock file holds
exactly that line. The token is the credential `release` needs. `status` prints `free` or the holder and never changes
anything. The tool never runs git beyond `rev-parse` and never writes outside the git common directory.

Exit statuses: 0 success (also `release` of a lock nobody holds, which it notes); 2 usage or configuration error (also
a directory that is not in a git repository, a bad `--ttl`, a bad limit); 3 `take` refused because the lock is held
(the holder, its worktree and the time it took the lock are named; `--wait` retries until the time is up); 4 `release`
refused because the token is not the holder's. Nothing else is ever returned and nothing ends in a traceback: a failure
of the file system (a full disk, say) is reported as exit 2 with its message.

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
import secrets
import socket
import stat
import subprocess
import sys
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

EXIT_OK, EXIT_USAGE, EXIT_HELD, EXIT_NOT_HOLDER = 0, 2, 3, 4


class ConfigError(Exception):
    """A usage or configuration problem: exit status 2."""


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


def cmd_take(args):
    top, common = locate(Path.cwd())
    ttl = ttl_minutes(top, args.ttl)
    if args.wait < 0:
        raise ConfigError("--wait must be 0 or more seconds")
    deadline = time.monotonic() + args.wait
    while True:
        rec, seen = attempt(common, top, args.name, ttl)
        if rec is not None:
            print(json.dumps(rec))
            return EXIT_OK
        if time.monotonic() >= deadline:
            holder = seen.describe() if seen else "someone who has just released it"
            print(f"merge-lock: refused, the lock is held by {holder}", file=sys.stderr)
            return EXIT_HELD
        time.sleep(min(0.2, max(0.0, deadline - time.monotonic())))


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
    return p


def main(argv=None, prog=None):
    args = build_parser(prog).parse_args(argv)
    try:
        return {"take": cmd_take, "release": cmd_release, "status": cmd_status}[
            args.cmd
        ](args)
    except ConfigError as e:
        print(f"merge-lock: {e}", file=sys.stderr)
        return EXIT_USAGE
    except OSError as e:
        print(f"merge-lock: file system error: {e}", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
