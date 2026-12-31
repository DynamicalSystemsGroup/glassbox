"""Worklog replay against org/lifecycle.yaml (S0/WP2a unit U3; requirements R6 and R19).

What is replayed: the lines of a worklog (a record whose schema is worklog.schema.yaml) written at or after the
cutoff; lines before it are exempt, as for the schema. A correcting line (one whose `corrects` supersedes an earlier
line, as the core reads it) is replayed in place of the line it supersedes, at that line's position, and the
superseded line is not replayed: a correction restates the line, it does not add a move. A post-cutoff correction of a
pre-cutoff (exempt) line is not replayed.

Package moves (`unit` empty) follow the `next` lists of org/lifecycle.yaml; unit moves (`unit` named) the unit table.
Cadence steps (event `done`, `unit` empty, a note starting `manual:`) are skipped, and only those.

Bootstrap window (R19): from the cutoff until the first `accepted` line of S0/WP2a (the line included), the package
moves of each package are taken out of file order: repeatedly the earliest line in the file whose move is legal from the
package's current state is applied, and a line no order can make legal is refused where it stands. Lines after the
window, and all unit moves, are replayed in file order. The window needs no `manual:` prefix.
"""

from recordslib.cutoff import parse_ts
from recordslib.findings import Finding
from recordslib.validate import _superseded
from recordslib.yamlio import YamlError, load_yaml, read_jsonl

RULES = {
    "worklog-illegal-move": "a package or unit move the lifecycle does not allow from its state, or an event used with the wrong `unit`",
    "worklog-unit-unplanned": "a unit started, done or dropped that no earlier line planned",
    "worklog-open-unit": "a package delivered while a unit it planned is not closed (done or dropped)",
    "worklog-est": "`approved` without `est` as points in scope, or `planned` with an `est` off the point scale",
    "worklog-corrects-dangling": "a `corrects` that supersedes no earlier line (same package, unit and event, named `ts`)",
    "worklog-corrects-order": "a correcting line whose `ts` is earlier than the `ts` it corrects",
    "worklog-lifecycle-unreadable": "a worklog with lines at or after the cutoff while org/lifecycle.yaml is missing or unusable",
    "worklog-unknown-event": "an event that org/lifecycle.yaml names neither as a move nor as an other event",
}

WORKLOG_SCHEMA = "worklog.schema.yaml"
LIFECYCLE = "org/lifecycle.yaml"
BOOTSTRAP_PACKAGE = "S0/WP2a"
POINTS = (1, 2, 3, 5, 8)


def _points(ctx):
    try:
        defs = load_yaml(
            (ctx.root / "org/schemas/_defs.schema.yaml").read_text("utf-8")
        )
        values = defs["$defs"]["points"]["enum"]
        if values and all(isinstance(v, int) for v in values):
            return tuple(values)
    except (OSError, UnicodeDecodeError, YamlError, KeyError, TypeError):
        pass
    return POINTS


class _Lifecycle:
    def __init__(self, data):
        wp, unit = data["work_package"], data["unit"]
        self.wp_target = {v["event"]: s for s, v in wp.items()}
        self.wp_next = {s: list(v.get("next", [])) for s, v in wp.items()}
        pointed = {t for nxt in self.wp_next.values() for t in nxt}
        self.wp_initial = [s for s in wp if s not in pointed]
        self.unit_target = {v["event"]: s for s, v in unit.items()}
        self.unit_next = {s: list(v.get("next", [])) for s, v in unit.items()}
        self.other = set(data.get("other_events", {}))
        self.known = set(self.wp_target) | set(self.unit_target) | self.other

    def wp_legal(self, state, event):
        target = self.wp_target[event]
        return target in (self.wp_initial if state is None else self.wp_next[state])

    def wp_options(self, state):
        return self.wp_initial if state is None else self.wp_next[state]

    def unit_closed(self, state):
        return not self.unit_next[state]


def _load_lifecycle(ctx):
    """The lifecycle, or the reason it cannot be used."""
    f = ctx.root / LIFECYCLE
    try:
        return _Lifecycle(load_yaml(f.read_text(encoding="utf-8"))), None
    except (
        OSError,
        UnicodeDecodeError,
        YamlError,
        KeyError,
        TypeError,
        AttributeError,
    ) as e:
        return None, f"{type(e).__name__}: {e}"


