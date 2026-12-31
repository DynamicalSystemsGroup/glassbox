"""The pre-mission-merge cutoff (S0/WP2a R2): `exempt_before` is data in org/records.yaml."""

from datetime import UTC, datetime

import jsonschema
import pytest
import yaml
from conftest import ROOT, WORKLOG_LINE, jl, put, real_tree_findings, run_check
from recordslib.cutoff import parse_ts

LEGACY = {
    "ts": "2026-12-30T16:06",
    "subsystem": "mission",
    "package": "mission-1-approval",
    "actor": "ACE",
    "unit": "org-md",
    "event": "done",
    "est": None,
    "realized": 3,
    "note": "retroactive",
}


def test_catalogue_carries_the_cutoff_and_its_commit():
    cat = yaml.safe_load((ROOT / "org/records.yaml").read_text())
    assert cat["exempt_before"] == {"utc": "2026-12-31T01:32:03Z", "commit": "d973863"}


def test_cutoff_key_is_in_the_schema():
    schema = yaml.safe_load((ROOT / "org/schemas/records.schema.yaml").read_text())
    assert "exempt_before" in schema["properties"]
    cat = yaml.safe_load((ROOT / "org/records.yaml").read_text())
    bad = dict(cat, exempt_before={"utc": "yesterday", "commit": "d973863"})
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, schema)


@pytest.mark.parametrize(
    ("s", "expected"),
    [
        ("2026-12-30T16:06", datetime(2026, 12, 30, 16, 6, tzinfo=UTC)),
        ("2026-12-31T01:52Z", datetime(2026, 12, 31, 1, 52, tzinfo=UTC)),
        ("2026-12-31T01:52:07Z", datetime(2026, 12, 31, 1, 52, 7, tzinfo=UTC)),
        ("2026-12-31T01:52:07", datetime(2026, 12, 31, 1, 52, 7, tzinfo=UTC)),
        ("yesterday", None),
        ("2026-13-40T99:99Z", None),
        ("", None),
        (None, None),
        (12, None),
    ],
)
def test_parse_ts_is_lenient(s, expected):
    assert parse_ts(s) == expected


def test_legacy_line_before_cutoff_passes(tree):
    put(tree, "ops/logs/worklog.jsonl", jl(LEGACY))
    assert run_check(tree) == (0, [])


def test_same_form_after_cutoff_is_refused(tree):
    late = dict(LEGACY, ts="2026-12-31T02:00", event="ask")
    put(tree, "ops/logs/worklog.jsonl", jl(late))
    code, lines = run_check(tree)
    assert code == 1
    assert lines and all(
        l.startswith("schema ops/logs/worklog.jsonl:1: ") for l in lines
    )


def test_line_at_the_cutoff_second_is_not_exempt(tree):
    at = dict(LEGACY, ts="2026-12-31T01:32:03Z")
    put(tree, "ops/logs/worklog.jsonl", jl(at))
    assert run_check(tree)[0] == 1


def test_line_just_before_the_cutoff_second_is_exempt(tree):
    before = dict(LEGACY, ts="2026-12-31T01:32:02Z")
    put(tree, "ops/logs/worklog.jsonl", jl(before))
    assert run_check(tree) == (0, [])


def test_unreadable_ts_is_refused_whatever_else(tree):
    bad = dict(LEGACY, ts="the other day")
    put(tree, "ops/logs/worklog.jsonl", jl(bad))
    code, lines = run_check(tree)
    assert code == 1
    assert lines[0].startswith("ts-unreadable ops/logs/worklog.jsonl:1: ")


def test_line_without_ts_is_validated_normally(tree):
    bad = {k: v for k, v in LEGACY.items() if k != "ts"}
    put(tree, "ops/logs/worklog.jsonl", jl(bad))
    code, lines = run_check(tree)
    assert code == 1 and lines[0].startswith("schema ")


def test_valid_modern_line_after_cutoff_passes(tree):
    put(tree, "ops/logs/worklog.jsonl", jl(LEGACY, WORKLOG_LINE))
    assert run_check(tree) == (0, [])


