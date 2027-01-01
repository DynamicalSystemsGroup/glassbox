"""The spool of queued requests (S0/WP22-R3): a repository record that a party which must not take the merge lock asks
the next lock holder to commit.

Stdlib only, so that the watchdog (a `uv run --script` with PyYAML alone) can load it by path. It defines the request file,
its atomic writer, its reader and the drain; the drain knows no kind of request: each kind's applier is passed in by the
caller. The one kind defined here is `lock-wait-summary` (S0/WP22-R5): `lock_wait_request` builds it from the lock helper's
measure lines, and the merge gate, which alone makes and applies it, writes it with `write` and applies it itself.

A request is one file, `<ts compact>-<kind>-<id>.json`, holding `{"v": 1, "id", "kind", "ts", "payload"}`; `id` names the
request's episode and `ts` (UTC) is when it was first raised. The same `(kind, id)` written again is rewritten in place, its
`ts` kept. The spool is a per-user directory beside the watchdog's heartbeat (`spool_dir`); its place is the option, or the
environment variable `GLASSBOX_SPOOL_DIR`, or that default, and never inside a repository.

The drain applies every request in the order of `ts` then `id` through the applier of its kind. It deletes nothing: the
caller deletes the applied files (`delete`) after its push succeeded. A file that is not a request (not JSON, missing a
key) or that its applier refuses goes to `rejected/`, with a `.reason` file beside it; a request of an unknown kind or
version is left in place and reported, never guessed. Only the merge gate drains (`records.py append` never does).
"""

import json
import os
import re
import secrets
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

VERSION = 1
ENV_DIR = "GLASSBOX_SPOOL_DIR"
DIR_NAME = "spool"
REJECTED = "rejected"
KEYS = ("v", "id", "kind", "ts", "payload")
TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")


LOCK_WAIT = (
    "lock-wait-summary"  # the kind the merge gate makes and applies itself (S0/WP22-R5)
)


class SpoolError(Exception):
    pass


def _median(xs):
    xs = sorted(xs)
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def lock_wait_request(lines, ts):
    """The `lock-wait-summary` request for measure lines (dicts with `n`, `ts`, `kind`, `wait_seconds`, `outcome`), or None.

    Returns (id, payload): the id is `LW-<first n>-<last n>`; the payload is `first_n`, `last_n`, `from_ts`, `to_ts` and
    `kinds`, per kind `count`, `median_seconds` (the mean of the two middle values for an even count), `max_seconds`
    and `gave_up`. No lines, no request: nothing is summarised twice and no empty line is made. `ts` is not part of the
    payload: it is the request's own, the gate's clock when it was raised."""
    rows = sorted(lines, key=lambda r: r["n"])
    if not rows:
        return None
    first, last = rows[0], rows[-1]
    kinds = {}
    for r in rows:
        kinds.setdefault(r["kind"], []).append(r)
    payload = {
        "first_n": first["n"],
        "last_n": last["n"],
        "from_ts": first["ts"],
        "to_ts": last["ts"],
        "kinds": {
            k: {
                "count": len(rs),
                "median_seconds": round(_median([r["wait_seconds"] for r in rs]), 3),
                "max_seconds": round(max(r["wait_seconds"] for r in rs), 3),
                "gave_up": sum(1 for r in rs if r.get("outcome") == "gave-up"),
            }
            for k, rs in kinds.items()
        },
    }
    return f"LW-{first['n']}-{last['n']}", payload


class Reject(Exception):
    """Raised by an applier: the request cannot be applied; it is moved to rejected/ with this reason."""


@dataclass
class Request:
    path: Path
    doc: dict

    @property
    def name(self):
        return self.path.name


@dataclass
class DrainResult:
    applied: list = field(default_factory=list)  # file names
    rejected: list = field(default_factory=list)  # (file name, reason)
    left: list = field(
        default_factory=list
    )  # (file name, reason): unknown kind or version, kept in place


def compact(ts):
    return ts.replace("-", "").replace(":", "")


def safe(text):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", str(text)).strip("-") or "x"


def resolve_dir(option, env, heartbeat):
    """The spool directory: the option, else the environment variable, else `spool/` beside the heartbeat file."""
    if option:
        return Path(os.path.abspath(os.path.expanduser(str(option))))
    if env.get(ENV_DIR):
        # absolute, so that every program that reads the setting (the gate, the lock helper) means the same directory
        return Path(os.path.abspath(os.path.expanduser(env[ENV_DIR])))
    return Path(heartbeat).parent / DIR_NAME


