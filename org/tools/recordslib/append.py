"""`append <record-path> '<json>' --as <writer>`: one line to a JSON-lines record, if the writer may (S0/WP2a R14).

Exit codes: 0 written; 1 the line breaks the record's schema (or names an alarm that cannot be closed), the failing
path on standard error; 2 the tool cannot write (an unknown record, a record whose `via` is not append or post or that
is not JSON lines, unreadable data, bad arguments); 3 the writer is not listed for the record. On any refusal nothing
is written. The file is opened for append and never rewritten, so an earlier line cannot change. A record that is a
symlink, or whose directories resolve outside the root, is refused (2); a caller-supplied `ts` before `exempt_before`
is refused (1, `/ts`), and so is one more than 2 minutes ahead of the clock or of `--now` (1, `/ts`; S0/WP2c R8).
The final component is opened with O_NOFOLLOW and checked to be a regular file, so a swap to a symlink after the early
check cannot redirect the write. Accepted limits: the directory components are checked early, not race-free, and hard
links are not detected.

The merge lock (S0/WP2b R10). append takes the merge gate's own lock (records_lock.py, the file
`<git common dir>/glassbox-merge.lock`, not a second lock) around its read of the record, its check and its write, so two
concurrent appends cannot both pass the check on the same read. It holds it for those seconds only, never across a git
operation, and releases it on success, on refusal and on any exception. `--wait SECONDS` (default 30) bounds the wait;
then it refuses with exit 2, naming the holder. A caller that already holds the lock (a PM appending inside its own
merge step) passes `--lock-token TOKEN`, the token `merge-lock take` printed: append checks it is the holder's (else
exit 2), then neither takes nor releases the lock. A root that is not in a git repository has no lock to take.
`--wait` must be a finite number of seconds, 0 or more (else 2, checked first). A root is unlocked only when git says
it is no repository and no `.git` exists at or above it; any other failure to locate the lock is exit 2. SIGTERM and
SIGHUP while the lock is held release it (exit 143, 129). A file of the tree that the scratch copy for the check cannot read is
exit 2, `cannot run check: <first path> unreadable (and N more)`.

A raised alarm (state `open` in alarm.schema.yaml) also gets its item (S0/WP24-R4): after the alarm line, under the same
lock, the next `IN-ACE-<n>` (the larger of the tree's and origin/dev's last number, plus one) is appended as text at the
end of `items` in ops/inbox/ACE.yaml, in the pile its trigger's triage gives. If the item cannot be written the alarm
line stays, the exit is 2 and the message says so; the watchdog's `inbox-incomplete` check copies the item. A closing
record writes no item. `--help` lists each trigger of org/signals.yaml with its closers (S0/WP24-R6).

Two limits, by design: `check` is the second gate (append validates one line; the whole-log rules, such as duplicate
alarm ids, the register tier and unplanned units, run in `check`), and `--as` is self-declared, an honest-caller
guard and not authentication.

Writers (`--as`): `ACE`; a PM, `S0` to `S10` (`S0` is S0's delivery PM, as in org/records.yaml; `S0-delivery` says the
same; S0's gate PM is `S0-gate`); any other agent by its name (`python-developer`, `auditor`, `watchdog`,
`chief-engineer`, and the role tokens `asker`, `answerer`, `scout`). A writer holds these tokens of org/records.yaml:
ACE: ACE, any-agent. A PM: any-PM, any-agent, and own-PM for its subsystem (S0: S0-delivery too). S0-gate: any-PM,
any-agent, S0-gate. An agent: its own name and any-agent.

Beyond the token, three rules of the entry itself (R14), checked once the line is valid:
- own-PM: in a path with `<S>`, the path's subsystem is the PM's own; in a record with no `<S>` (the register), the
  entry's `subsystem` is the PM's own and its `by` is `PM`;
- the register's `by` is the writer's: ACE is ACE, S0-gate is office, a PM is PM, the auditor is auditor;
- an alarm record that closes an alarm comes from a closer org/signals.yaml names for that alarm's trigger, and its
  `raised_by` is that closer.
"""

import argparse
import contextlib
import errno
import io
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import records_lock
import yaml
from redact import redact_json

