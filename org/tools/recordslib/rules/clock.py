"""A line dated later than the clock (S0/WP2c R8): `ts-in-future`.

Every JSON-lines record line at or after the cutoff whose `ts` is more than SKEW ahead of the clock (`--now`, default
the UTC clock) is a finding. A line a correcting line supersedes is not read, as for the schema. `append` refuses the
same line (`future_ts_message`), so a log written by estimate cannot be committed unnoticed.
"""

from datetime import timedelta

from recordslib.cutoff import parse_ts
from recordslib.findings import Finding
from recordslib.validate import _superseded
from recordslib.yamlio import read_jsonl

RULES = {
    "ts-in-future": "a JSON-lines record line whose `ts` is more than 2 minutes ahead of the clock (or of `--now`)",
}

SKEW_MINUTES = 2
SKEW = timedelta(minutes=SKEW_MINUTES)


def _stamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def future_ts_message(ts, now):
    """The refusal's text, or None when `ts` (a datetime) is within the skew of `now`."""
    if ts <= now + SKEW:
        return None
    return f"{_stamp(ts)} is more than {SKEW_MINUTES} minutes ahead of the clock {_stamp(now)}"


def run(ctx):
    for rec in ctx.records:
        if rec.kind != "jsonl":
            continue
        try:
            text = rec.file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        lines = list(read_jsonl(text))
        skip = _superseded(lines)
        for n, obj, err in lines:
            if n in skip or err is not None or not isinstance(obj, dict):
                continue
            ts = parse_ts(obj.get("ts"))
            if ts is None or (ctx.cutoff is not None and ctx.cutoff.exempts(ts)):
                continue
            msg = future_ts_message(ts, ctx.now)
            if msg:
                yield Finding("ts-in-future", rec.path, n, f"`ts` {msg}")
