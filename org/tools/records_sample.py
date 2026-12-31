"""records_sample: the register auditors' sample and the chief engineer's sample of the ACE's calls (S0/WP2b).

    uv run python org/tools/records_sample.py auditors  [--day YYYY-MM-DD] [--seed N] ...
    uv run python org/tools/records_sample.py ace-calls [--since TS | --days N] [--seed N] ...

Reads only: the register, the worklog, ops/limits.yaml and the scopes of work. Writes nothing. One JSON document on
stdout: the seed, the day (or the window), the rates as read, the population counts and the items, each with `why`.
Exit statuses: 0 success; 2 a usage, input or configuration error (a bad rate names its key).

The classification rules are the RULES block below, in one place (S0/WP2b-R8). No rate is built in: the rates are read
from the limits file at each call (S0/WP2b-R5). Sampling is seeded and independent of the order of lines in the files
(S0/WP2b-R6).
"""

import argparse
import json
import math
import random
import re
import secrets
import sys
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------------------------------------- RULES
# Every classification rule of the sampler, stated here and nowhere else (S0/WP2b-R8).

# Entries by this author are the audits themselves: never classified, never sampled.
EXCLUDED_BY = "auditor"

# An entry touches trust when one of its reviewers is in TRUST_REVIEWERS, or its package's scope of work has a type in
# TRUST_SCOPE_TYPES or lists a boundary in `factoring.boundaries`. A package with no scope file (or no package at all)
# is judged on its reviewers alone.
TRUST_REVIEWERS = ("trust-reviewer", "trust-auditor")
TRUST_SCOPE_TYPES = ("T7",)

# A PM self-approval is an entry by SELF_APPROVER with decision SELF_APPROVAL.
SELF_APPROVER = "PM"
SELF_APPROVAL = "approved"

# After the two always classes are removed, an entry falls in the first class that holds it, else in `other`:
CONTRACT_DECISIONS = ("contract-decided",)
SCOPE_DECISIONS = (
    "approved",
    "scope-revised",
    "team-addition",
)  # and not by SELF_APPROVER
SAMPLED_CLASSES = ("contract", "scope", "other")

# A merged unit is a worklog line with event MERGED_EVENT and a non-empty `unit`, on the day.
MERGED_EVENT = "done"

# The chief engineer's sample: register entries with decision CALL_DECISION by CALL_BY in the window; a rule change is
# one whose evidence or note names a path matching RULE_PATH. Always in. The others are drawn at the ACE-call rate,
# at least one when any exist.
CALL_DECISION = "call"
CALL_BY = "ACE"
DEFAULT_DAYS = 7
RULE_PATH = re.compile(
    r"(?<![\w/])(?:org/[^/\s]+\.yaml|org/schemas/\S+|ops/limits\.yaml)(?![\w-])"
)

# The keys of ops/limits.yaml under `audit` the rates are read from.
KEY_REGISTER = "register_sample_rate"
KEY_UNIT = "merged_unit_sample_rate"
KEY_ACE = "ace_call_sample_rate"
# ----------------------------------------------------------------------------------------------------- end RULES


class Refusal(Exception):
    """An error that ends the run with exit status 2 and the message on stderr."""


# ------------------------------------------------------------------------------------------------------- reading


def read_rate(limits_path, key):
    """`audit.<key>` of the limits file: a number from 0 to 1 inclusive, else a Refusal naming the key."""
    path = Path(limits_path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise Refusal(f"cannot read the limits file {path}: {e.strerror}") from e
    except yaml.YAMLError as e:
        raise Refusal(f"the limits file {path} is not valid YAML: {e}") from e
    if not isinstance(data, dict):
        raise Refusal(
            f"the limits file {path} is not a mapping; audit.{key} is missing"
        )
    section = data.get("audit")
    if not isinstance(section, dict) or key not in section:
        raise Refusal(f"audit.{key} is missing from the limits file {path}")
    value = section[key]
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not 0 <= value <= 1
    ):
        raise Refusal(f"audit.{key} must be a number from 0 to 1, got {value!r}")
    return value