from recordslib.check import run_check
from recordslib.cutoff import load_cutoff, parse_ts
from recordslib.errors import ToolError
from recordslib.loader import SCHEMAS, load_catalogue, pattern_regex
from recordslib.rules.clock import future_ts_message
from recordslib.schemas import SchemaRegistry
from recordslib.yamlio import YamlError, load_yaml, read_jsonl

DEFAULT_ROOT = Path(__file__).resolve().parents[3]
VIA = ("append", "post")
DEFAULT_WAIT = 30.0
_PM = re.compile(r"^S([0-9]|10)$")
_NAME = re.compile(r"^[a-z][a-z-]*$")
# The register's `by` for each writer (as the register rules read it).
_REGISTER_BY = {"ACE": "ACE", "S0-gate": "office", "auditor": "auditor"}
# A closing alarm's `raised_by` names its closer: ACE is ACE, S0 is S0's gate PM.
_CLOSER_OF_RAISED_BY = {"ACE": "ACE", "S0": "S0-gate"}
_RAISED_BY_OF_CLOSER = {v: k for k, v in _CLOSER_OF_RAISED_BY.items()}
INBOX = "ops/inbox/ACE.yaml"
_ITEM_NUMBER = re.compile(r"^- id: IN-ACE-(\d+)[ \t]*$", re.MULTILINE)


def _closer_words(closer: str) -> str:
    """A closer as a writer types it: the `--as` and the `raised_by` its closing record carries (S0-gate writes S0)."""
    return f"--as {closer} (raised_by: {_RAISED_BY_OF_CLOSER.get(closer, closer)})"


def _closers_words(listed) -> str:
    return " or ".join(_closer_words(c) for c in listed) or "no one"


