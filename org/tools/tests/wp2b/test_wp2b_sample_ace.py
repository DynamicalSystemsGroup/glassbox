"""S0/WP2b-R7: `sample ace-calls` draws the chief engineer's sample of the ACE's calls; every rule change is always in.

Plant: window from 2026-12-10, three rule changes and eight other calls inside it; outside it a rule change and a
call from before; and entries that are not calls by the ACE (one of them naming a rule file, which must not matter).
"""

from datetime import UTC, datetime, timedelta

import pytest
from wp2bhelpers import (
    PENDING_SAMPLE,
    SEEDS,
    Reg,
    ace_args,
    ceil_exact,
    doc,
    entries,
    make_plant,
    note_of,
    sample,
    why,
)

pytestmark = PENDING_SAMPLE

SINCE = "2026-12-10T00:00:00Z"
RULE = {"rc:evidence-limits", "rc:note-gates org/gates.yaml", "rc:schema"}
CALLS = {f"call:{i}" for i in range(1, 9)}
DOCS = [
    "org/ORG.md",
    "org/PROTOCOL.md",
    "docs/design/capability-map.yaml",
    "ops/work-packages/S0/WP2b-scope-of-work.md",
]


def planted_ace():
    r = Reg("2026-12-15")
    r.add("rc:evidence-limits", "rule", "call", evidence=["ops/limits.yaml"])
    r.add(
        "rc:note-gates org/gates.yaml",
        "rule",
        "call",
        evidence=["ops/work-packages/S0/WP2b-scope-of-work.md"],
    )
    r.add(
        "rc:schema",
        "rule",
        "call",
        evidence=["org/schemas/register.schema.yaml@abc1234"],
    )
    for i in range(1, 9):
        r.add(f"call:{i}", "call", "call", evidence=[DOCS[i % len(DOCS)], "org/ORG.md"])
    r.add(
        "old:rc", "old", "call", evidence=["ops/limits.yaml"], ts="2026-12-09T23:59:59Z"
    )
    r.add("old:call", "old", "call", ts="2026-12-01T10:00:00Z")
    r.add("notcall:approved-rc", "notcall", "approved", evidence=["org/gates.yaml"])
    r.add("notcall:accepted", "notcall", "accepted")
    r.add("notcall:pm", "notcall", "approved", by="PM")
    r.add("notcall:office", "notcall", "scope-revised", by="office")
    r.add(
        "notcall:auditor",
        "notcall",
        "returned",
        by="auditor",
        evidence=["ops/limits.yaml"],
    )
    r.add("notcall:overturned", "notcall", "overturned", evidence=["org/signals.yaml"])
    return r


@pytest.fixture(scope="module")
def plant(tmp_path_factory):
    return make_plant(tmp_path_factory.mktemp("plant"), reg=planted_ace(), worklog=[])


def draw(plant, seed, **kw):
    return doc(sample(ace_args(plant, seed=seed, since=SINCE, **kw), plant.root))


@pytest.mark.parametrize("seed", SEEDS)
def test_every_rule_change_is_in_for_30_seeds(plant, seed):
    d = draw(plant, seed)
    got = {note_of(i): why(i) for i in entries(d)}
    for n in RULE:
        assert n in got, f"rule change {n!r} missing at seed {seed}"
        assert got[n] == {"always-rule-change"}, got[n]


@pytest.mark.parametrize("seed", SEEDS)
def test_the_other_calls_are_drawn_at_the_stated_rate(plant, seed):
    d = draw(plant, seed)
    sampled = [note_of(i) for i in entries(d) if why(i) == {"sampled"}]
    assert len(sampled) == ceil_exact(0.2, 8) == 2, sampled
    assert set(sampled) <= CALLS and len(set(sampled)) == 2


@pytest.mark.parametrize("seed", SEEDS)
def test_entries_that_are_not_calls_by_the_ace_and_calls_outside_the_window_never_appear(
    plant, seed
):
    d = draw(plant, seed)
    notes = {note_of(i) for i in entries(d)}
    assert notes <= RULE | CALLS, f"unexpected: {notes - (RULE | CALLS)}"
    assert len(d["items"]) == 3 + 2


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_each_item_carries_its_not_escalated_because(plant, seed):
    d = draw(plant, seed)
    for i in entries(d):
        n = note_of(i)
        got = i.get("not_escalated_because") or i["entry"].get("not_escalated_because")
        assert got == f"nb:{n}", f"{n}: {got!r}"


def test_the_rate_is_the_one_in_the_limits_file(plant):
    for rate, want in ((0.5, 4), (1, 8), (0.01, 1)):
        d = draw(plant, 1, limits=plant.limits_file(ace=rate))
        sampled = [i for i in entries(d) if why(i) == {"sampled"}]
        assert len(sampled) == want, (
            f"rate {rate}: drew {len(sampled)}, expected {want}"
        )
        assert {note_of(i) for i in entries(d)} >= RULE


def test_rule_changes_are_in_even_at_rate_zero(plant):
    d = draw(plant, 1, limits=plant.limits_file(ace=0))
    assert {note_of(i) for i in entries(d)} >= RULE


