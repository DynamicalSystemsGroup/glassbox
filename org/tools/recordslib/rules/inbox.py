"""Inbox completeness: the ACE's inbox holds every open alarm and every PM escalation in time (S0/WP2a R9).

An escalation is a channel post from a PM (S0 to S10) to the ACE on topic `blocker`. Its item cites the post's `ts` in
`refs`; an alarm's item cites its id. The target is ops/limits.yaml gates.latency_target_hours; the clock is `--now`.
"""

import re
from datetime import timedelta

from recordslib.cutoff import parse_ts
from recordslib.findings import Finding
from recordslib.yamlio import YamlError, load_yaml, read_jsonl

RULES = {
    "inbox-missing": "an open alarm or PM escalation with no item in ops/inbox/ACE.yaml after the gate latency target",
    "inbox-late": "an inbox item created later than the gate latency target after its alarm or escalation",
    "inbox-pile": "an alarm's inbox item in a pile its triage (org/signals.yaml) does not give",
}

# Clock rules (S0/WP24-R5): their verdict changes with `--now` alone, so `check` prints them as warnings and does not fail on
# them. The backstop is the watchdog check (org/signals.yaml) that alerts when the same condition has lasted too long.
CLOCK_RULES = {"inbox-missing": "inbox-incomplete", "inbox-late": "alarm-stale"}

ALARMS, CHANNEL, INBOX = (
    "ops/logs/alarms.jsonl",
    "ops/logs/channel.jsonl",
    "ops/inbox/ACE.yaml",
)
_PM = re.compile(r"S([0-9]|10)")


def _yaml(ctx, rel):
    try:
        return load_yaml((ctx.root / rel).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, YamlError):
        return None


def _lines(ctx, rel):
    try:
        text = (ctx.root / rel).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    for n, obj, err in read_jsonl(text):
        if err is not None or not isinstance(obj, dict):
            continue
        ts = parse_ts(obj.get("ts"))
        if ts is None or (ctx.cutoff is not None and ctx.cutoff.exempts(ts)):
            continue
        yield n, obj, ts


def _cites(item, token):
    rx = re.compile(r"(?<![\w-])" + re.escape(token) + r"(?![\w-])")
    return any(isinstance(r, str) and rx.search(r) for r in item.get("refs") or [])


def _open_alarms(ctx):
    raised, closed = {}, set()
    for n, a, ts in _lines(ctx, ALARMS):
        if a.get("state") == "closed":
            closed.add(a.get("closes"))
        elif a.get("id") not in raised:
            raised[a.get("id")] = (n, a, ts)
    return [v for k, v in raised.items() if k not in closed]


def run(ctx):
    limits = _yaml(ctx, "ops/limits.yaml")
    signals = _yaml(ctx, "org/signals.yaml")
    try:
        target = timedelta(hours=float(limits["gates"]["latency_target_hours"]))
        triage = {a["id"]: a.get("triage") for a in signals["alarms"]}
    except (KeyError, TypeError, ValueError):
        ctx.note(
            "inbox rules not run: no gates.latency_target_hours in ops/limits.yaml or no alarms in org/signals.yaml"
        )
        return
    inbox = _yaml(ctx, INBOX)
    items = (inbox or {}).get("items") if isinstance(inbox, dict) else None
    items = [i for i in items or [] if isinstance(i, dict)]
    # (record's file, line, the token an item cites, the item kind, the record's time, the pile it belongs in)
    wanted = []
    for n, a, ts in _open_alarms(ctx):
        wanted.append(
            (
                ALARMS,
                n,
                a.get("id"),
                "alarm",
                ts,
                triage.get(a.get("trigger")),
                a.get("id"),
            )
        )
    for n, p, ts in _lines(ctx, CHANNEL):
        to = p.get("to")
        if (
            p.get("topic") == "blocker"
            and isinstance(p.get("from"), str)
            and _PM.fullmatch(p["from"])
            and isinstance(to, list)
            and "ACE" in to
        ):
            wanted.append(
                (
                    CHANNEL,
                    n,
                    p.get("ts"),
                    "escalation",
                    ts,
                    None,
                    f"the post at {p.get('ts')}",
                )
            )
    for path, n, token, kind, ts, pile, label in wanted:
        match = [i for i in items if i.get("kind") == kind and _cites(i, str(token))]
        if not match:
            if ctx.now - ts > target:
                yield Finding(
                    "inbox-missing",
                    path,
                    n,
                    f"{label} has no {kind} item citing it in {INBOX} within {target} of the record",
                )
            continue
        made = min(
            (parse_ts(i.get("ts")) for i in match if parse_ts(i.get("ts"))),
            default=None,
        )
        if made is not None and made - ts > target:
            yield Finding(
                "inbox-late",
                path,
                n,
                f"the item for {label} was created {made - ts} after the record; the target is {target}",
            )
        if pile and not any(
            i.get("pile") == pile or i.get("state") == "moved" for i in match
        ):
            yield Finding(
                "inbox-pile",
                path,
                n,
                f"{label} is triaged {pile} (org/signals.yaml) but its item is in the {match[0].get('pile')} pile",
            )
