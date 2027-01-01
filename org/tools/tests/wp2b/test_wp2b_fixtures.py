"""The plants themselves (S0/WP2b-U1): they obey the real schemas and have the counts the sampler tests rely on.

These tests need no tool module, so they carry no PENDING marker: they pass now. If a fixture drifts from the schema or
from its stated counts, every sampler test below would mean nothing, so this is where it is caught first.
"""

import json

import yaml
from wp2bhelpers import (
    AUDITOR,
    BOTH,
    CONTRACT,
    DECISION_CLASS,
    LOCK_KEYS,
    MERGED_UNITS,
    OTHER,
    OTHERDAY,
    ROOT,
    SCOPE,
    SELFAPP,
    TRUST,
    Reg,
    ceil_exact,
    fractional_literals,
    git,
    make_plant,
    make_repo,
    plant_lock,
    planted_register,
    planted_worklog,
    race,
)


def _registry():
    from recordslib.schemas import SchemaRegistry

    return SchemaRegistry(ROOT / "org" / "schemas")


REG = _registry()


def test_planted_register_entries_obey_the_register_schema():
    bad = []
    for e in planted_register().entries:
        bad += [(e["note"], p, m) for p, m in REG.validate("register.schema.yaml", e)]
    assert not bad, bad


def test_planted_worklog_lines_obey_the_worklog_schema():
    bad = []
    for n, e in enumerate(planted_worklog(), 1):
        bad += [(n, p, m) for p, m in REG.validate("worklog.schema.yaml", e)]
    assert not bad, bad


def test_planted_register_has_every_decision_kind_the_schema_allows():
    schema = yaml.safe_load(
        (ROOT / "org/schemas/register.schema.yaml").read_text(encoding="utf-8")
    )
    allowed = set(schema["properties"]["decision"]["enum"])
    used = {e["decision"] for e in planted_register().entries}
    assert used == allowed, (
        f"plant lacks {allowed - used}, schema lacks {used - allowed}"
    )


def test_planted_class_sizes_are_the_ones_the_draw_tests_assume():
    r = planted_register()
    day = {n for n, c in r.truth.items() if c not in (AUDITOR, OTHERDAY)}
    sizes = {c: len(r.notes(c)) for c in (TRUST, SELFAPP, BOTH, CONTRACT, SCOPE, OTHER)}
    assert sizes == {
        TRUST: 7,
        BOTH: 1,
        SELFAPP: 3,
        CONTRACT: 7,
        SCOPE: 9,
        OTHER: 11,
    }, sizes
    assert len(day) == 38
    assert len(r.notes(AUDITOR)) == 4 and len(r.notes(OTHERDAY)) == 5
    # no class's draw is an exact product, so ceil() cannot hide a float slip
    for n, rate in ((7, 0.3), (9, 0.3), (11, 0.3), (6, 0.25)):
        assert (rate * n) != int(rate * n)
    assert (ceil_exact(0.3, 7), ceil_exact(0.3, 9), ceil_exact(0.3, 11)) == (3, 3, 4)
    assert ceil_exact(0.25, len(MERGED_UNITS)) == 2


def test_planted_dates_are_in_the_past_so_ts_in_future_is_not_tripped():
    from datetime import UTC, datetime

    last = max(e["ts"] for e in planted_register().entries)
    assert datetime.strptime(last, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=UTC
    ) < datetime.now(UTC)


def test_the_plant_is_written_as_the_tool_will_read_it(tmp_path):
    p = make_plant(tmp_path / "plant")
    lines = p.register.read_text(encoding="utf-8").splitlines()
    assert len(lines) == len(planted_register().entries)
    assert all(json.loads(ln) for ln in lines)
    types = {}
    for f in sorted(p.scopes.rglob("*-scope-of-work.md")):
        front = yaml.safe_load(f.read_text(encoding="utf-8").split("---")[1])
        types[front["id"]] = (front["type"], front["factoring"]["boundaries"])
    assert types == {
        "S1/WP1": ("T7", []),
        "S2/WP1": ("T4", ["B3"]),
        "S3/WP1": ("T4", []),
    }
    assert not (p.scopes / "S4").exists(), "S4/WP1 must have no scope file"
    audit = yaml.safe_load(p.limits.read_text(encoding="utf-8"))["audit"]
    assert audit == {
        "register_sample_rate": 0.3,
        "merged_unit_sample_rate": 0.25,
        "ace_call_sample_rate": 0.2,
    }


def test_the_register_builder_refuses_nothing_the_schema_would_not():
    r = Reg()
    for d in (
        "approved",
        "accepted",
        "returned",
        "dropped",
        "contract-decided",
        "team-addition",
        "scope-revised",
        "overturned",
        "call",
        "audit-exception",
        "audit-held",
    ):
        by = {"audit-exception": "office", "audit-held": "auditor"}.get(d, "ACE")
        r.add(f"d:{d}", OTHER, d, by=by)
    for e in r.entries:
        assert not list(REG.validate("register.schema.yaml", e)), e["note"]


def test_the_race_harness_releases_its_processes_together(tmp_path):
    """The barrier works: two children that only print the time are released within a fraction of a second."""
    script = tmp_path / "stamp.py"
    script.write_text("import time; print(repr(time.time()))\n", encoding="utf-8")
    spreads = []
    for _ in range(5):
        a, b = race(script, [(tmp_path, []), (tmp_path, [])])
        assert a.code == b.code == 0
        spreads.append(abs(float(a.out) - float(b.out)))
    assert max(spreads) < 0.25, spreads


def test_a_planted_lock_has_the_keys_take_prints(tmp_path):
    repo = make_repo(tmp_path)
    doc = plant_lock(repo)
    assert set(doc) == LOCK_KEYS
    assert json.loads(repo.lock_file.read_text(encoding="utf-8")) == doc
    for tree in repo.trees:
        assert git(tree, "status", "--porcelain") == ""
    common = git(repo.a, "rev-parse", "--path-format=absolute", "--git-common-dir")
    assert common == str(repo.common)


def test_the_throwaway_repository_has_two_linked_worktrees(tmp_path):
    repo = make_repo(tmp_path)
    listing = git(repo.main, "worktree", "list", "--porcelain")
    assert str(repo.a) in listing and str(repo.b) in listing
    assert (repo.a / ".git").is_file() and (repo.b / ".git").is_file()


def test_the_decision_class_table_covers_every_decision_the_schema_allows():
    """R8's 'every decision falls in exactly one class' test is parametrised over this table."""
    schema = yaml.safe_load(
        (ROOT / "org/schemas/register.schema.yaml").read_text(encoding="utf-8")
    )
    allowed = set(schema["properties"]["decision"]["enum"])
    assert set(DECISION_CLASS) == allowed, (
        f"the schema now allows {allowed - set(DECISION_CLASS)} and no longer {set(DECISION_CLASS) - allowed}: "
        "the class table and the R8 tests over it must be extended"
    )


def test_the_built_in_rate_grep_finds_a_planted_rate():
    """R5's grep can fail: a rate standing in source, as a number or as a string, is found; bounds and ints are not."""
    assert fractional_literals("RATE = 0.2\n") == [(1, 0.2)]
    assert fractional_literals("x = cfg.get('r', '.1')\n") == [(1, ".1")]
    assert fractional_literals("if p < 1.0 or p > 0: n = 10\n") == []
