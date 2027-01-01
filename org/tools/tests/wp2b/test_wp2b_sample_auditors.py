"""S0/WP2b-R4: `sample auditors` draws the register auditors' sample for a UTC day, from a planted register and worklog.

Plant (wp2bhelpers.planted_register): of DAY's entries 8 are trust-touching (one of them also a PM self-approval), 3 more
are PM self-approvals, and the rest fall in classes of 7 contract, 9 scope and 11 other; 6 units were merged. At the
planted rates (0.3 and 0.25) a draw is 3 + 3 + 4 entries and 2 units, always plus the 11 always-in entries.
"""

import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from wp2bhelpers import (
    AUDITOR,
    BOTH,
    CONTRACT,
    DAY,
    MERGED_UNITS,
    OTHER,
    OTHERDAY,
    PENDING_SAMPLE,
    SCOPE,
    SEEDS,
    SELFAPP,
    TRUST,
    Reg,
    auditors_args,
    by_reason,
    ceil_exact,
    doc,
    entries,
    make_plant,
    note_of,
    sample,
    sampled_by_class,
    unit_of,
    units,
    why,
)

pytestmark = PENDING_SAMPLE

ALWAYS = {"always-trust", "always-self-approval"}


@pytest.fixture(scope="module")
def plant(tmp_path_factory):
    return make_plant(tmp_path_factory.mktemp("plant"))


def draw(plant, seed, **kw):
    return doc(sample(auditors_args(plant, seed=seed, **kw), plant.root))


@pytest.mark.parametrize("seed", SEEDS)
def test_every_trust_entry_and_every_pm_self_approval_is_in(plant, seed):
    d = draw(plant, seed)
    t = plant.reg.truth
    in_trust = {n for n, c in t.items() if c in (TRUST, BOTH)}
    in_self = {n for n, c in t.items() if c in (SELFAPP, BOTH)}
    assert by_reason(d, "always-trust") == sorted(in_trust)
    assert by_reason(d, "always-self-approval") == sorted(in_self)


@pytest.mark.parametrize("seed", SEEDS)
def test_an_entry_both_trust_and_self_approval_is_listed_once_with_both_reasons(
    plant, seed
):
    d = draw(plant, seed)
    both = [i for i in entries(d) if note_of(i) == "selfapp+trust:boundary"]
    assert len(both) == 1, f"listed {len(both)} times"
    assert why(both[0]) >= ALWAYS


@pytest.mark.parametrize("seed", SEEDS)
def test_the_draw_from_each_class_is_ceil_of_rate_times_its_size(plant, seed):
    d = draw(plant, seed)
    got = {c: len(v) for c, v in sampled_by_class(d, plant.reg.truth).items()}
    want = {
        CONTRACT: ceil_exact(0.3, 7),
        SCOPE: ceil_exact(0.3, 9),
        OTHER: ceil_exact(0.3, 11),
    }
    assert got == want, f"drawn per class {got}, expected {want}"
    assert set(got) == {CONTRACT, SCOPE, OTHER}, (
        "only those three classes are drawn from"
    )


@pytest.mark.parametrize("seed", SEEDS)
def test_the_units_drawn_are_ceil_of_rate_times_units_merged_that_day(plant, seed):
    d = draw(plant, seed)
    got = [unit_of(i) for i in units(d)]
    assert len(got) == ceil_exact(0.25, len(MERGED_UNITS)) == 2, got
    assert len(set(got)) == len(got), "without replacement"
    assert set(got) <= set(MERGED_UNITS), got
    for i in units(d):
        assert why(i) == {"merged-unit"}


@pytest.mark.parametrize("seed", SEEDS)
def test_entries_of_auditors_and_of_other_days_never_appear(plant, seed):
    d = draw(plant, seed)
    bad = plant.reg.notes(AUDITOR, OTHERDAY)
    assert not ({note_of(i) for i in entries(d)} & bad)
    assert not (
        {unit_of(i) for i in units(d)}
        & {"S3/WP2-U1", "S3/WP2-U2", "S3/WP3-U1", "S3/WP3-U2"}
    ), (
        "units merged on other days, unit-less merges and other events are not merged units"
    )