def read_jsonl(path, what):
    """[(line number, object)] of the non-blank lines of a JSON-lines file."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as e:
        raise Refusal(f"cannot read the {what} {path}: {e.strerror}") from e
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            raise Refusal(f"the {what} {path}, line {n}, is not JSON: {e}") from e
        if not isinstance(obj, dict):
            raise Refusal(f"the {what} {path}, line {n}, is not an object")
        out.append((n, obj))
    return out


def parse_ts(value, where):
    """A UTC datetime from an ISO 8601 timestamp (a naive one is taken as UTC)."""
    try:
        dt = datetime.fromisoformat(str(value))
    except ValueError as e:
        raise Refusal(f"{where}: bad timestamp {value!r}") from e
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def load_scope(scopes_dir, package, cache):
    """The front matter of the package's scope of work as a dict, or None when there is no scope file."""
    if package in cache:
        return cache[package]
    scope = None
    sub, _, wp = str(package).partition("/")
    path = Path(scopes_dir) / sub / f"{wp}-scope-of-work.md"
    if sub and wp and path.is_file():
        text = path.read_text(encoding="utf-8")
        m = re.match(r"---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.DOTALL)
        try:
            scope = yaml.safe_load(m.group(1)) if m else None
        except yaml.YAMLError as e:
            raise Refusal(f"the scope of work {path} has bad front matter: {e}") from e
        if not isinstance(scope, dict):
            scope = None
    cache[package] = scope
    return scope


# -------------------------------------------------------------------------------------------------- classification


def touches_trust(entry, scopes_dir, cache):
    if any(r in TRUST_REVIEWERS for r in entry.get("reviewers") or []):
        return True
    package = entry.get("package")
    if not package:
        return False
    scope = load_scope(scopes_dir, package, cache)
    if scope is None:
        return False
    factoring = scope.get("factoring")
    boundaries = factoring.get("boundaries") if isinstance(factoring, dict) else None
    return scope.get("type") in TRUST_SCOPE_TYPES or bool(boundaries)


def is_self_approval(entry):
    return entry.get("by") == SELF_APPROVER and entry.get("decision") == SELF_APPROVAL


def sampled_class(entry):
    decision = entry.get("decision")
    if decision in CONTRACT_DECISIONS:
        return "contract"
    if decision in SCOPE_DECISIONS and entry.get("by") != SELF_APPROVER:
        return "scope"
    return "other"


def is_rule_change(entry):
    """An ACE entry whose evidence or note names a rule file."""
    if entry.get("by") != CALL_BY:
        return False
    texts = [str(e) for e in entry.get("evidence") or []] + [str(entry.get("note", ""))]
    return any(RULE_PATH.search(t) for t in texts)


# ------------------------------------------------------------------------------------------------------------ draw


def draw_count(rate, n):
    """ceil(rate x n), the product taken exactly (so a rate of 0.3 on 10 entries is 3)."""
    return math.ceil(Fraction(repr(rate)) * n)


def draw(items, count, seed, stream, label):
    """`count` of the ordered `items`, without replacement, from the stream seeded `seed|stream|label`."""
    rng = random.Random(f"{seed}|{stream}|{label}")
    return [items[i] for i in rng.sample(range(len(items)), min(count, len(items)))]


def register_item(line, entry, why, cls=None):
    item = {"line": line, "why": why}
    if cls:
        item["class"] = cls
    item["entry"] = entry
    return item


def sample_auditors(args, seed):
    day = args.day or datetime.now(UTC).strftime("%Y-%m-%d")
    try:
        datetime.strptime(day, "%Y-%m-%d")
    except ValueError as e:
        raise Refusal(f"--day must be YYYY-MM-DD, got {day!r}") from e
    rate_register = read_rate(args.rates_from or args.limits, KEY_REGISTER)
    rate_unit = read_rate(args.rates_from or args.limits, KEY_UNIT)

    always, classes = [], {c: [] for c in SAMPLED_CLASSES}
    cache = {}
    for line, entry in read_jsonl(args.register, "register"):
        if entry.get("by") == EXCLUDED_BY:
            continue
        ts = parse_ts(entry.get("ts"), f"register line {line}")
        if ts.strftime("%Y-%m-%d") != day:
            continue
        reasons = []
        if touches_trust(entry, args.scopes_dir, cache):
            reasons.append("always-trust")
        if is_self_approval(entry):
            reasons.append("always-self-approval")
        if reasons:
            always.append((line, ts, entry, reasons, None))
        else:
            classes[sampled_class(entry)].append((line, ts, entry))

    items = list(always)
    population = {}
    for cls in SAMPLED_CLASSES:
        pool = sorted(classes[cls], key=order_key_entry)
        population[cls] = len(pool)
        for line, ts, entry in draw(
            pool, draw_count(rate_register, len(pool)), seed, cls, day
        ):
            items.append((line, ts, entry, ["sampled"], cls))
    items.sort(key=lambda it: (it[1], canon(it[2]), it[0]))
    out_items = [register_item(it[0], it[2], it[3], it[4]) for it in items]

    units = {}
    for line, w in read_jsonl(args.worklog, "worklog"):
        if w.get("event") != MERGED_EVENT or not w.get("unit"):
            continue
        ts = parse_ts(w.get("ts"), f"worklog line {line}")
        if ts.strftime("%Y-%m-%d") != day:
            continue
        key = (ts, canon(w), line)
        if w["unit"] not in units or key < units[w["unit"]][0]:
            units[w["unit"]] = (key, line, w)
    pool = sorted(units.values(), key=lambda u: u[0])
    drawn = draw(pool, draw_count(rate_unit, len(pool)), seed, "units", day)
    drawn.sort(key=lambda u: u[0])
    for _, line, w in drawn:
        out_items.append(
            {
                "unit": w["unit"],
                "line": line,
                "why": ["merged-unit"],
                "worklog": w,
            }
        )
    return {
        "seed": seed,
        "day": day,
        "rates": {KEY_REGISTER: rate_register, KEY_UNIT: rate_unit},
        "population": {
            **population,
            "always-trust": sum(1 for a in always if "always-trust" in a[3]),
            "always-self-approval": sum(
                1 for a in always if "always-self-approval" in a[3]
            ),
            "merged-units": len(pool),
        },
        "items": out_items,
    }


def order_key_entry(item):
    line, ts, entry = item
    return (ts, canon(entry), line)


def sample_ace_calls(args, seed):
    rate = read_rate(args.rates_from or args.limits, KEY_ACE)
    if args.since is not None:
        since = parse_ts(args.since, "--since")
    else:
        now = datetime.now(UTC).replace(microsecond=0)
        since = now - timedelta(days=DEFAULT_DAYS if args.days is None else args.days)
    label = since.strftime("%Y-%m-%dT%H:%M:%SZ")

    rules, others = [], []
    for line, entry in read_jsonl(args.register, "register"):
        if entry.get("decision") != CALL_DECISION or entry.get("by") != CALL_BY:
            continue
        ts = parse_ts(entry.get("ts"), f"register line {line}")
        if ts < since:
            continue
        (rules if is_rule_change(entry) else others).append((line, ts, entry))
    others.sort(key=order_key_entry)
    count = min(len(others), max(1, draw_count(rate, len(others))))
    items = [(line, ts, e, ["always-rule-change"], None) for line, ts, e in rules]
    items += [
        (line, ts, e, ["sampled"], None)
        for line, ts, e in draw(others, count, seed, "ace-calls", label)
    ]
    items.sort(key=lambda it: (it[1], canon(it[2]), it[0]))
    out_items = []
    for line, _ts, entry, reasons, _cls in items:
        item = register_item(line, entry, reasons)
        item["not_escalated_because"] = entry.get("not_escalated_because")
        out_items.append(item)
    return {
        "seed": seed,
        "since": label,
        "rates": {KEY_ACE: rate},
        "population": {
            "calls": len(rules) + len(others),
            "rule-changes": len(rules),
            "other": len(others),
        },
        "items": out_items,
    }


# --------------------------------------------------------------------------------------------------------- command


def build_parser():
    p = argparse.ArgumentParser(
        prog="records_sample.py",
        description="Draw the register auditors' sample or the chief engineer's sample of the ACE's calls.",
    )
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("auditors", "ace-calls"):
        s = sub.add_parser(name)
        s.add_argument("--seed", type=int, help="the seed; drawn and printed if absent")
        s.add_argument(
            "--register", default=str(ROOT / "ops" / "logs" / "register.jsonl")
        )
        s.add_argument(
            "--worklog", default=str(ROOT / "ops" / "logs" / "worklog.jsonl")
        )
        s.add_argument("--scopes-dir", default=str(ROOT / "ops" / "work-packages"))
        src = s.add_mutually_exclusive_group()
        src.add_argument("--limits", default=str(ROOT / "ops" / "limits.yaml"))
        src.add_argument("--rates-from", help="read the rates from this file instead")
        if name == "auditors":
            s.add_argument("--day", help="a UTC day, YYYY-MM-DD (default today)")
        else:
            win = s.add_mutually_exclusive_group()
            win.add_argument("--since", help="window start, an ISO 8601 UTC timestamp")
            win.add_argument(
                "--days",
                type=int,
                help=f"window of the last N days (default {DEFAULT_DAYS})",
            )
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command == "ace-calls" and args.days is not None and args.days < 0:
        print("error: --days must not be negative", file=sys.stderr)
        return 2
    seed = args.seed if args.seed is not None else secrets.randbelow(2**32)
    try:
        if args.command == "auditors":
            result = sample_auditors(args, seed)
        else:
            result = sample_ace_calls(args, seed)
    except Refusal as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
