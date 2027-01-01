"""S0/WP20-R5 (unit U4): work packages in flight and awaiting acceptance, computed from the worklog.

Every planted worklog is a small tree (the real catalogue, schemas, lifecycle and limits) checked by `check`; the
rule's own findings are the ones read, and nothing else may be raised by the plant. The rule starts at the `ts` of the
first `history` entry of `ops/limits.yaml` that names the awaiting key (RULE_TS below is that entry's).
"""

import io
import json
import re
import shutil
import sys
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]
TOOLS = ROOT / "org" / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

WORKLOG = "ops/logs/worklog.jsonl"
LIMITS = "ops/limits.yaml"
AWAITING_KEY = "work_packages_awaiting_acceptance_per_subsystem"
DATA = (
    "org/records.yaml",
    "org/gates.yaml",
    "org/signals.yaml",
    "org/lifecycle.yaml",
    LIMITS,
)
IN_FLIGHT = "worklog-in-flight-cap"
AWAITING = "worklog-awaiting-cap"
MINE = {IN_FLIGHT, AWAITING}
RULE_TS = "2027-01-01T06:05:00Z"  # the real history entry's ts, `2027-01-01T06:05Z`
FINDING = re.compile(r"^(\S+) (\S+?)(?::(\d+))?: (.*)$")

# the prelude of a package is written before the rule starts, so that a plant's own moves are after it
PRE = "2027-01-01T01:{m:02d}:00Z"


def line(ts, pkg, event, sub="S0", unit="", est=None):
    return {
        "ts": ts,
        "subsystem": sub,
        "package": pkg,
        "unit": unit,
        "type": "T8",
        "event": event,
        "est": est,
        "realized": None,
        "actor": sub,
        "note": "",
    }


def prelude(pkg, minute, sub="S0"):
    """proposed, scoped, approved, staffed: a package ready to start."""
    out = []
    for i, ev in enumerate(("proposed", "scoped", "approved", "staffed")):
        out.append(
            line(
                PRE.format(m=minute + i),
                pkg,
                ev,
                sub,
                est=3 if ev == "approved" else None,
            )
        )
    return out


def day(h, m, s=0, d=2):
    return f"2027-01-{d:02d}T{h:02d}:{m:02d}:{s:02d}Z"


def plant(pkgs, moves, subs=None):
    """A worklog: the prelude of each package in `pkgs`, then `moves` as (ts, pkg, event[, sub])."""
    subs = subs or {}
    out = []
    for i, p in enumerate(pkgs):
        out += prelude(p, 4 * i, subs.get(p, "S0"))
    for mv in moves:
        ts, pkg, ev = mv[:3]
        out.append(line(ts, pkg, ev, mv[3] if len(mv) > 3 else subs.get(pkg, "S0")))
    return out


def make_tree(tmp_path, lines, limits=True, worklog=True):
    for rel in DATA:
        if rel == LIMITS and limits is not True:
            if limits is None:
                continue
            dst = tmp_path / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(limits, encoding="utf-8")
            continue
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, dst)
    shutil.copytree(ROOT / "org" / "schemas", tmp_path / "org" / "schemas")
    if worklog:
        log = tmp_path / WORKLOG
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
    return tmp_path


def run_check(tree):
    from recordslib.cli import main

    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(["check", "--root", str(tree), "--now", "2027-01-05T12:00:00Z"])
    found = []
    for text in out.getvalue().splitlines():
        m = FINDING.match(text)
        if m:
            found.append(
                (m.group(1), int(m.group(3)) if m.group(3) else None, m.group(4))
            )
    return code, found


def refused(tmp_path, lines, allow=(), **kw):
    """The (rule, line number) of the rule's findings; any other finding, but those of the `allow` rules, fails the plant."""
    code, found = run_check(make_tree(tmp_path, lines, **kw))
    other = [f for f in found if f[0] not in MINE and f[0] not in allow]
    assert not other, other
    mine = [(r, n) for r, n, _ in found if r in MINE]
    assert code == (1 if mine or found else 0), (code, found)
    return mine


