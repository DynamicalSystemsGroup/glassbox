"""The caps on work packages in flight and awaiting acceptance (S0/WP20 unit U4, requirement R5).

A package-level `started` line (its first, or the restart after `returned`) is refused when, after it, its subsystem
would have more packages in flight than `concurrency.work_packages_in_flight_per_subsystem`, or more awaiting acceptance
than `concurrency.work_packages_awaiting_acceptance_per_subsystem` (both in ops/limits.yaml). A `delivered` line is never
refused: the cap on waiting acts on the next start. The counts are computed from the worklog by
recordslib/worklog_flight.py; the definition is in org/PROTOCOL.md §14.

The rule applies to lines whose `ts`, parsed to UTC, is at or after the `ts` (parsed the same way) of the first `history`
entry of ops/limits.yaml whose `change` names the awaiting key. It is silent, with a note, when there is no
ops/limits.yaml, no such entry, no caps, no usable lifecycle or no worklog.
"""

from recordslib.cutoff import parse_ts
from recordslib.findings import Finding
from recordslib.rules.worklog import _load_lifecycle
from recordslib.worklog_flight import IN_FLIGHT_STATE, replay_flight
from recordslib.yamlio import YamlError, load_yaml

RULES = {
    "worklog-in-flight-cap": "a package-level `started` after which a subsystem has more packages in flight than concurrency.work_packages_in_flight_per_subsystem",
    "worklog-awaiting-cap": "a package-level `started` after which a subsystem has more packages awaiting acceptance than concurrency.work_packages_awaiting_acceptance_per_subsystem",
}

WORKLOG_SCHEMA = "worklog.schema.yaml"
LIMITS = "ops/limits.yaml"
IN_FLIGHT_KEY = "work_packages_in_flight_per_subsystem"
AWAITING_KEY = "work_packages_awaiting_acceptance_per_subsystem"


def _limits(ctx):
    try:
        data = load_yaml((ctx.root / LIMITS).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, YamlError):
        return None
    return data if isinstance(data, dict) else None


def _start(ctx, limits):
    """The `ts`, as UTC, of the first history entry whose `change` names the awaiting key; None, with a note, when there is none."""
    history = limits.get("history")
    for entry in history if isinstance(history, list) else []:
        if isinstance(entry, dict) and AWAITING_KEY in str(entry.get("change", "")):
            start = parse_ts(str(entry.get("ts")))
            if start is None:
                ctx.note(
                    f"in-flight caps not run: the first history entry of {LIMITS} naming {AWAITING_KEY} has a ts that is not a time ({entry.get('ts')!r})"
                )
            return start
    ctx.note(
        f"in-flight caps not run: no history entry of {LIMITS} names {AWAITING_KEY}"
    )
    return None


def _cap(ctx, limits, key):
    conc = limits.get("concurrency")
    value = conc.get(key) if isinstance(conc, dict) else None
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    ctx.note(
        f"in-flight caps: concurrency.{key} of {LIMITS} is absent or not an integer ({value!r}); that cap is not enforced"
    )
    return None


def run(ctx):
    logs = [r for r in ctx.records if r.kind == "jsonl" and r.schema == WORKLOG_SCHEMA]
    if not logs:
        ctx.note("in-flight caps not run: no worklog")
        return
    limits = _limits(ctx)
    if limits is None:
        ctx.note(f"in-flight caps not run: no usable {LIMITS}")
        return
    start = _start(ctx, limits)
    if start is None:
        return
    in_flight_cap, awaiting_cap = (
        _cap(ctx, limits, IN_FLIGHT_KEY),
        _cap(ctx, limits, AWAITING_KEY),
    )
    lc, why = _load_lifecycle(ctx)
    if lc is None:
        ctx.note(f"in-flight caps not run: org/lifecycle.yaml is unusable ({why})")
        return
    for rec in logs:
        try:
            text = rec.file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue  # the core reports an unreadable record
        for step in replay_flight(ctx, lc, text):
            if step.entered != IN_FLIGHT_STATE or step.ts is None:
                continue
            # a correction is judged by the line it corrects: a late restatement of an old line is not a new start
            judged = parse_ts(step.obj.get("corrects")) or step.ts
            if judged < start:
                continue
            in_flight = step.in_flight.get(step.subsystem, [])
            awaiting = step.awaiting.get(step.subsystem, [])
            if in_flight_cap is not None and len(in_flight) > in_flight_cap:
                yield Finding(
                    "worklog-in-flight-cap",
                    rec.path,
                    step.line,
                    f"starting {step.package} puts {len(in_flight)} packages of {step.subsystem} in flight (limit {in_flight_cap}): {', '.join(in_flight)}",
                )
            if awaiting_cap is not None and len(awaiting) > awaiting_cap:
                yield Finding(
                    "worklog-awaiting-cap",
                    rec.path,
                    step.line,
                    f"starting {step.package} while {len(awaiting)} packages of {step.subsystem} await acceptance (limit {awaiting_cap}): {', '.join(awaiting)}",
                )
