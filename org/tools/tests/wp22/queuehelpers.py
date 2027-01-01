"""Helpers for the S0/WP22-U1 tests (the merge lock's queue): a throwaway repository, planted tickets, a fake clock.

Every test runs on a `git init` repository under `tmp_path` (the WP2b harness, `wp2bhelpers.make_repo`); nothing here
names the real common directory, the real lock or the real queue (S0/WP22-R6).
"""

import json
import os
import socket
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2]
WP2B = Path(__file__).resolve().parents[1] / "wp2b"
for _p in (str(TOOLS), str(WP2B)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import records_lock  # noqa: F401  (re-exported to the tests)
from wp2bhelpers import (  # noqa: F401
    LOCK_NAME,
    LOCK_PY,
    clean_env,
    git,
    lock,
    make_repo,
    plant_lock,
    take,
    taken,
)

TICKET_PREFIX = f"{LOCK_NAME}.q-"
HANG_GUARD = (
    60  # seconds: a deadlock becomes a failure; never the claim of a test (S0/WP22-R6)
)


class Clock:
    """A fake clock: `now`, `monotonic` and `sleep` that advances it; `on_sleep(n)` runs after the n-th sleep.

    It starts at the real time of its creation, so tickets planted with the real clock are live on it."""

    def __init__(self, start=None):
        self.t = start or datetime.now(UTC)
        self.start = self.t
        self.sleeps = []
        self.on_sleep = None

    def now(self):
        return self.t

    def monotonic(self):
        return (self.t - self.start).total_seconds()

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += timedelta(seconds=max(seconds, 0.001))
        if self.on_sleep:
            self.on_sleep(len(self.sleeps))

    @property
    def kwargs(self):
        return {"now": self.now, "sleep": self.sleep, "monotonic": self.monotonic}


def env_for(tmp_path):
    """The child environment: no inherited GIT_ variables, and a HOME under the test's own `tmp_path`."""
    home = Path(tmp_path).resolve() / "home"
    home.mkdir(exist_ok=True)
    return {**clean_env(), "HOME": str(home)}


def ts(dt, ms=True):
    fmt = "%Y-%m-%dT%H:%M:%S.%fZ" if ms else "%Y-%m-%dT%H:%M:%SZ"
    return dt.astimezone(UTC).strftime(fmt)


def ticket_names(repo):
    return sorted(p.name for p in Path(repo.common).glob(f"{TICKET_PREFIX}*"))


def plant_ticket(
    repo,
    seq,
    *,
    name="planted",
    pid=None,
    host=None,
    seen_at=None,
    rand="a1b2c3d4e5f6",
    now=None,
    raw=None,
):
    """Write a ticket by hand as the tool would (S0/WP22-R1): `<lock>.q-<8 digits>-<random>`, one JSON line."""
    now = now or datetime.now(UTC)
    rec = {
        "name": name,
        "pid": os.getpid() if pid is None else pid,
        "host": host or socket.gethostname(),
        "worktree": str(repo.a),
        "arrived_at": ts(now),
        "seen_at": ts(now) if seen_at is None else seen_at,
    }
    path = Path(repo.common) / f"{TICKET_PREFIX}{seq:08d}-{rand}"
    path.write_text(json.dumps(rec) + "\n" if raw is None else raw, encoding="utf-8")
    return path


def wait_for(predicate, timeout=HANG_GUARD, every=0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(every)
    return predicate()