def lineno(lines, ts, pkg, event):
    return next(
        i + 1
        for i, x in enumerate(lines)
        if (x["ts"], x["package"], x["event"]) == (ts, pkg, event)
    )


# --- in flight ------------------------------------------------------------------------------------------------------


def test_a_third_started_while_two_are_in_flight_is_refused(tmp_path):
    """The shape of S0/WP1b's start of 2026-12-31: a third package-level start with two in flight."""
    lines = plant(
        ["S0/WP1", "S0/WP2", "S0/WP3"],
        [
            (day(8, 0), "S0/WP1", "started"),
            (day(8, 1), "S0/WP2", "started"),
            (day(8, 2), "S0/WP3", "started"),
        ],
    )
    n = lineno(lines, day(8, 2), "S0/WP3", "started")
    assert refused(tmp_path, lines) == [(IN_FLIGHT, n)]


def test_the_finding_names_the_packages_in_flight(tmp_path):
    lines = plant(
        ["S0/WP1", "S0/WP2", "S0/WP3"],
        [
            (day(8, 0), "S0/WP1", "started"),
            (day(8, 1), "S0/WP2", "started"),
            (day(8, 2), "S0/WP3", "started"),
        ],
    )
    _, found = run_check(make_tree(tmp_path, lines))
    msg = next(m for r, _, m in found if r == IN_FLIGHT)
    assert "S0/WP1" in msg and "S0/WP2" in msg and "S0/WP3" in msg


def test_two_in_flight_is_at_the_limit_and_accepted(tmp_path):
    lines = plant(
        ["S0/WP1", "S0/WP2"],
        [(day(8, 0), "S0/WP1", "started"), (day(8, 1), "S0/WP2", "started")],
    )
    assert refused(tmp_path, lines) == []


def test_a_delivered_package_leaves_in_flight_and_is_not_counted(tmp_path):
    pk = ["S0/WP1", "S0/WP2", "S0/WP3"]
    lines = plant(
        pk,
        [
            (day(8, 0), "S0/WP1", "started"),
            (day(8, 1), "S0/WP2", "started"),
            (day(8, 2), "S0/WP1", "delivered"),
            (day(8, 3), "S0/WP3", "started"),
        ],
    )
    assert refused(tmp_path, lines) == []


def test_a_package_with_no_delivered_line_counts_as_in_flight(tmp_path):
    pk = ["S0/WP1", "S0/WP2", "S0/WP3", "S0/WP4"]
    lines = plant(
        pk,
        [
            (day(8, 0), "S0/WP1", "started"),
            (day(8, 1), "S0/WP2", "started"),
            (
                day(9, 0),
                "S0/WP3",
                "started",
            ),  # a third, with no delivered line before it
            (day(9, 1), "S0/WP2", "delivered"),
            (
                day(9, 2),
                "S0/WP4",
                "started",
            ),  # one in flight before (WP1, WP3): refused again
        ],
    )
    n3 = lineno(lines, day(9, 0), "S0/WP3", "started")
    n4 = lineno(lines, day(9, 2), "S0/WP4", "started")
    assert refused(tmp_path, lines) == [(IN_FLIGHT, n3), (IN_FLIGHT, n4)]


def test_a_dropped_line_frees_a_slot(tmp_path):
    pk = ["S0/WP1", "S0/WP2", "S0/WP3"]
    lines = plant(
        pk,
        [
            (day(8, 0), "S0/WP1", "started"),
            (day(8, 1), "S0/WP2", "started"),
            (day(8, 2), "S0/WP1", "dropped"),
            (day(8, 3), "S0/WP3", "started"),
        ],
    )
    assert refused(tmp_path, lines) == []


# --- returned ---------------------------------------------------------------------------------------------------------