class Refusal(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


class Who:
    """A writer, as `--as` names it, and the tokens of org/records.yaml it holds."""

    def __init__(self, name: str):
        self.name = name
        self.subsystem: str | None = (
            None  # set for a PM that is the own-PM of its subsystem
        )
        self.is_pm = False
        if name == "ACE":
            self.tokens = {"ACE", "any-agent"}
        elif name == "S0-gate":
            self.is_pm = True
            self.tokens = {"S0-gate", "any-PM", "any-agent"}
        elif name in ("S0", "S0-delivery"):
            self.is_pm, self.subsystem = True, "S0"
            self.tokens = {"S0-delivery", "any-PM", "any-agent"}
        elif _PM.match(name):
            self.is_pm, self.subsystem = True, name
            self.tokens = {"any-PM", "any-agent"}
        elif _NAME.match(name):
            self.tokens = {name, "any-agent"}
        else:
            raise Refusal(
                2,
                f"--as {name!r} is not a writer: ACE, S0 to S10, S0-gate, S0-delivery or an agent's name",
            )

    @property
    def own_pm(self) -> bool:
        return self.subsystem is not None


def _find_record(root: Path, catalogue: dict, arg: str):
    p = Path(arg)
    if p.is_absolute():
        try:
            p = p.relative_to(root)
        except ValueError:
            raise Refusal(2, f"{arg}: outside the root {root}") from None
    parts = p.as_posix().split("/")
    if ".." in parts or "" in parts or parts[0] == ".":
        raise Refusal(2, f"{arg}: not a path inside the repository (relative, no `..`)")
    rel = "/".join(parts)
    for spec in catalogue["records"]:
        if pattern_regex(spec["path"]).fullmatch(rel):
            return rel, spec
    raise Refusal(2, f"{rel}: not a record of org/records.yaml")


def _no_escape(root: Path, rel: str):
    """Refuse (2) a record that is a symlink, or whose directories lead outside the root."""
    target = root / rel
    if target.is_symlink():
        raise Refusal(2, f"{rel} is a symlink; append writes only a regular file")
    try:
        mode = os.lstat(target).st_mode
    except FileNotFoundError:
        mode = None
    except OSError as e:
        raise Refusal(2, f"cannot read {rel}: {e}") from e
    if mode is not None and not stat.S_ISREG(mode):
        raise Refusal(2, f"{rel} is not a regular file; append writes only a log")
    real_root = root.resolve()
    try:
        target.parent.resolve().relative_to(real_root)
    except ValueError:
        raise Refusal(
            2, f"{rel}: its directory resolves outside the root {real_root}"
        ) from None


def _write_line(target: Path, data: bytes):
    """Append `data` to a regular file, never following a symlink in the final component (exit 2 on refusal).

    O_NOFOLLOW makes the open itself refuse a symlink, so a swap between the early check and here cannot redirect the
    write; the descriptor is then checked to be a regular file before anything is written.
    """
    try:
        fd = os.open(
            target,
            os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK,
            0o644,
        )
    except OSError as e:
        why = " (a symlink is refused)" if e.errno == errno.ELOOP else ""
        raise Refusal(2, f"cannot write {target.name}: {e}{why}") from e
    with os.fdopen(fd, "ab") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise Refusal(2, f"{target.name} is not a regular file")
        try:
            f.write(data)
        except OSError as e:
            raise Refusal(2, f"cannot write {target.name}: {e}") from e


def _path_subsystem(pattern: str, rel: str) -> str | None:
    if pattern.endswith("/"):
        return None
    ps, rs = pattern.split("/"), rel.split("/")
    if len(ps) != len(rs):
        return None
    for a, b in zip(ps, rs, strict=True):
        if a == "<S>":
            return b
    return None


def _writer_check(who: Who, spec: dict, rel: str, writers: list):
    """Refuse (3) a writer holding no listed token; return whether the listing rests on own-PM."""
    held = [t for t in writers if t in who.tokens]
    if held:
        return
    if "own-PM" in writers and who.own_pm:
        sub = _path_subsystem(spec["path"], rel)
        if sub is not None and sub != who.subsystem:
            raise Refusal(
                3,
                f"{who.name} is the PM of {who.subsystem} only; {rel} belongs to {sub}",
            )
        return
    raise Refusal(
        3,
        f"{who.name} is not a writer of {spec['path']} (writers: {', '.join(writers)})",
    )


def _entry_checks(who: Who, spec: dict, rel: str, line: dict, root: Path):
    """The rules of the entry itself, for a line that has passed its schema (exit 3 on a breach)."""
    writers = spec.get("writers") or []
    held = [t for t in writers if t in who.tokens]
    # listed only as own-PM, and the record has no `<S>` in its path: the entry says whose it is
    entry_scoped = (
        not held
        and "own-PM" in writers
        and who.own_pm
        and _path_subsystem(spec["path"], rel) is None
    )
    if entry_scoped and line.get("subsystem") != who.subsystem:
        raise Refusal(
            3,
            f"{who.name} writes only entries about {who.subsystem}, not {line.get('subsystem')!r}",
        )
    if entry_scoped and "by" in line and line["by"] != "PM":
        raise Refusal(
            3, f"{who.name} writes only `by: PM` entries, not `by: {line['by']}`"
        )
    if spec.get("schema") == "register.schema.yaml":
        expected = "PM" if who.is_pm and who.name != "S0-gate" else None
        expected = _REGISTER_BY.get(who.name, expected)
        if expected is not None and line.get("by") != expected:
            raise Refusal(
                3,
                f"{who.name} writes register entries `by: {expected}`, not `by: {line.get('by')}`",
            )
    if spec.get("schema") == "alarm.schema.yaml" and line.get("state") == "closed":
        _closing_check(who, rel, line, root)


def _closing_check(who: Who, rel: str, line: dict, root: Path):
    sig = root / "org/signals.yaml"
    try:
        signals = load_yaml(sig.read_text(encoding="utf-8"))
        closers = {a["id"]: a.get("closers") or [] for a in signals["alarms"]}
    except (OSError, UnicodeDecodeError, YamlError, KeyError, TypeError) as e:
        raise Refusal(
            2, f"cannot read the alarms of org/signals.yaml to find the closers: {e}"
        ) from e
    log = root / rel
    raised: dict[str, dict] = {}
    closed: set[str] = set()
    if log.is_file():
        try:
            text = log.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            raise Refusal(2, f"cannot read {rel}: {e}") from e
        for _, obj, err in read_jsonl(text):
            if err is not None or not isinstance(obj, dict):
                continue
            if obj.get("state") == "closed":
                closed.add(obj.get("closes"))
            else:
                raised[obj.get("id")] = obj
    target = line["closes"]
    if target not in raised:
        raise Refusal(1, f"/closes: {target} is not an alarm raised in {rel}")
    if target in closed:
        raise Refusal(1, f"/closes: {target} is already closed")
    trigger = raised[target].get("trigger")
    if trigger not in closers:
        raise Refusal(
            1,
            f"/closes: {target} has trigger {trigger!r}, not an alarm of org/signals.yaml",
        )
    listed = closers[trigger]
    as_token = who.name if who.name in ("ACE", "S0-gate") else None
    claimed = _CLOSER_OF_RAISED_BY.get(line.get("raised_by"))
    if as_token not in listed:
        raise Refusal(
            3,
            f"{who.name} may not close {target} ({trigger}); org/signals.yaml gives {trigger} these closers: "
            f"{_closers_words(listed)}; a raiser is not a closer unless listed",
        )
    if claimed != as_token:
        raise Refusal(
            3,
            f"/raised_by: {line.get('raised_by')!r} does not match --as {who.name}; "
            f"a close by {who.name} carries raised_by: {_RAISED_BY_OF_CLOSER[who.name]}",
        )


def _last_number(text: str) -> int:
    return max((int(n) for n in _ITEM_NUMBER.findall(text)), default=0)


def _origin_last(root: Path) -> int:
    """The last `IN-ACE-<n>` number of the inbox on origin/dev; 0 when there is none to read (no such ref, no git).

    Limits: `_ITEM_NUMBER` sees only a plain `- id: IN-ACE-<n>` line (a quoted id is invisible to it), and
    `origin/dev:<path>` is relative to the repository's top, so a `--root` that is a subdirectory reads the wrong file."""
    try:
        r = subprocess.run(
            ["git", "-C", str(root), "show", f"origin/dev:{INBOX}"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return 0
    return _last_number(r.stdout) if r.returncode == 0 else 0


def _write_item(root: Path, line: dict, origin_last: int) -> str:
    """Append the raised alarm's item to the ACE's inbox as text at the end of `items`; return its id (S0/WP24-R4).

    Called after the alarm line is written, under the same lock. Any failure is `Refusal(2)` saying the alarm was written
    and its item was not; the watchdog's `inbox-incomplete` check then copies the item."""
    try:
        signals = load_yaml((root / "org/signals.yaml").read_text(encoding="utf-8"))
        triage = {a["id"]: a.get("triage") for a in signals["alarms"]}[line["trigger"]]
        _no_escape(root, INBOX)
        target = root / INBOX
        old = target.read_text(encoding="utf-8") if target.exists() else ""
        item = {
            "id": f"IN-ACE-{max(_last_number(old), origin_last) + 1}",
            "ts": line["ts"],
            "source": line["raised_by"],
            "kind": "alarm",
            "text": line["text"],
            "refs": [line["id"]],
            "pile": "now" if triage == "now" else "office",
            "state": "open",
        }
        block = yaml.safe_dump(
            [item], sort_keys=False, width=120, allow_unicode=True
        ).encode()
        empty = re.search(r"^items:[ \t]*\[\][ \t]*$", old, re.MULTILINE)
        if not old:
            new = b"owner: ACE\nitems:\n" + block
        elif empty:
            new = (old[: empty.start()] + "items:\n").encode() + block
        else:
            new = b"" if old.endswith("\n") else b"\n"
            new += block
        whole = (new if not old or empty else old.encode() + new).decode()
        doc = load_yaml(whole)
        if doc["items"][-1] != item:
            raise ValueError(f"{INBOX} does not end with its items list")
        bad = list(SchemaRegistry(root / SCHEMAS).validate("inbox.schema.yaml", doc))
        if bad:
            raise ValueError("; ".join(f"{p}: {m}" for p, m in bad))
        if not old or empty:
            tmp = target.with_name(target.name + ".append-tmp")
            tmp.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(whole, encoding="utf-8")
            os.replace(tmp, target)
        else:
            _write_line(target, new)
    except (Refusal, OSError, ValueError, KeyError, TypeError, YamlError) as e:
        raise Refusal(
            2,
            f"the alarm was written and its item was not written to {INBOX}: {e}; the watchdog's inbox-incomplete "
            "check copies it after gates.latency_target_hours",
        ) from e
    return item["id"]


def _scratch_root(root: Path, scratch: Path, rel: str, content: bytes) -> Path:
    """A copy of the root for a rule run: `org`, `ops` and `docs` copied, every other entry linked, `rel` set to `content`.

    The rules read other files of the root (the lifecycle, the alarms, the documents), so they are run over a root,
    not over a string; the real tree is never written. Linked entries are only read, by their existence.
    """
    out = scratch / "root"
    out.mkdir()
    for entry in root.iterdir():
        if entry.name in ("org", "ops", "docs") and entry.is_dir():
            shutil.copytree(entry, out / entry.name, symlinks=True)
        else:
            (out / entry.name).symlink_to(entry)
    target = out / rel
    try:
        target.parent.resolve().relative_to(out.resolve())
    except ValueError:
        raise Refusal(2, f"{rel}: its directory resolves outside the root") from None
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)  # a copied link or mode is never written through
    target.write_bytes(content)
    return out


def _unreadable_message(root, error):
    """`cannot run check: <first path> unreadable` (and N more) for the copy's error list, in one line."""
    try:
        paths = [str(item[0]) for item in error.args[0]]
    except (IndexError, TypeError, KeyError):
        paths = []
    if not paths:
        return f"cannot run check: {error}"
    first = paths[0]
    with contextlib.suppress(ValueError):
        first = Path(first).relative_to(root).as_posix()
    more = f" (and {len(paths) - 1} more)" if len(paths) > 1 else ""
    return f"cannot run check: {first} unreadable{more}"


def _added_findings(root, rel, existing, data, now):
    """The findings `check` gives over the record with the new line that it does not give without it (S0/WP2c R12).

    Compared as a set of (rule, path, line, message): a finding already in the file is in both runs and never blocks;
    one the line adds, on itself or on an earlier line (a duplicate id, a second close), is in the second only.
    """

    def findings(content):
        with tempfile.TemporaryDirectory(prefix="records-append-") as tmp:
            scratch = _scratch_root(root, Path(tmp), rel, content)
            with contextlib.redirect_stderr(
                io.StringIO()
            ):  # rule warnings name the scratch root
                return run_check(scratch, now)[0]

    try:
        after = findings(existing + data)
        if not after:  # the usual case: a clean tree stays clean, one run
            return []
        before = set(findings(existing))
    except shutil.Error as e:  # a file of the tree that the scratch copy cannot read
        raise Refusal(2, _unreadable_message(root, e)) from e
    except OSError as e:
        raise Refusal(2, f"cannot run check: {e}") from e
    return [f for f in after if f not in before]


# The names used from records_lock: locate, ttl_minutes, acquire (the one helper that `records_lock.py take` uses too: a
# first-in first-out queue, S0/WP22-R1), Held, look, guard, remove_observed, LOCK_NAME, ConfigError.
@contextlib.contextmanager
def _merge_lock(root: Path, who: Who, wait: float, token: str | None):
    """The merge gate's lock (records_lock.py, the same file) around append's read, check and write (S0/WP2b R10).

    Taken for those seconds only, never across a git operation; waits up to `wait` seconds and then refuses (2) naming
    the holder; released on success, refusal and any exception. A caller that holds the lock passes its `token`: it is
    checked to be the holder's and the lock is then neither taken again nor released here. A root that is not in a git
    repository has no common directory to hold a lock in and no merge gate: append then runs without one.
    """
    lock = records_lock
    located = _locate(lock, root)
    if located is None:
        yield  # no repository anywhere above the root: no merge gate, no lock
        return
    top, common = located
    if token is not None:
        _check_token(lock, common, token)
        yield  # the caller's lock: not taken again, not released here
        return
    with _terminating():
        rec = _take(lock, common, top, who, wait)
        try:
            yield
        finally:
            _release(lock, common, rec["token"])


def _locate(lock, root):
    """(top, common dir) of the root's repository; None only for a root that is certainly in no repository.

    None needs both: git ran and said `fatal: not a git repository` (exit 128), and no `.git` entry (file or
    directory) exists at the root or above it. Anything else (git missing, a timeout, dubious ownership, a corrupt
    repository, a `.git` above) is exit 2: records_lock cannot tell these apart, so the reason is read here."""
    try:
        return lock.locate(root)
    except lock.ConfigError as first:
        why = str(first)
    try:
        r = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(root),
            env={**os.environ, "LC_ALL": "C"},
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as e:
        raise Refusal(2, f"cannot locate the merge lock: cannot run git: {e}") from e
    if r.returncode == 0:
        raise Refusal(2, f"cannot locate the merge lock: {why}")
    if r.returncode == 128 and r.stderr.startswith("fatal: not a git repository"):
        here = Path(root).resolve()
        for d in (here, *here.parents):
            if os.path.lexists(d / ".git"):
                raise Refusal(
                    2, f"cannot locate the merge lock: a .git exists at {d}, {why}"
                )
        return None
    raise Refusal(2, f"cannot locate the merge lock: {r.stderr.strip() or why}")


def _terminating():
    """While the lock may be held, SIGTERM and SIGHUP end the run as SystemExit (143, 129), so `finally` releases it.

    The one implementation is records_lock's (`terminating`), which `acquire` installs around its ticket too."""
    return records_lock.terminating()


def _check_token(lock, common, token):
    try:
        seen = lock.look(Path(common) / lock.LOCK_NAME)
    except OSError as e:
        raise Refusal(2, f"cannot read the merge lock: {e}") from e
    if seen is None or not seen.rec or seen.rec.get("token") != token:
        held = seen.describe() if seen else "nobody"
        raise Refusal(
            2, f"--lock-token is not the holder's of the merge lock, held by {held}"
        )


def _take(lock, common, top, who, wait):
    try:
        ttl = lock.ttl_minutes(top, None)
        return lock.acquire(common, top, f"append --as {who.name}", ttl, wait)
    except lock.Held as e:
        raise Refusal(
            2,
            f"the merge lock is held by {e.holder}{e.queue_note}; waited {wait:g} s (a merge step can take minutes: "
            "try again, or raise --wait)",
        ) from e
    except (lock.ConfigError, OSError) as e:
        raise Refusal(2, f"cannot take the merge lock: {e}") from e


def _release(lock, common, token):
    try:
        with lock.guard(common):
            seen = lock.look(Path(common) / lock.LOCK_NAME)
            if seen is not None and seen.rec and seen.rec.get("token") == token:
                lock.remove_observed(common, seen)
    except (lock.ConfigError, OSError) as e:
        print(
            f"records.py: append could not release the merge lock: {e}", file=sys.stderr
        )


def _closers_help(root: Path) -> str:
    """Each alarm trigger of the root's org/signals.yaml with its closers, read when the help is printed (S0/WP24-R6)."""
    try:
        signals = load_yaml((root / "org/signals.yaml").read_text(encoding="utf-8"))
        lines = [
            f"  {a['id']}: closed by {_closers_words(a.get('closers') or [])}"
            for a in signals["alarms"]
        ]
    except (OSError, UnicodeDecodeError, YamlError, KeyError, TypeError) as e:
        return f"the closers could not be read from org/signals.yaml: {e}"
    return (
        "closing an alarm (from org/signals.yaml): write --as and the raised_by shown; a raiser is not a closer "
        "unless listed:\n" + "\n".join(lines)
    )


def _parser(root: Path = DEFAULT_ROOT) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="records.py append",
        description="append one line to a JSON-lines record, if the writer is listed for it in org/records.yaml",
        epilog=_closers_help(root),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("record", help="the record's path, relative to the root")
    p.add_argument("json", help="the line, a JSON object")
    p.add_argument("--as", dest="writer", required=True, help="the writer")
    p.add_argument(
        "--root",
        default=str(DEFAULT_ROOT),
        help="the repository root (default: this checkout)",
    )
    p.add_argument(
        "--now", help="the time to use as now, UTC (default: the clock), for `ts`"
    )
    p.add_argument(
        "--wait",
        type=float,
        default=DEFAULT_WAIT,
        metavar="SECONDS",
        help=f"how long to wait for the merge lock before refusing, exit 2 (default {DEFAULT_WAIT:g})",
    )
    p.add_argument(
        "--lock-token",
        metavar="TOKEN",
        help="the token of a merge lock the caller already holds (`merge-lock take`): append then does not take it",
    )
    return p


def _no_constant(name):
    raise ValueError(f"{name} is not JSON")


def _append(args) -> str:
    if not math.isfinite(args.wait) or args.wait < 0:
        raise Refusal(
            2, f"--wait {args.wait!r} must be a finite number of seconds, 0 or more"
        )
    root = Path(args.root)
    if not root.is_dir():
        raise Refusal(2, f"--root {root} is not a directory")
    if args.now is None:
        now = datetime.now(UTC).replace(microsecond=0)
    else:
        now = parse_ts(args.now)
        if now is None:
            raise Refusal(2, f"--now {args.now!r} is not a UTC time")
    who = Who(args.writer)
    try:
        line = json.loads(args.json, parse_constant=_no_constant)
    except ValueError as e:
        raise Refusal(2, f"the line is not JSON: {e}") from e
    line = redact_json(
        line, root
    )  # the repository is public: no local path or host name enters a record
    catalogue = load_catalogue(root)
    rel, spec = _find_record(root, catalogue, args.record)
    _no_escape(root, rel)
    if spec.get("via") not in VIA:
        raise Refusal(2, f"{rel}: its `via` is {spec.get('via')!r}, not append or post")
    if spec["kind"] != "jsonl":
        raise Refusal(2, f"{rel}: a {spec['kind']} record, not a JSON-lines log")
    writers = spec.get("writers")
    if not isinstance(writers, list) or not writers:
        raise Refusal(2, f"{rel}: org/records.yaml lists no writers for it")
    _writer_check(who, spec, rel, writers)
    schema = spec.get("schema")
    if not schema:
        raise Refusal(2, f"{rel}: org/records.yaml names no schema for it")
    registry = SchemaRegistry(root / SCHEMAS)
    if not registry.exists(schema):
        raise Refusal(2, f"org/schemas/{schema} does not exist")
    bad = registry.invalid(schema)
    if bad is not None:
        raise Refusal(2, f"org/schemas/{schema} is not a valid schema: {bad}")
    cutoff = load_cutoff(catalogue)
    if cutoff is None:
        raise Refusal(
            2, "org/records.yaml has no readable `exempt_before` (the cutoff for `ts`)"
        )
    given_ts = isinstance(line, dict) and "ts" in line
    if isinstance(line, dict) and not given_ts:
        line = {"ts": now.strftime("%Y-%m-%dT%H:%M:%SZ"), **line}
    errors = [f"{ptr}: {msg}" for ptr, msg in registry.validate(schema, line)]
    if not errors and given_ts:
        ts = parse_ts(line["ts"])
        if ts is not None and cutoff.exempts(ts):
            errors.append(
                f"/ts: {line['ts']} is before exempt_before {cutoff.utc:%Y-%m-%dT%H:%M:%SZ}; a line is never backdated into the exempt past"
            )
        elif ts is not None and (late := future_ts_message(ts, now)):
            errors.append(f"/ts: {late}")
    if errors:
        raise Refusal(1, "\n".join(errors))
    raises = schema == "alarm.schema.yaml" and line.get("state") == "open"
    origin_last = _origin_last(root) if raises else 0  # a git read, before the lock
    with _merge_lock(root, who, args.wait, args.lock_token):
        _entry_checks(who, spec, rel, line, root)
        target = root / rel
        existing = b""
        if target.exists():
            try:
                existing = target.read_bytes()
            except OSError as e:
                raise Refusal(2, f"cannot read {rel}: {e}") from e
            if existing and not existing.endswith(b"\n"):
                raise Refusal(
                    2,
                    f"{rel} does not end with a newline; append never repairs an earlier line",
                )
        data = (json.dumps(line, ensure_ascii=False, allow_nan=False) + "\n").encode()
        added = _added_findings(root, rel, existing, data, now)
        if added:
            raise Refusal(1, "\n".join(f.format() for f in added))
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise Refusal(2, f"cannot write {rel}: {e}") from e
        _write_line(target, data)
        number = existing.count(b"\n") + 1
        done = f"appended {rel}:{number}"
        if raises:
            done += f"; item {_write_item(root, line, origin_last)} in {INBOX}"
        return done


def main(argv) -> int:
    where = argparse.ArgumentParser(add_help=False, exit_on_error=False)
    where.add_argument("--root", default=str(DEFAULT_ROOT))
    try:
        root = Path(where.parse_known_args(argv)[0].root)
    except argparse.ArgumentError:
        root = DEFAULT_ROOT
    try:
        args = _parser(root).parse_args(argv)
    except SystemExit as e:
        if e.code in (0, None):
            raise
        return 2
    try:
        done = _append(args)
    except Refusal as e:
        print(f"records.py: append refused: {e}", file=sys.stderr)
        return e.code
    except ToolError as e:
        print(f"records.py: append cannot run: {e}", file=sys.stderr)
        return 2
    print(done)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
