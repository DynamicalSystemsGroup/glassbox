"""Work packages in flight and awaiting acceptance, computed from the worklog (S0/WP20 unit U4, requirement R5).

The one definition (org/PROTOCOL.md §14), by the states of org/lifecycle.yaml: a package is *in flight* while it is
`in execution`, *awaiting acceptance* while it is `delivered`; a `returned` package is in neither until its next
package-level `started`. Counts are per `subsystem` of the package's lines and for package-level lines only (`unit`
empty). The event names are read from the lifecycle (`wp_target` maps each to the state it moves to); only the two
state names this module counts are written here.

The replay is the worklog rule's own, not a second one: the same entries (cutoff, corrections standing in the place of
the line they correct, file order) and the same legality of a move; a line the lifecycle refuses changes nothing here
(`worklog-illegal-move` reports it) and is not counted.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from recordslib.cutoff import load_cutoff, parse_ts
from recordslib.loader import load_catalogue
from recordslib.rules.worklog import _entries, _load_lifecycle
from recordslib.yamlio import read_jsonl

IN_FLIGHT_STATE = "in execution"
AWAITING_STATE = "delivered"


@dataclass
class Step:
    """One package-level line, and the two sets as they stand after it (subsystem to the sorted packages)."""

    line: int
    obj: dict
    ts: datetime | None
    package: str
    subsystem: str
    entered: (
        str | None
    )  # the state the line moved its package to, None when the lifecycle refused it
    in_flight: dict
    awaiting: dict


@dataclass
class Flight:
    """The two sets after the last line."""

    in_flight: dict
    awaiting: dict


def _sets(state, subsystem):
    out = {IN_FLIGHT_STATE: {}, AWAITING_STATE: {}}
    for pkg, st in state.items():
        if st in out:
            out[st].setdefault(subsystem[pkg], []).append(pkg)
    return {st: {s: sorted(p) for s, p in by.items()} for st, by in out.items()}


def flight_steps(lc, entries):
    """Every package-level line of `entries` (the worklog rule's, in replay order) with the two sets after it."""
    state, subsystem = {}, {}
    for _pos, n, obj in entries:
        event, pkg = obj.get("event"), obj.get("package")
        unit = obj.get("unit") or ""
        if unit or not isinstance(event, str) or event not in lc.wp_target:
            continue
        if not isinstance(pkg, str):
            continue
        entered = None
        if lc.wp_legal(state.get(pkg), event):
            entered = state[pkg] = lc.wp_target[event]
            subsystem[pkg] = str(obj.get("subsystem"))
        sets = _sets(state, subsystem)
        yield Step(
            n,
            obj,
            parse_ts(obj.get("ts")),
            pkg,
            str(obj.get("subsystem")),
            entered,
            sets[IN_FLIGHT_STATE],
            sets[AWAITING_STATE],
        )


def replay_flight(ctx, lc, text):
    """The steps of one worklog's `text` under `ctx` (its cutoff is read) and the lifecycle `lc`."""
    entries, _corrections = _entries(ctx, list(read_jsonl(text)))
    return list(flight_steps(lc, entries))


def count_flight(root, text) -> Flight:
    """The two sets after the last line of the worklog `text`, under the catalogue and lifecycle of the tree `root`."""
    root = Path(root)
    lc, why = _load_lifecycle(SimpleNamespace(root=root))
    if lc is None:
        raise ValueError(f"org/lifecycle.yaml is unusable: {why}")
    ctx = SimpleNamespace(cutoff=load_cutoff(load_catalogue(root)))
    steps = replay_flight(ctx, lc, text)
    if not steps:
        return Flight({}, {})
    return Flight(steps[-1].in_flight, steps[-1].awaiting)