def returned_plant(others):
    """WP1 started, delivered, returned; `others` of WP2 and WP3 started; then WP1 restarts."""
    pk = ["S0/WP1", "S0/WP2", "S0/WP3"]
    moves = [
        (day(8, 0), "S0/WP1", "started"),
        (day(8, 1), "S0/WP1", "delivered"),
        (day(8, 2), "S0/WP1", "returned"),
    ]
    moves += [(day(8, 3 + i), f"S0/WP{2 + i}", "started") for i in range(others)]
    moves.append((day(9, 0), "S0/WP1", "started"))
    return plant(pk, moves)


def test_a_returned_package_is_in_neither_set_and_its_restart_is_accepted_with_one_other(
    tmp_path,
):
    assert refused(tmp_path, returned_plant(1)) == []


def test_a_restart_after_returned_is_refused_with_two_others_in_flight(tmp_path):
    lines = returned_plant(2)
    n = lineno(lines, day(9, 0), "S0/WP1", "started")
    assert refused(tmp_path, lines) == [(IN_FLIGHT, n)]


def test_a_returned_package_does_not_count_while_it_waits_to_restart(tmp_path):
    """Returned, WP2 and WP3 started: two in flight, not three (the returned package is in neither set)."""
    lines = plant(
        ["S0/WP1", "S0/WP2", "S0/WP3"],
        [
            (day(8, 0), "S0/WP1", "started"),
            (day(8, 1), "S0/WP1", "delivered"),
            (day(8, 2), "S0/WP1", "returned"),
            (day(8, 3), "S0/WP2", "started"),
            (day(8, 4), "S0/WP3", "started"),
        ],
    )
    assert refused(tmp_path, lines) == []


# --- awaiting acceptance -----------------------------------------------------------------------------------------------


def awaiting_plant(waiting, then=()):
    """`waiting` packages each started and delivered in turn (never accepted), then a start of the last one."""
    pk = [f"S0/WP{i}" for i in range(1, waiting + 2)]
    moves = []
    for i in range(waiting):
        moves.append((day(8, 2 * i), pk[i], "started"))
        moves.append((day(8, 2 * i + 1), pk[i], "delivered"))
    moves.append((day(10, 0), pk[-1], "started"))
    moves += list(then)
    return pk, plant(pk, moves)


def test_a_started_while_four_are_awaiting_is_refused_and_the_fourth_delivered_is_not(
    tmp_path,
):
    _, lines = awaiting_plant(4)
    n = lineno(lines, day(10, 0), "S0/WP5", "started")
    assert refused(tmp_path, lines) == [(AWAITING, n)]


def test_a_started_while_three_are_awaiting_is_accepted(tmp_path):
    _, lines = awaiting_plant(3)
    assert refused(tmp_path, lines) == []


def test_an_accepted_line_frees_the_awaiting_count(tmp_path):
    pk = [f"S0/WP{i}" for i in range(1, 6)]
    moves = []
    for i in range(4):
        moves += [
            (day(8, 2 * i), pk[i], "started"),
            (day(8, 2 * i + 1), pk[i], "delivered"),
        ]
    moves.append((day(9, 0), pk[0], "accepted"))
    moves.append((day(10, 0), pk[4], "started"))
    assert refused(tmp_path, plant(pk, moves)) == []


def test_a_dropped_line_frees_the_awaiting_count(tmp_path):
    pk = [f"S0/WP{i}" for i in range(1, 6)]
    moves = []
    for i in range(4):
        moves += [
            (day(8, 2 * i), pk[i], "started"),
            (day(8, 2 * i + 1), pk[i], "delivered"),
        ]
    moves.append((day(9, 0), pk[0], "dropped"))
    moves.append((day(10, 0), pk[4], "started"))
    assert refused(tmp_path, plant(pk, moves)) == []


def test_a_returned_line_frees_the_awaiting_count(tmp_path):
    pk = [f"S0/WP{i}" for i in range(1, 6)]
    moves = []
    for i in range(4):
        moves += [
            (day(8, 2 * i), pk[i], "started"),
            (day(8, 2 * i + 1), pk[i], "delivered"),
        ]
    moves.append((day(9, 0), pk[0], "returned"))
    moves.append((day(10, 0), pk[4], "started"))
    assert refused(tmp_path, plant(pk, moves)) == []