def test_cutoff_is_read_from_the_data_not_the_code(tree):
    late = dict(LEGACY, ts="2026-12-31T02:00")
    put(tree, "ops/logs/worklog.jsonl", jl(late))
    assert run_check(tree)[0] == 1
    cat = yaml.safe_load((tree / "org/records.yaml").read_text())
    cat["exempt_before"] = {"utc": "2027-06-01T00:00:00Z", "commit": "d973863"}
    put(tree, "org/records.yaml", yaml.safe_dump(cat))
    assert run_check(tree) == (0, [])


def test_exemption_applies_to_logs_lines_only(tree):
    # a YAML record is never exempt, whatever times it holds
    put(tree, "ops/work-packages/S1/plan.yaml", "ts: 2020-01-01T00:00\n")
    assert run_check(tree)[0] == 1


def test_real_worklog_legacy_lines_pass(root):
    assert real_tree_findings() == (0, [])


def test_line_superseded_by_a_later_correcting_line_is_skipped(tree):
    bad = dict(WORKLOG_LINE, est=4)
    fix = dict(WORKLOG_LINE, est=3, ts="2027-01-04T16:00:00Z", corrects=bad["ts"])
    put(tree, "ops/logs/worklog.jsonl", jl(bad, fix))
    assert run_check(tree) == (0, [])
    assert run_check(tree, "-v")[0] == 0


def test_supersede_is_noted_with_verbose(tree, capsys):
    from recordslib.cli import main

    bad = dict(WORKLOG_LINE, est=4)
    fix = dict(WORKLOG_LINE, est=3, ts="2027-01-04T16:00:00Z", corrects=bad["ts"])
    put(tree, "ops/logs/worklog.jsonl", jl(bad, fix))
    assert main(["check", "--root", str(tree), "-v"]) == 0
    assert "superseded" in capsys.readouterr().err


def test_correction_must_come_later_and_match_package_unit_event(tree):
    bad = dict(WORKLOG_LINE, est=4)
    fix = dict(WORKLOG_LINE, est=3, ts="2027-01-04T16:00:00Z", corrects=bad["ts"])
    # earlier in the file than the line it names: not a supersede
    put(tree, "ops/logs/worklog.jsonl", jl(fix, bad))
    assert run_check(tree)[0] == 1
    # a different unit: not a supersede
    other = dict(fix, unit="S3/WP2-U5")
    put(tree, "ops/logs/worklog.jsonl", jl(bad, other))
    assert run_check(tree)[0] == 1
    # a different event: not a supersede
    other = dict(fix, event="started", est=None)
    put(tree, "ops/logs/worklog.jsonl", jl(bad, other))
    assert run_check(tree)[0] == 1


def test_one_correcting_line_supersedes_only_the_nearest_target(tree):
    first = dict(WORKLOG_LINE, est=4)
    second = dict(WORKLOG_LINE, subsystem="S11", unit="S3/WP2-U5")
    fix = dict(WORKLOG_LINE, est=3, ts="2027-01-04T16:00:00Z", corrects=first["ts"])
    put(tree, "ops/logs/worklog.jsonl", jl(second, first, fix))
    code, lines = run_check(tree)
    assert code == 1
    assert len(lines) == 1
    # the nearest earlier line (est 4, line 2) is superseded; the est 7 line (line 1) keeps its finding
    assert lines[0].startswith("schema ops/logs/worklog.jsonl:1: ")
    assert "S11" in lines[0]


def test_summary_line_counts_superseded_by_default(tree, capsys):
    from recordslib.cli import main

    bad = dict(WORKLOG_LINE, est=4)
    fix = dict(WORKLOG_LINE, est=3, ts="2027-01-04T16:00:00Z", corrects=bad["ts"])
    put(tree, "ops/logs/worklog.jsonl", jl(bad, fix))
    assert main(["check", "--root", str(tree)]) == 0
    err = capsys.readouterr().err
    assert "checked: 0 finding(s), 1 superseded" in err
    assert "superseded by the correcting line" not in err  # per-line notes need -v