def _real(path):
    p = Path(os.path.abspath(os.path.expanduser(str(path))))
    return p.parent.resolve() / p.name


def refuse_inside(directory, top):
    """The spool is never inside the repository: raise SpoolError if `directory` is `top` or below it."""
    d, t = _real(directory), Path(top).resolve()
    if d == t or t in d.parents:
        raise SpoolError(f"the spool {d} is inside the repository {t}")


def _atomic(path, text):
    """Write `text` to `path` by a private temporary name and a rename: a reader never sees a partial file."""
    tmp = path.with_name(f".tmp-{secrets.token_hex(6)}")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def _shape_problem(doc):
    if not isinstance(doc, dict):
        return "not a JSON object"
    missing = [k for k in KEYS if k not in doc]
    if missing:
        return "missing " + ", ".join(missing)
    if not isinstance(doc["id"], str) or not isinstance(doc["kind"], str):
        return "id and kind must be strings"
    if not isinstance(doc["ts"], str) or not TS_RE.match(doc["ts"]):
        return "ts is not a UTC time"
    try:
        datetime.strptime(doc["ts"], "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return "ts is not a real time"
    if not isinstance(doc["payload"], dict):
        return "payload is not an object"
    return None


def read_all(directory):
    """(requests, problems): every well-formed request file, and (file name, reason) for each one that is not."""
    d = Path(directory)
    reqs, problems = [], []
    if not d.is_dir():
        return reqs, problems
    for p in sorted(d.iterdir()):
        if p.name.startswith(".") or not p.name.endswith(".json") or not p.is_file():
            continue
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError) as e:
            problems.append((p.name, f"unreadable: {e}"))
            continue
        why = _shape_problem(doc)
        if why:
            problems.append((p.name, why))
        else:
            reqs.append(Request(p, doc))
    return reqs, problems


def find(directory, kind, rid):
    reqs, _ = read_all(directory)
    return next((r for r in reqs if r.doc["kind"] == kind and r.doc["id"] == rid), None)


def write(directory, kind, rid, ts, payload):
    """Write the request atomically, or rewrite the one of the same kind and id in place (its first `ts` kept)."""
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    old = find(d, kind, rid)
    if old:
        path, ts = old.path, old.doc["ts"]
    else:
        path = d / f"{compact(ts)}-{safe(kind)}-{safe(rid)}.json"
    doc = {"v": VERSION, "id": rid, "kind": kind, "ts": ts, "payload": payload}
    _atomic(path, json.dumps(doc, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    return path


def reject(directory, name, reason):
    """Move the file to rejected/ and put the reason beside it."""
    d = Path(directory)
    rej = d / REJECTED
    rej.mkdir(parents=True, exist_ok=True)
    target, n = rej / name, 0
    while target.exists():
        n += 1
        target = rej / f"{n}-{name}"
    os.replace(d / name, target)
    target.with_name(target.name + ".reason").write_text(
        reason + "\n", encoding="utf-8"
    )


def drain(directory, appliers):
    """Apply every request in the order of ts then id through `appliers[kind](request)`; delete nothing."""
    d = Path(directory)
    res = DrainResult()
    reqs, problems = read_all(d)
    for name, why in problems:
        reject(d, name, why)
        res.rejected.append((name, why))
    for r in sorted(reqs, key=lambda r: (r.doc["ts"], r.doc["id"], r.name)):
        if r.doc["v"] != VERSION:
            res.left.append((r.name, f"unknown version {r.doc['v']!r}"))
            continue
        apply = appliers.get(r.doc["kind"])
        if apply is None:
            res.left.append((r.name, f"unknown kind {r.doc['kind']!r}"))
            continue
        try:
            apply(r)
        except Reject as e:
            reject(d, r.name, str(e))
            res.rejected.append((r.name, str(e)))
        except Exception as e:  # noqa: BLE001 - one bad request never stops the others or the merge
            why = f"{type(e).__name__}: {e}"
            reject(d, r.name, why)
            res.rejected.append((r.name, why))
        else:
            res.applied.append(r.name)
    return res


def delete(directory, names):
    """Delete the named request files of the spool; a name with a path in it, a temporary name or a missing file is skipped."""
    d = Path(directory)
    for name in names:
        if (
            name != os.path.basename(name)
            or name.startswith(".")
            or not name.endswith(".json")
        ):
            continue
        p = d / name
        if p.is_file() and not p.is_symlink():
            p.unlink()