# --- what is not counted -------------------------------------------------------------------------------------------------


def test_unit_level_started_lines_are_not_counted(tmp_path):
    pk = ["S0/WP1", "S0/WP2", "S0/WP3"]
    lines = plant(
        pk,
        [(day(8, 0), "S0/WP1", "started"), (day(8, 1), "S0/WP2", "started")],
    )
    for i in range(3):
        lines.append(
            line(day(8, 2 + i), "S0/WP1", "planned", unit=f"S0/WP1-U{i}", est=2)
        )
        lines.append(line(day(8, 2 + i, 30), "S0/WP1", "started", unit=f"S0/WP1-U{i}"))
    lines.append(line(day(9, 0), "S0/WP3", "started"))
    n = lineno(lines, day(9, 0), "S0/WP3", "started")
    # the third package start is refused; the unit starts raised no finding of the rule
    assert refused(tmp_path, lines) == [(IN_FLIGHT, n)]


def test_a_second_subsystems_lines_are_not_counted(tmp_path):
    pk = ["S0/WP1", "S0/WP2", "S3/WP1"]
    lines = plant(
        pk,
        [
            (day(8, 0), "S0/WP1", "started"),
            (day(8, 1), "S0/WP2", "started"),
            (day(8, 2), "S3/WP1", "started"),
        ],
        subs={"S3/WP1": "S3"},
    )
    assert refused(tmp_path, lines) == []


# --- from when the rule applies ---------------------------------------------------------------------------------------------


def three_starts(ts3):
    lines = plant(["S0/WP1", "S0/WP2", "S0/WP3"], [])
    lines += [
        line("2027-01-01T01:50:00Z", "S0/WP1", "started"),
        line("2027-01-01T01:51:00Z", "S0/WP2", "started"),
        line(ts3, "S0/WP3", "started"),
    ]
    return lines


def test_a_breach_before_the_rules_ts_is_never_refused(tmp_path):
    assert refused(tmp_path, three_starts("2027-01-01T06:04:59Z")) == []


def test_a_line_before_the_rules_ts_without_seconds_or_zone_is_never_refused(tmp_path):
    # a zone-less ts is a schema finding of its own; the rule reads it as UTC, as the replay does
    assert refused(tmp_path, three_starts("2027-01-01T06:04"), allow=("schema",)) == []


@pytest.mark.parametrize(
    "ts", ["2027-01-01T06:05:00Z", "2027-01-01T06:05:30Z", "2027-01-01T06:05"]
)
def test_a_breach_at_or_after_the_rules_ts_is_refused_by_parsed_time_not_text(
    tmp_path, ts
):
    """`06:05:00Z` and `06:05:30Z` sort before `06:05Z` as text ('Z' follows ':'); parsed, they are at or after it."""
    lines = three_starts(ts)
    assert refused(tmp_path, lines, allow=("schema",)) == [(IN_FLIGHT, len(lines))]


def test_the_rules_ts_is_read_from_the_history_entry_not_a_constant(tmp_path):
    limits = yaml.safe_load((ROOT / LIMITS).read_text())
    for h in limits["history"]:
        if AWAITING_KEY in h["change"]:
            h["ts"] = "2027-03-01T00:00Z"
    text = yaml.safe_dump(limits, sort_keys=False, width=200)
    lines = three_starts("2027-01-02T08:00:00Z")
    assert refused(tmp_path, lines, limits=text) == []


def test_the_first_history_entry_naming_the_key_sets_the_start(tmp_path):
    limits = yaml.safe_load((ROOT / LIMITS).read_text())
    entry = next(h for h in limits["history"] if AWAITING_KEY in h["change"])
    later = dict(entry, ts="2027-03-01T00:00Z")
    limits["history"].append(later)
    text = yaml.safe_dump(limits, sort_keys=False, width=200)
    lines = three_starts("2027-01-02T08:00:00Z")
    assert refused(tmp_path, lines, limits=text) == [(IN_FLIGHT, len(lines))]