def _has_replayable_lines(ctx, text):
    for _n, obj, err in read_jsonl(text):
        if err is not None or not isinstance(obj, dict):
            continue
        ts = parse_ts(obj.get("ts"))
        if ts is not None and not (ctx.cutoff is not None and ctx.cutoff.exempts(ts)):
            return True
    return False


def _entries(ctx, lines):
    """The lines to replay as (position, line number, object, own ts), in position order, and the corrections.

    Returns (entries, corrections) where corrections are (line number, object, own ts) of every post-cutoff line
    carrying `corrects` and whether the core matched it.
    """
    sup = _superseded(lines)
    by_n = {n: obj for n, obj, _ in lines}
    matched = set(sup.values())
    pos_of = {}
    for target, corr in sup.items():
        pos_of[corr] = target
    entries, corrections = [], []
    for n, obj, err in lines:
        if err is not None or not isinstance(obj, dict):
            continue
        ts = parse_ts(obj.get("ts"))
        if ts is None:
            continue
        slot = pos_of.get(n, n)
        slot_ts = parse_ts(by_n[slot].get("ts")) if slot != n else ts
        if slot_ts is None or (ctx.cutoff is not None and ctx.cutoff.exempts(slot_ts)):
            continue
        if n in sup:
            continue  # superseded: its correcting line stands in its place
        if "corrects" in obj and not (
            ctx.cutoff is not None and ctx.cutoff.exempts(ts)
        ):
            corrections.append((n, obj, ts, n in matched))
        entries.append((slot, n, obj))
    entries.sort(key=lambda e: e[0])
    return entries, corrections


def _correction_findings(path, corrections):
    for n, obj, ts, matched in corrections:
        if not matched:
            yield Finding(
                "worklog-corrects-dangling",
                path,
                n,
                f"`corrects` {obj['corrects']!r} matches no earlier line with the same package, unit and event",
            )
        target = parse_ts(obj["corrects"])
        if target is not None and ts < target:
            yield Finding(
                "worklog-corrects-order",
                path,
                n,
                f"a correction is dated {obj['ts']}, earlier than the line it corrects ({obj['corrects']})",
            )


def _is_cadence_step(obj):
    note = obj.get("note")
    return (
        obj.get("event") == "done"
        and isinstance(note, str)
        and note.startswith("manual:")
    )


def _replay_worklog(ctx, path, lc, text):
    lines = list(read_jsonl(text))
    entries, corrections = _entries(ctx, lines)
    yield from _correction_findings(path, corrections)
    points = _points(ctx)

    unit_state = {}
    pkg_events = []  # (position, line number, object)
    for pos, n, obj in entries:
        event, pkg = obj.get("event"), obj.get("package")
        unit = obj.get("unit")
        unit = "" if unit is None else unit
        if not isinstance(event, str) or not isinstance(unit, str):
            continue
        if event not in lc.known:
            yield Finding(
                "worklog-unknown-event",
                path,
                n,
                f"`{event}` is not an event of {LIFECYCLE}",
            )
            continue
        est = obj.get("est")
        if event == "approved" and (
            isinstance(est, bool) or not isinstance(est, int) or est < 1
        ):
            yield Finding(
                "worklog-est",
                path,
                n,
                f"`approved` carries est as points in scope (a positive integer), not {est!r}",
            )
        if event == "planned" and (isinstance(est, bool) or est not in points):
            yield Finding(
                "worklog-est",
                path,
                n,
                f"`planned` carries an estimate on the point scale {list(points)}, not {est!r}",
            )
        if event in lc.other:
            continue
        if unit == "":
            if event in lc.wp_target:
                if isinstance(pkg, str):
                    pkg_events.append((pos, n, obj))
                continue
            if _is_cadence_step(obj):
                continue
            hint = (
                "a cadence step is tolerated only when its note starts `manual:`"
                if event == "done"
                else "it needs a unit"
            )
            yield Finding(
                "worklog-illegal-move",
                path,
                n,
                f"`{event}` with an empty unit is not a package move; {hint}",
            )
            continue
        if event not in lc.unit_target:
            yield Finding(
                "worklog-illegal-move",
                path,
                n,
                f"`{event}` is a package move; it must not name the unit {unit}",
            )
            continue
        state = unit_state.get(unit)
        if event == "planned":
            if state is not None:
                yield Finding(
                    "worklog-illegal-move",
                    path,
                    n,
                    f"`planned` for {unit}, which is already {state} (an estimate is never revised)",
                )
            else:
                unit_state[unit] = "planned"
            continue
        if state is None:
            yield Finding(
                "worklog-unit-unplanned",
                path,
                n,
                f"`{event}` for {unit}, which no earlier line planned",
            )
            continue
        if lc.unit_target[event] not in lc.unit_next[state]:
            options = ", ".join(lc.unit_next[state]) or "none, it is closed"
            yield Finding(
                "worklog-illegal-move",
                path,
                n,
                f"`{event}` is not a legal move for {unit} from {state} (legal: {options})",
            )
            continue
        unit_state[unit] = lc.unit_target[event]
    yield from _package_moves(
        path, lc, pkg_events, _open_units_at_delivery(lc, entries)
    )


