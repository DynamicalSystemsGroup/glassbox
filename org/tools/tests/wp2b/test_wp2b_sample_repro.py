"""S0/WP2b-R6: sampling is deterministic given its inputs and its seed, independent of line order, and re-drawable."""

import json
import random

import pytest
from wp2bhelpers import (
    PENDING_SAMPLE,
    SAMPLE_PY,
    ace_args,
    auditors_args,
    doc,
    entries,
    make_plant,
    note_of,
    run_module,
    sample,
    stripped,
    unit_of,
    units,
    why,
)

pytestmark = PENDING_SAMPLE


@pytest.fixture(scope="module")
def plant(tmp_path_factory):
    return make_plant(tmp_path_factory.mktemp("plant"))


def fresh(plant, args):
    """A run that bypasses the per-process cache, so two runs really are two runs."""
    return run_module(SAMPLE_PY, args, plant.root)


def test_two_runs_with_the_same_inputs_and_seed_are_byte_identical(plant):
    args = auditors_args(plant, seed=11)
    a, b = fresh(plant, args), fresh(plant, args)
    assert a.code == b.code == 0, a.text + b.text
    assert a.out == b.out
    assert a.out.strip(), "and it is not empty"


def test_the_same_holds_for_the_chief_engineers_sample(plant):
    args = ace_args(plant, seed=11, since="2026-12-01T00:00:00Z")
    a, b = fresh(plant, args), fresh(plant, args)
    assert doc(a)["items"], "the window holds the plant's rule change"
    assert a.out == b.out


def test_the_output_does_not_depend_on_the_order_of_lines_in_the_files(plant, tmp_path):
    base = doc(fresh(plant, auditors_args(plant, seed=5)))
    reg = plant.register.read_text(encoding="utf-8").splitlines()
    wl = plant.worklog.read_text(encoding="utf-8").splitlines()
    for shuffle_seed in (1, 2, 3):
        rnd = random.Random(shuffle_seed)
        r2, w2 = reg[:], wl[:]
        rnd.shuffle(r2)
        rnd.shuffle(w2)
        assert r2 != reg
        rp, wp = (
            tmp_path / f"r{shuffle_seed}.jsonl",
            tmp_path / f"w{shuffle_seed}.jsonl",
        )
        rp.write_text("\n".join(r2) + "\n", encoding="utf-8")
        wp.write_text("\n".join(w2) + "\n", encoding="utf-8")
        got = fresh(plant, auditors_args(plant, seed=5, register=rp, worklog=wp))
        assert got.code == 0, got.text
        assert stripped(got.out) == stripped(json.dumps(base)), (
            f"shuffle {shuffle_seed}: the draw changed with the order of lines"
        )


def test_the_chief_engineers_draw_does_not_depend_on_line_order(plant, tmp_path):
    since = "2026-12-01T00:00:00Z"
    base = fresh(plant, ace_args(plant, seed=5, since=since))
    reg = plant.register.read_text(encoding="utf-8").splitlines()
    random.Random(9).shuffle(reg)
    rp = tmp_path / "r.jsonl"
    rp.write_text("\n".join(reg) + "\n", encoding="utf-8")
    got = fresh(plant, ace_args(plant, seed=5, since=since, register=rp))
    assert base.code == got.code == 0, base.text + got.text
    assert stripped(got.out) == stripped(base.out)


def test_different_seeds_give_different_draws_over_a_large_enough_population(tmp_path):
    from wp2bhelpers import CONTRACT, OTHER, SCOPE, Reg

    r = Reg()
    for i in range(60):
        r.add(f"contract:{i:02d}", CONTRACT, "contract-decided", reviewers=[])
        r.add(f"scope:{i:02d}", SCOPE, "approved", reviewers=[])
        r.add(f"other:{i:02d}", OTHER, "dropped", reviewers=[])
    p = make_plant(tmp_path / "big", reg=r, worklog=[])
    sets = set()
    for s in range(1, 21):
        d = doc(sample(auditors_args(p, seed=s), p.root))
        sets.add(frozenset(note_of(i) for i in entries(d)))
    assert len(sets) > 1, "seeds 1 to 20 all drew the same sample"
    assert len(sets) >= 15, f"only {len(sets)} distinct draws from 20 seeds"


def test_different_seeds_give_different_draws_on_the_planted_register(plant):
    sets = set()
    for s in range(1, 21):
        d = doc(sample(auditors_args(plant, seed=s), plant.root))
        sets.add(
            (
                frozenset(note_of(i) for i in entries(d) if why(i) == {"sampled"}),
                frozenset(unit_of(i) for i in units(d)),
            )
        )
    assert len(sets) > 1


def test_the_seed_is_part_of_the_draw_not_only_of_the_label(plant):
    a = doc(fresh(plant, auditors_args(plant, seed=1)))
    b = doc(fresh(plant, auditors_args(plant, seed=2)))
    assert a["seed"] == 1 and b["seed"] == 2
    assert stripped(json.dumps(a)) != stripped(json.dumps(b))


def test_without_a_seed_one_is_drawn_printed_and_reproduces_the_draw(plant):
    first = fresh(plant, auditors_args(plant, seed=None))
    d = doc(first)
    assert "seed" in d and d["seed"] is not None, "the drawn seed is printed"
    again = fresh(plant, auditors_args(plant, seed=d["seed"]))
    assert again.code == 0, again.text
    assert again.out == first.out, "the printed seed reproduces the draw byte for byte"


def test_without_a_seed_each_run_draws_its_own(plant):
    seeds = {
        doc(fresh(plant, auditors_args(plant, seed=None)))["seed"] for _ in range(4)
    }
    assert len(seeds) > 1, "the system, not a constant, supplies the seed"


def test_the_chief_engineers_sample_without_a_seed_prints_one_that_reproduces_it(plant):
    since = "2026-12-01T00:00:00Z"
    first = fresh(plant, ace_args(plant, seed=None, since=since))
    d = doc(first)
    again = fresh(plant, ace_args(plant, seed=d["seed"], since=since))
    assert again.out == first.out


def test_the_draw_depends_on_the_day_as_well_as_the_seed(tmp_path):
    """The stream is seeded with the day, so the same seed on two different days is not the same shuffle of names."""
    from wp2bhelpers import CONTRACT, Reg

    out = []
    for day in ("2026-12-20", "2026-12-18"):
        r = Reg(day)
        for i in range(40):
            r.add(f"contract:{i:02d}", CONTRACT, "contract-decided", reviewers=[])
        p = make_plant(tmp_path / day, reg=r, worklog=[])
        d = doc(fresh(p, auditors_args(p, seed=3, day=day)))
        out.append([note_of(i) for i in entries(d)])
    assert out[0] != out[1]