# --- silent ------------------------------------------------------------------------------------------------------------------


def test_silent_with_no_limits_file(tmp_path):
    _, found = run_check(make_tree(tmp_path, three_starts(day(8, 0)), limits=None))
    assert not [f for f in found if f[0] in MINE]


def test_silent_with_no_history_entry_naming_the_key(tmp_path):
    limits = yaml.safe_load((ROOT / LIMITS).read_text())
    limits["history"] = [
        h for h in limits["history"] if AWAITING_KEY not in h["change"]
    ]
    text = yaml.safe_dump(limits, sort_keys=False, width=200)
    assert refused(tmp_path, three_starts(day(8, 0)), limits=text) == []


def test_silent_with_no_worklog(tmp_path):
    _, found = run_check(make_tree(tmp_path, [], worklog=False))
    assert not [f for f in found if f[0] in MINE]


def test_the_rule_says_why_it_is_silent_in_a_note(tmp_path):
    from recordslib.check import run_check as run

    tree = make_tree(tmp_path, three_starts(day(8, 0)), limits=None)
    _, notes, _ = run(tree, datetime(2027, 1, 5, tzinfo=UTC))
    assert any("in flight" in n or "in-flight" in n for n in notes)


# --- corrections reuse the replay --------------------------------------------------------------------------------------------


def test_a_correcting_line_stands_in_place_of_its_target_and_is_not_a_second_start(
    tmp_path,
):
    pk = ["S0/WP1", "S0/WP2", "S0/WP3"]
    lines = plant(
        pk,
        [(day(8, 0), "S0/WP1", "started"), (day(8, 1), "S0/WP2", "started")],
    )
    fix = line(day(8, 5), "S0/WP2", "started")
    fix["corrects"] = day(8, 1)
    fix["note"] = "restated"
    lines.append(fix)
    lines.append(line(day(8, 9), "S0/WP3", "started"))
    n = lineno(lines, day(8, 9), "S0/WP3", "started")
    # WP2 is in flight once (the correction replaces its start); the third package is the one refused
    assert refused(tmp_path, lines) == [(IN_FLIGHT, n)]


# --- the library function ------------------------------------------------------------------------------------------------------


def test_the_counting_function_reads_both_sets_per_subsystem(tmp_path):
    from recordslib.worklog_flight import count_flight

    pk = ["S0/WP1", "S0/WP2", "S0/WP3", "S3/WP1"]
    lines = plant(
        pk,
        [
            (day(8, 0), "S0/WP1", "started"),
            (day(8, 1), "S0/WP2", "started"),
            (day(8, 2), "S0/WP2", "delivered"),
            (day(8, 3), "S3/WP1", "started"),
        ],
        subs={"S3/WP1": "S3"},
    )
    tree = make_tree(tmp_path, lines)
    text = (tree / WORKLOG).read_text()
    flight = count_flight(tree, text)
    assert flight.in_flight == {"S0": ["S0/WP1"], "S3": ["S3/WP1"]}
    assert flight.awaiting == {"S0": ["S0/WP2"]}


def test_the_library_module_names_no_event_or_state_list():
    src = (ROOT / "org/tools/recordslib/worklog_flight.py").read_text()
    import ast

    bad = [
        n.lineno
        for n in ast.walk(ast.parse(src))
        if isinstance(n, ast.List | ast.Tuple | ast.Set)
        and sum(
            isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts
        )
        >= 2
    ]
    assert bad == []


# --- append refuses too ----------------------------------------------------------------------------------------------------------


