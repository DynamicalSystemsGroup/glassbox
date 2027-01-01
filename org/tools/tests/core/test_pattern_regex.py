"""`pattern_regex`: a directory pattern expands its placeholders too (S0/WP24-U1).

Defect: `ops/debriefs/<S>/` matched only a directory literally named `<S>`, so no debrief file could pass `check`.
"""

import re

import pytest
import yaml
from conftest import ROOT, put, run_check
from recordslib.loader import pattern_regex

SAMPLES = {"<S>": "S0", "WPn": "WP1a", "<id>": "sample", "<beat>": "sample"}


def matches(pattern, path):
    return pattern_regex(pattern).fullmatch(path) is not None


@pytest.mark.parametrize("path", ["ops/debriefs/S0/x.md", "ops/debriefs/S10/M1.md"])
def test_directory_placeholder_matches_files_under_it(path):
    assert matches("ops/debriefs/<S>/", path)


@pytest.mark.parametrize(
    "path",
    [
        "ops/debriefs/S11/x.md",
        "ops/debriefs/<S>/x.md",
        "ops/debriefs/S0",
        "ops/debriefs/S0/",
        "ops/debriefs/S0x/y.md",
    ],
)
def test_directory_placeholder_rejects_other_paths(path):
    assert not matches("ops/debriefs/<S>/", path)


def test_directory_without_placeholder_is_unchanged():
    assert matches("ops/briefs/", "ops/briefs/a.md")
    assert matches("ops/briefs/", "ops/briefs/sub/a.md")
    assert not matches("ops/briefs/", "ops/briefs")
    assert not matches("ops/briefs/", "ops/other/a.md")
    assert not matches("ops/briefs/", "opsXbriefs/a.md")


def test_file_patterns_are_unchanged():
    assert matches("ops/scouts/<beat>.md", "ops/scouts/x.md")
    assert not matches("ops/scouts/<beat>.md", "ops/scouts/a/x.md")
    assert matches("ops/records/<S>/WPn.yaml", "ops/records/S3/WP2b.yaml")
    assert not matches("ops/records/<S>/WPn.yaml", "ops/records/S11/WP2.yaml")
    assert not matches("ops/records/<S>/WPn.yaml", "ops/records/<S>/WPn.yaml")


@pytest.mark.parametrize(
    ("pattern", "path", "expected"),
    [
        ("ops/a.b/", "ops/a.b/f.md", True),
        ("ops/a.b/", "ops/aXb/f.md", False),
        ("ops/a+b/", "ops/a+b/f.md", True),
        ("ops/a+b/", "ops/aab/f.md", False),
        ("ops/(x|y)/<S>/", "ops/(x|y)/S0/f.md", True),
        ("ops/(x|y)/<S>/", "ops/x/S0/f.md", False),
        ("ops/a.b/<id>.md", "ops/a.b/n.md", True),
        ("ops/a.b/<id>.md", "ops/aXb/n.md", False),
        ("ops/<id>.md", "ops/nXmd", False),
        ("ops/(x|y)/<beat>.md", "ops/x/n.md", False),
    ],
)
def test_a_literal_with_a_regex_metacharacter_is_matched_as_written(
    pattern, path, expected
):
    assert matches(pattern, path) is expected


def test_check_reports_no_record_unknown_for_a_debrief_file(tree):
    put(tree, "ops/debriefs/S0/a.md", "# a debrief\n")
    _, lines = run_check(tree)
    assert not [l for l in lines if l.startswith("record-unknown")], lines


def test_every_catalogue_directory_pattern_with_a_placeholder_matches_a_sample():
    data = yaml.safe_load((ROOT / "org" / "records.yaml").read_text(encoding="utf-8"))
    dirs = [
        r["path"]
        for r in data["records"]
        if r["path"].endswith("/") and re.search("|".join(SAMPLES), r["path"])
    ]
    assert dirs, "expected at least one placeholder directory pattern"
    for pat in dirs:
        sample = pat
        for ph, val in SAMPLES.items():
            sample = sample.replace(ph, val)
        assert matches(pat, sample + "file.md"), pat
