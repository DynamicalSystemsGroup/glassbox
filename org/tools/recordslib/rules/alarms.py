"""Alarm rules: triggers, closers, and closes that name an open alarm (S0/WP2a R8).

org/signals.yaml is the data: each alarm there has an id (the trigger) and `closers`. A closing record's `raised_by`
is the closer: ACE is ACE, S0 (S0's gate PM) is S0-gate.
"""

from recordslib.cutoff import parse_ts
from recordslib.findings import Finding
from recordslib.yamlio import YamlError, load_yaml, read_jsonl

RULES = {
    "alarm-trigger": "an alarm whose trigger is not an alarm listed in org/signals.yaml",
    "alarm-closer": "a closing record from someone the closed alarm's trigger does not list as a closer",
    "alarm-close-missing": "a closing record that names no alarm raised earlier in the log (or names a closing record)",
    "alarm-close-twice": "an alarm closed more than once",
    "alarm-id-duplicate": "two raised alarms with the same id",
}

ALARMS = "ops/logs/alarms.jsonl"
_CLOSER_TOKEN = {"ACE": "ACE", "S0": "S0-gate"}


def read_alarm_lines(ctx):
    """(line number, record) for each alarm line that is an object with a readable `ts` after the cutoff."""
    try:
        text = (ctx.root / ALARMS).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    out = []
    for n, obj, err in read_jsonl(text):
        if err is not None or not isinstance(obj, dict):
            continue
        ts = parse_ts(obj.get("ts"))
        if ts is None or (ctx.cutoff is not None and ctx.cutoff.exempts(ts)):
            continue
        out.append((n, obj))
    return out


def run(ctx):
    try:
        signals = load_yaml((ctx.root / "org/signals.yaml").read_text(encoding="utf-8"))
        closers = {a["id"]: a.get("closers") or [] for a in signals["alarms"]}
    except (OSError, UnicodeDecodeError, YamlError, KeyError, TypeError) as e:
        ctx.note(
            f"alarm rules not run: cannot read the alarms of org/signals.yaml: {e}"
        )
        return
    raised: dict[str, dict] = {}
    closed: set[str] = set()
    for n, a in read_alarm_lines(ctx):
        if a.get("state") != "closed":
            aid = a.get("id")
            if a.get("trigger") not in closers:
                yield Finding(
                    "alarm-trigger",
                    ALARMS,
                    n,
                    f"trigger {a.get('trigger')!r} is not an alarm of org/signals.yaml ({', '.join(closers)})",
                )
            if aid in raised:
                yield Finding(
                    "alarm-id-duplicate", ALARMS, n, f"{aid} is already raised"
                )
            else:
                raised[aid] = a
            continue
        target = a.get("closes")
        if target not in raised:
            yield Finding(
                "alarm-close-missing",
                ALARMS,
                n,
                f"{target} is not an alarm raised earlier in this log",
            )
            continue
        if target in closed:
            yield Finding("alarm-close-twice", ALARMS, n, f"{target} is already closed")
            continue
        closed.add(target)
        listed = closers.get(raised[target].get("trigger"))
        if listed is not None and _CLOSER_TOKEN.get(a.get("raised_by")) not in listed:
            yield Finding(
                "alarm-closer",
                ALARMS,
                n,
                f"{target} ({raised[target].get('trigger')}) is closed by {a.get('raised_by')!r}; org/signals.yaml allows {', '.join(listed) or 'no one'}",
            )