def run_append(tree, new, writer="S0"):
    from recordslib.cli import main

    out, err = io.StringIO(), io.StringIO()
    argv = ["append", WORKLOG, json.dumps(new), "--as", writer, "--root", str(tree)]
    with redirect_stdout(out), redirect_stderr(err):
        code = main([*argv, "--now", "2027-01-05T12:00:00Z"])
    return code, out.getvalue() + err.getvalue()


def test_append_refuses_a_third_start_and_leaves_the_log_unchanged(tmp_path):
    lines = plant(
        ["S0/WP1", "S0/WP2", "S0/WP3"],
        [(day(8, 0), "S0/WP1", "started"), (day(8, 1), "S0/WP2", "started")],
    )
    tree = make_tree(tmp_path, lines)
    before = (tree / WORKLOG).read_bytes()
    code, text = run_append(tree, line(day(8, 2), "S0/WP3", "started"))
    assert code != 0 and IN_FLIGHT in text, text
    assert (tree / WORKLOG).read_bytes() == before


def test_append_refuses_a_start_above_the_awaiting_cap(tmp_path):
    pk, lines = awaiting_plant(4)
    lines = lines[:-1]  # without the final start
    tree = make_tree(tmp_path, lines)
    before = (tree / WORKLOG).read_bytes()
    code, text = run_append(tree, line(day(10, 0), pk[-1], "started"))
    assert code != 0 and AWAITING in text, text
    assert (tree / WORKLOG).read_bytes() == before


def test_append_accepts_the_delivered_line_that_makes_the_fourth_awaiting(tmp_path):
    pk = [f"S0/WP{i}" for i in range(1, 5)]
    moves = []
    for i in range(3):
        moves += [
            (day(8, 2 * i), pk[i], "started"),
            (day(8, 2 * i + 1), pk[i], "delivered"),
        ]
    moves.append((day(9, 0), pk[3], "started"))
    tree = make_tree(tmp_path, plant(pk, moves))
    code, text = run_append(tree, line(day(9, 5), pk[3], "delivered"))
    assert code == 0, text


def test_append_accepts_a_second_start(tmp_path):
    lines = plant(
        ["S0/WP1", "S0/WP2"],
        [(day(8, 0), "S0/WP1", "started")],
    )
    tree = make_tree(tmp_path, lines)
    code, text = run_append(tree, line(day(8, 1), "S0/WP2", "started"))
    assert code == 0, text


# --- the data ---------------------------------------------------------------------------------------------------------------------


def test_the_real_limits_has_exactly_one_history_entry_naming_the_awaiting_key():
    limits = yaml.safe_load((ROOT / LIMITS).read_text())
    named = [h for h in limits["history"] if AWAITING_KEY in h["change"]]
    assert len(named) == 1
    assert limits["concurrency"][AWAITING_KEY] == 3
    assert limits["concurrency"]["work_packages_in_flight_per_subsystem"] == 2


def test_the_rules_ts_of_the_real_limits_is_the_one_these_plants_assume():
    from recordslib.cutoff import parse_ts

    limits = yaml.safe_load((ROOT / LIMITS).read_text())
    entry = next(h for h in limits["history"] if AWAITING_KEY in h["change"])
    assert parse_ts(entry["ts"]) == parse_ts(RULE_TS)


def test_the_schema_declares_the_key():
    schema = yaml.safe_load((ROOT / "org/schemas/limits.schema.yaml").read_text())
    props = schema["properties"]["concurrency"]["properties"]
    assert props[AWAITING_KEY]["type"] == "integer"
    assert props[AWAITING_KEY]["minimum"] == 1


def test_protocol_section_14_defines_in_flight_once():
    text = (ROOT / "org/PROTOCOL.md").read_text()
    sec = text.split("## 14. Limits and calibration")[1].split("\n## 15.")[0]
    assert sec.count("in flight") >= 1
    assert "awaiting acceptance" in sec
    assert "worklog" in sec and AWAITING_KEY in sec


def test_the_rule_is_discovered_with_both_ids():
    from recordslib.check import all_rule_ids

    ids = all_rule_ids()
    assert IN_FLIGHT in ids and AWAITING in ids
