"""S0/WP2b-R5: the rates come from the limits file at each call, a bad value is exit 2 naming its key, none is built in."""

import pytest
from wp2bhelpers import (
    CONTRACT,
    OTHER,
    PENDING_SAMPLE,
    SAMPLE_PY,
    SCOPE,
    ace_args,
    auditors_args,
    ceil_exact,
    doc,
    fractional_literals,
    make_plant,
    need,
    run_module,
    sample,
    sampled_by_class,
    units,
)

pytestmark = PENDING_SAMPLE

KEYS = ("register_sample_rate", "merged_unit_sample_rate")


@pytest.fixture(scope="module")
def plant(tmp_path_factory):
    return make_plant(tmp_path_factory.mktemp("plant"))


def test_the_fixture_limits_values_are_the_ones_used_and_a_change_changes_the_draw(
    plant,
):
    small = doc(sample(auditors_args(plant, seed=1), plant.root))
    big = doc(
        sample(
            auditors_args(
                plant, seed=1, limits=plant.limits_file(register=0.6, unit=0.5)
            ),
            plant.root,
        )
    )
    cls = lambda d: {c: len(v) for c, v in sampled_by_class(d, plant.reg.truth).items()}
    assert cls(small) == {CONTRACT: 3, SCOPE: 3, OTHER: 4}
    assert (
        cls(big)
        == {
            CONTRACT: ceil_exact(0.6, 7),
            SCOPE: ceil_exact(0.6, 9),
            OTHER: ceil_exact(0.6, 11),
        }
        == {CONTRACT: 5, SCOPE: 6, OTHER: 7}
    )
    assert (len(units(small)), len(units(big))) == (2, 3)
    assert "0.6" in str(big["rates"]) and "0.5" in str(big["rates"])


def test_the_two_rates_are_read_independently(plant):
    d = doc(
        sample(
            auditors_args(plant, seed=1, limits=plant.limits_file(register=1, unit=0)),
            plant.root,
        )
    )
    assert units(d) == []
    assert len(sampled_by_class(d, plant.reg.truth)[OTHER]) == 11
    d = doc(
        sample(
            auditors_args(plant, seed=1, limits=plant.limits_file(register=0, unit=1)),
            plant.root,
        )
    )
    assert sampled_by_class(d, plant.reg.truth) == {}
    assert len(units(d)) == 6


def test_rates_are_read_at_each_call_not_remembered(tmp_path):
    p = make_plant(tmp_path / "p")
    lim = p.root / "retuned.yaml"
    lim.write_text(p.limits.read_text(encoding="utf-8"), encoding="utf-8")
    one = doc(run_module(SAMPLE_PY, auditors_args(p, seed=2, limits=lim), p.root))
    lim.write_text(
        p.limits.read_text(encoding="utf-8").replace("0.3", "0.9"), encoding="utf-8"
    )
    two = doc(run_module(SAMPLE_PY, auditors_args(p, seed=2, limits=lim), p.root))
    assert len(two["items"]) > len(one["items"])


def test_rates_from_points_the_same_read_at_a_file(plant):
    lim = plant.limits_file(register=0.6, unit=0.5)
    via_limits = sample(auditors_args(plant, seed=4, limits=lim), plant.root)
    args = list(auditors_args(plant, seed=4))
    i = args.index("--limits")
    args[i : i + 2] = ["--rates-from", str(lim)]
    via_rates = sample(args, plant.root)
    assert doc(via_rates)["items"], "it drew a sample"
    assert via_rates.out == via_limits.out, "--rates-from is the same read as --limits"


BAD = {
    "a missing key": None,
    "a string": '"0.5"',
    "a boolean": "true",
    "null": "null",
    "above one": "1.5",
    "below zero": "-0.1",
    "not a number": ".nan",
    "infinity": ".inf",
    "a list": "[0.2]",
    "a mapping": "{a: 1}",
}


@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize("what", sorted(BAD))
def test_a_bad_auditors_rate_is_exit_2_naming_the_key(plant, key, what):
    lim = plant.limits_file(
        name=f"bad-{KEYS.index(key)}-{what.replace(chr(32), chr(95))}.yaml",
        **{
            {"register_sample_rate": "register", "merged_unit_sample_rate": "unit"}[
                key
            ]: BAD[what]
        },
    )
    res = sample(auditors_args(plant, seed=1, limits=lim), plant.root)
    assert res.code == 2, f"{key} as {what}: exit {res.code}, expected 2\n{res.text}"
    assert key in res.err, f"the error names the key {key}:\n{res.err!r}"
    other = next(k for k in KEYS if k != key)
    assert other not in res.err, "and only the bad one"
    assert res.out.strip() == "", "no sample is printed on error"


@pytest.mark.parametrize("what", sorted(BAD))
def test_a_bad_ace_call_rate_is_exit_2_naming_the_key(plant, what):
    lim = plant.limits_file(
        name=f"bad-ace-{what.replace(' ', '_')}.yaml", ace=BAD[what]
    )
    res = sample(
        ace_args(plant, seed=1, since="2026-12-10T00:00:00Z", limits=lim), plant.root
    )
    assert res.code == 2, f"ace_call_sample_rate as {what}: exit {res.code}\n{res.text}"
    assert "ace_call_sample_rate" in res.err, res.err
    assert res.out.strip() == ""


@pytest.mark.parametrize("rate", ["0", "1", "0.0", "1.0", "0.5"])
def test_the_bounds_zero_and_one_are_valid_rates(plant, rate):
    lim = plant.limits_file(name=f"ok-{rate}.yaml", register=rate, unit=rate, ace=rate)
    assert doc(sample(auditors_args(plant, seed=1, limits=lim), plant.root))["items"]
    ace = sample(
        ace_args(plant, seed=1, since="2026-12-10T00:00:00Z", limits=lim), plant.root
    )
    assert doc(ace)["items"], "the planted window holds a rule change, always in"


def test_a_missing_audit_section_is_exit_2_naming_a_key(plant):
    lim = plant.root / "no-audit.yaml"
    lim.write_text("concurrency:\n  agents_per_subsystem: 4\n", encoding="utf-8")
    res = sample(auditors_args(plant, seed=1, limits=lim), plant.root)
    assert res.code == 2, res.text
    assert "register_sample_rate" in res.err


@pytest.mark.parametrize("body", ["", "- a\n- b\n", "audit: [0.2]\n", "{unclosed"])
def test_an_unreadable_limits_file_is_exit_2(plant, body):
    lim = plant.root / f"unreadable-{abs(hash(body))}.yaml"
    lim.write_text(body, encoding="utf-8")
    res = sample(auditors_args(plant, seed=1, limits=lim), plant.root)
    assert res.code == 2, f"{body!r}: exit {res.code}\n{res.text}"
    assert res.err.strip()


def test_no_limits_file_is_exit_2(plant):
    res = sample(
        auditors_args(plant, seed=1, limits=plant.root / "absent.yaml"), plant.root
    )
    assert res.code == 2, res.text


def test_no_rate_is_built_into_the_sampler():
    """A grep of the module: no fractional numeric literal stands anywhere in it (0 and 1 themselves are bounds)."""
    need(SAMPLE_PY)
    found = fractional_literals(SAMPLE_PY.read_text(encoding="utf-8"))
    assert not found, (
        f"a fractional literal stands in the sampler (a built-in rate?): {found}"
    )