def _open_units_at_delivery(lc, entries):
    """For each `delivered` package line (by line number), the units its package planned that are still open then."""
    state, pkg_of, out = {}, {}, {}
    for _pos, n, obj in entries:
        event, unit, pkg = obj.get("event"), obj.get("unit") or "", obj.get("package")
        if not isinstance(event, str) or not isinstance(unit, str):
            continue
        if unit == "" and event == "delivered":
            out[n] = sorted(
                u
                for u, s in state.items()
                if pkg_of[u] == pkg and not lc.unit_closed(s)
            )
        elif unit and event in lc.unit_target:
            if event == "planned":
                state.setdefault(unit, "planned")
                pkg_of.setdefault(unit, pkg)
            elif unit in state and lc.unit_target[event] in lc.unit_next[state[unit]]:
                state[unit] = lc.unit_target[event]
    return out


def _package_moves(path, lc, pkg_events, open_units):
    window_end = None
    for pos, _n, obj in pkg_events:
        if obj.get("package") == BOOTSTRAP_PACKAGE and obj.get("event") == "accepted":
            window_end = pos
            break
    by_pkg = {}
    for item in pkg_events:
        by_pkg.setdefault(item[2]["package"], []).append(item)
    for pkg, items in by_pkg.items():
        state = None

        def move(pkg, n, obj, tag):
            """The new state and the findings of one line; a refused line leaves the state where it was."""
            nonlocal state
            event = obj["event"]
            if not lc.wp_legal(state, event):
                options = ", ".join(lc.wp_options(state))
                return [
                    Finding(
                        "worklog-illegal-move",
                        path,
                        n,
                        f"`{event}` is not a legal move for {pkg} from {state or 'no state'}{tag} (legal: {options})",
                    )
                ]
            state = lc.wp_target[event]
            if event == "delivered" and open_units.get(n):
                return [
                    Finding(
                        "worklog-open-unit",
                        path,
                        n,
                        f"{pkg} is delivered with open units: {', '.join(open_units[n])}",
                    )
                ]
            return []

        remaining = [i for i in items if window_end is None or i[0] <= window_end]
        after = [i for i in items if window_end is not None and i[0] > window_end]
        while remaining:
            pick = next(
                (i for i in remaining if lc.wp_legal(state, i[2]["event"])),
                remaining[0],
            )
            remaining.remove(pick)
            yield from move(pkg, pick[1], pick[2], " (bootstrap window: state order)")
        for _pos, n, obj in after:
            yield from move(pkg, n, obj, "")


def run(ctx):
    logs = [r for r in ctx.records if r.kind == "jsonl" and r.schema == WORKLOG_SCHEMA]
    if not logs:
        return
    lc, why = _load_lifecycle(ctx)
    for rec in logs:
        try:
            text = rec.file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue  # the core reports an unreadable record
        if lc is None:
            if _has_replayable_lines(ctx, text):
                yield Finding(
                    "worklog-lifecycle-unreadable",
                    rec.path,
                    None,
                    f"the worklog cannot be replayed: {LIFECYCLE} is missing or unusable ({why})",
                )
            else:
                ctx.note(
                    f"{rec.path}: nothing at or after the cutoff; {LIFECYCLE} not needed"
                )
            continue
        yield from _replay_worklog(ctx, rec.path, lc, text)
