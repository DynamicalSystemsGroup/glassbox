"""Worklog replay against org/lifecycle.yaml (S0/WP2a, unit U3; requirements R6 and R19).

Each planted-failure fixture under fixtures/ is a small worklog; the table gives the (rule, line) findings of the
worklog-* rules it must raise, and nothing else.
"""

import json

import pytest
from worklog_helpers import FIXTURES, ROOT, WORKLOG, check_worklog

ILLEGAL = "worklog-illegal-move"
UNPLANNED = "worklog-unit-unplanned"
OPEN_UNIT = "worklog-open-unit"
EST = "worklog-est"
DANGLING = "worklog-corrects-dangling"
ORDER = "worklog-corrects-order"
UNKNOWN = "worklog-unknown-event"

CASES = {
    # replay against the lifecycle (R6)
    "clean": [],
    "clean-return-loop": [],
    "clean-units-and-cadence": [],
    "skipped-state": [(ILLEGAL, 2)],
    "first-move-not-proposed": [(ILLEGAL, 1)],
    "out-of-terminal": [(ILLEGAL, 8)],
    "dropped-then-scoped": [(ILLEGAL, 4)],
    "unit-unplanned": [(UNPLANNED, 6)],
    "unit-replanned": [(ILLEGAL, 7)],
    "unit-after-done": [(ILLEGAL, 9)],
    "delivered-open-unit": [(OPEN_UNIT, 8)],
    "approved-no-est": [(EST, 3)],
    "planned-est-4": [(EST, 6)],
    "cadence-unprefixed": [(ILLEGAL, 1)],
    "unknown-event": [(UNKNOWN, 2)],
    # corrects
    "corrects-dangling": [(DANGLING, 2)],
    "corrects-wrong-event": [(DANGLING, 2)],
    "corrects-before-target": [(ORDER, 4)],
    "corrects-late-replan": [],
    # the bootstrap window (R19)
    "window-out-of-order": [],
    "window-closed": [(ILLEGAL, 8)],
    "window-accepted-without-approved": [(ILLEGAL, 3)],
    "window-units-in-file-order": [(UNPLANNED, 5)],
    "window-cadence-unprefixed": [(ILLEGAL, 1)],
    "bootstrap-real": [],
    "bootstrap-real-late-proposed": [],
}


def test_every_fixture_is_in_the_table():
    on_disk = {p.stem for p in FIXTURES.glob("*.jsonl")}
    assert on_disk == set(CASES)


@pytest.mark.parametrize("case", sorted(CASES))
def test_fixture(tmp_path, case):
    text = (FIXTURES / f"{case}.jsonl").read_text(encoding="utf-8")
    code, allf, mine = check_worklog(tmp_path, text)
    assert sorted(mine) == sorted(CASES[case]), allf
    if not CASES[case]:
        assert (code, allf) == (
            0,
            [],
        )  # the clean cases are clean in every rule, schema included
    else:
        assert code == 1


def test_cadence_step_is_skipped_and_the_unprefixed_one_refused(tmp_path):
    base = json.loads((FIXTURES / "cadence-unprefixed.jsonl").read_text())
    manual = dict(base, note="manual: standup 4 posted")
    code, _, mine = check_worklog(tmp_path / "a", json.dumps(manual) + "\n")
    assert (code, mine) == (0, [])
    code, _, mine = check_worklog(tmp_path / "b", json.dumps(base) + "\n")
    assert code == 1 and mine == [(ILLEGAL, 1)]


def test_window_end_is_the_wp2a_accepted_line(tmp_path):
    """The same two out-of-order lines pass before WP2a's accepted line and are refused after it."""
    inside = (FIXTURES / "window-out-of-order.jsonl").read_text()
    code, _, mine = check_worklog(tmp_path / "in", inside)
    assert (code, mine) == (0, [])
    lines = inside.splitlines()
    late = lines[
        :3
    ]  # approved, scoped, proposed for S0/WP91; the cadence step stays inside
    rest = lines[4:]
    code, _, mine = check_worklog(tmp_path / "out", "\n".join(rest + late) + "\n")
    assert code == 1 and (ILLEGAL, 8) in mine


def test_window_has_no_end_without_wp2a_accepted(tmp_path):
    inside = (FIXTURES / "window-out-of-order.jsonl").read_text().splitlines()
    text = "\n".join(inside[:4] + inside[4:-1]) + "\n"  # WP2a's accepted line removed
    code, _, mine = check_worklog(tmp_path, text)
    assert (code, mine) == (0, [])


def test_real_tree_has_no_worklog_findings(root=ROOT):
    from recordslib.cli import main

    assert main(["check", "--root", str(root)]) == 0
    assert (root / WORKLOG).is_file()


UNREADABLE = "worklog-lifecycle-unreadable"
CORRUPT = (FIXTURES / "lifecycle-corrupt.yaml").read_text(encoding="utf-8")


def test_deleted_lifecycle_is_a_finding(tmp_path):
    text = (FIXTURES / "clean.jsonl").read_text(encoding="utf-8")
    code, _, mine = check_worklog(tmp_path, text, lifecycle=None)
    assert code == 1 and [m[0] for m in mine] == [UNREADABLE]


def test_corrupt_lifecycle_is_a_finding(tmp_path):
    text = (FIXTURES / "clean.jsonl").read_text(encoding="utf-8")
    code, _, mine = check_worklog(tmp_path, text, lifecycle=CORRUPT)
    assert code == 1 and [m[0] for m in mine] == [UNREADABLE]


def test_no_worklog_and_no_lifecycle_is_quiet(tmp_path):
    code, allf, _ = check_worklog(tmp_path, None, lifecycle=None)
    assert (code, allf) == (0, [])


def test_worklog_wholly_before_the_cutoff_needs_no_lifecycle(tmp_path):
    old = json.loads((FIXTURES / "cadence-unprefixed.jsonl").read_text())
    old["ts"] = "2026-12-30T10:00:00Z"
    code, allf, _ = check_worklog(tmp_path, json.dumps(old) + "\n", lifecycle=None)
    assert (code, allf) == (0, [])