def test_at_least_one_call_is_drawn_when_any_exist(tmp_path):
    r = Reg("2026-12-15")
    r.add("call:only-1", "call", "call")
    r.add("call:only-2", "call", "call")
    p = make_plant(tmp_path / "p", reg=r, worklog=[])
    for seed in (1, 2, 3):
        d = doc(sample(ace_args(p, seed=seed, since=SINCE), p.root))
        assert len(entries(d)) == 1 and why(entries(d)[0]) == {"sampled"}


@pytest.mark.parametrize(
    "evidence, note",
    [
        (["ops/limits.yaml"], "x"),
        (["org/gates.yaml"], "x"),
        (["org/records.yaml"], "x"),
        (["org/signals.yaml"], "x"),
        (["org/schemas/register.schema.yaml"], "x"),
        (["org/schemas/_defs.schema.yaml"], "x"),
        (["ops/limits.yaml@1a2b3c4"], "x"),
        (["something", "ops/limits.yaml"], "x"),
        (["something"], "edited org/lifecycle.yaml to add a state"),
        ([], "retuned ops/limits.yaml: the sample rate"),
    ],
)
def test_a_call_naming_a_rule_path_is_a_rule_change(tmp_path, evidence, note):
    r = Reg("2026-12-15")
    r.add(note, "rule", "call", evidence=evidence)
    p = make_plant(tmp_path / "p", reg=r, worklog=[])
    d = doc(
        sample(ace_args(p, seed=1, since=SINCE, limits=p.limits_file(ace=0)), p.root)
    )
    assert [why(i) for i in entries(d)] == [{"always-rule-change"}], (
        evidence,
        note,
        d["items"],
    )


@pytest.mark.parametrize(
    "evidence, note",
    [
        (["org/ORG.md"], "x"),
        (["org/PROTOCOL.md", "docs/design/capability-map.yaml"], "x"),
        (["ops/work-packages/S0/WP2b-scope-of-work.md"], "x"),
        (["ops/logs/register.jsonl"], "a call about the register"),
        ([], "no path at all"),
    ],
)
def test_a_call_naming_no_rule_path_is_not_a_rule_change(tmp_path, evidence, note):
    r = Reg("2026-12-15")
    r.add(note, "call", "call", evidence=evidence)
    p = make_plant(tmp_path / "p", reg=r, worklog=[])
    d = doc(
        sample(ace_args(p, seed=1, since=SINCE, limits=p.limits_file(ace=0)), p.root)
    )
    assert all("always-rule-change" not in why(i) for i in d["items"]), d["items"]


def test_an_empty_window_gives_an_empty_sample_and_exit_0(plant):
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    res = sample(ace_args(plant, seed=1, since=now), plant.root)
    assert res.code == 0, res.text
    assert doc(res)["items"] == []


def test_an_empty_register_gives_an_empty_sample_and_exit_0(tmp_path):
    p = make_plant(tmp_path / "p", reg=Reg(), worklog=[])
    assert doc(sample(ace_args(p, seed=1, since=SINCE), p.root))["items"] == []


def test_a_wider_window_takes_in_the_calls_before_it(plant):
    d = doc(
        sample(
            ace_args(
                plant,
                seed=1,
                since="2026-11-01T00:00:00Z",
                limits=plant.limits_file(ace=1),
            ),
            plant.root,
        )
    )
    notes = {note_of(i) for i in entries(d)}
    assert {"old:rc", "old:call"} <= notes
    assert not {n for n in notes if n.startswith("notcall")}


def _relative_register(tmp_path):
    now = datetime.now(UTC)
    r = Reg()

    def at(days):
        return (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")

    r.add("recent:rc", "rule", "call", evidence=["ops/limits.yaml"], ts=at(1))
    r.add("recent:call", "call", "call", ts=at(2))
    r.add("week:call", "call", "call", ts=at(6))
    r.add("older:rc", "rule", "call", evidence=["ops/limits.yaml"], ts=at(8))
    r.add("older:call", "call", "call", ts=at(20))
    return make_plant(tmp_path / "rel", reg=r, worklog=[])


def test_the_default_window_is_the_last_seven_days(tmp_path):
    p = _relative_register(tmp_path)
    d = doc(sample(ace_args(p, seed=1, limits=p.limits_file(ace=1)), p.root))
    assert {note_of(i) for i in entries(d)} == {"recent:rc", "recent:call", "week:call"}


def test_days_chooses_the_window(tmp_path):
    p = _relative_register(tmp_path)
    lim = p.limits_file(ace=1)
    d = doc(sample(ace_args(p, seed=1, days=3, limits=lim), p.root))
    assert {note_of(i) for i in entries(d)} == {"recent:rc", "recent:call"}
    d = doc(sample(ace_args(p, seed=1, days=30, limits=lim), p.root))
    assert {note_of(i) for i in entries(d)} == {
        "recent:rc",
        "recent:call",
        "week:call",
        "older:rc",
        "older:call",
    }