@pytest.mark.parametrize("seed", SEEDS)
def test_no_item_is_drawn_twice_and_every_item_says_why(plant, seed):
    d = draw(plant, seed)
    notes = [note_of(i) for i in entries(d)]
    assert len(notes) == len(set(notes)), "an entry is listed once"
    allowed = {"always-trust", "always-self-approval", "sampled", "merged-unit"}
    for i in d["items"]:
        assert why(i) <= allowed, why(i)
    for i in entries(d):
        if "sampled" in why(i):
            assert why(i) == {"sampled"}, "an always-in entry is never also sampled"
    assert len(d["items"]) == 8 + 3 + 10 + 2


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_rate_zero_draws_no_sampled_item_and_still_every_always_item(plant, seed):
    lim = plant.limits_file(register=0, unit=0)
    d = draw(plant, seed, limits=lim)
    t = plant.reg.truth
    want = {n for n, c in t.items() if c in (TRUST, SELFAPP, BOTH)}
    assert {note_of(i) for i in entries(d)} == want
    assert units(d) == []
    assert all(why(i) <= ALWAYS for i in d["items"])


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_rate_one_draws_everything_of_the_day(plant, seed):
    lim = plant.limits_file(register=1, unit=1)
    d = draw(plant, seed, limits=lim)
    t = plant.reg.truth
    day_notes = {n for n, c in t.items() if c not in (AUDITOR, OTHERDAY)}
    assert {note_of(i) for i in entries(d)} == day_notes
    assert len(entries(d)) == 38
    assert sorted(unit_of(i) for i in units(d)) == sorted(MERGED_UNITS)
    for i in entries(d):
        if t[note_of(i)] in (CONTRACT, SCOPE, OTHER):
            assert why(i) == {"sampled"}


def test_the_document_states_seed_day_rates_and_population(plant):
    d = draw(plant, 7)
    assert d["seed"] == 7
    assert d["day"] == DAY
    rates = str(d["rates"])
    assert "0.3" in rates and "0.25" in rates, f"the rates as read: {d['rates']}"
    pop = d["population"]
    assert (pop["contract"], pop["scope"], pop["other"]) == (7, 9, 11), pop


def test_register_items_carry_their_line_number_and_entry(plant):
    d = draw(plant, 3)
    lines = plant.register.read_text(encoding="utf-8").splitlines()
    import json

    for i in entries(d):
        assert isinstance(i["line"], int)
        assert json.loads(lines[i["line"] - 1]) == i["entry"], (
            "`line` is the entry's 1-based line in the file"
        )


def test_the_default_day_is_today_utc(tmp_path):
    now = datetime.now(UTC)
    today, yest = (
        now.strftime("%Y-%m-%d"),
        (now - timedelta(days=1)).strftime("%Y-%m-%d"),
    )
    r = Reg(today)
    r.add(
        "today:trust",
        TRUST,
        "approved",
        reviewers=["trust-reviewer"],
        ts=f"{today}T00:00:00Z",
    )
    r.add(
        "yesterday:trust",
        OTHERDAY,
        "approved",
        reviewers=["trust-reviewer"],
        ts=f"{yest}T12:00:00Z",
    )
    p = make_plant(tmp_path / "p", reg=r, worklog=[])
    d = doc(sample(auditors_args(p, seed=1, day=None), p.root))
    assert d["day"] == today
    assert [note_of(i) for i in entries(d)] == ["today:trust"]


def test_an_empty_day_gives_an_empty_sample_and_exit_0(tmp_path):
    p = make_plant(tmp_path / "p", reg=Reg(), worklog=[])
    d = doc(sample(auditors_args(p, seed=1), p.root))
    assert d["items"] == []


def test_sample_reads_only_and_writes_nothing(plant):
    def snap():
        return {
            str(f.relative_to(plant.root)): (
                hashlib.sha256(f.read_bytes()).hexdigest(),
                f.stat().st_mtime_ns,
            )
            for f in sorted(plant.root.rglob("*"))
            if f.is_file()
        }

    before = snap()
    res = sample(auditors_args(plant, seed=99), plant.root)
    assert doc(res)["items"], "it drew a sample"
    assert snap() == before, "the sampler wrote or changed a file"
