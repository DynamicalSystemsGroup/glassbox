"""The pre-mission-merge cutoff (S0/WP2a R2, org/PROTOCOL.md §1 and §10).

The cutoff is data: `exempt_before` in org/records.yaml (a UTC time to the second, the mission-merge commit beside it).
A line of a log whose `ts` is strictly before it is exempt from its schema. Times are read leniently, only here: the
legacy lines carry no seconds and no `Z`; they are read as UTC and never rewritten.
"""

import re
from dataclasses import dataclass
from datetime import UTC, datetime

_TS = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?Z?$")


def parse_ts(value) -> datetime | None:
    """Read a `ts` as UTC; None when it is not a time (not a string, wrong shape, or an impossible date)."""
    if not isinstance(value, str):
        return None
    m = _TS.match(value)
    if not m:
        return None
    y, mo, d, h, mi, s = (int(g) if g is not None else 0 for g in m.groups())
    try:
        return datetime(y, mo, d, h, mi, s, tzinfo=UTC)
    except ValueError:
        return None


@dataclass(frozen=True)
class Cutoff:
    utc: datetime
    commit: str

    def exempts(self, ts: datetime) -> bool:
        return ts < self.utc


def load_cutoff(catalogue: dict) -> Cutoff | None:
    """The catalogue's `exempt_before`, or None when it has none (nothing is then exempt)."""
    raw = catalogue.get("exempt_before")
    if not isinstance(raw, dict):
        return None
    utc = parse_ts(raw.get("utc"))
    if utc is None:
        return None
    return Cutoff(utc, str(raw.get("commit", "")))
