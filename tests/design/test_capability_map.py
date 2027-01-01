"""The capability map's tests (S0/WP4a-R2 and R3; org/SCOPES.md section 2, rules 1 and 3).

Each check is a function over loaded data that returns findings, each beginning with a named id. Every check is run on
a clean fixture (no findings) and on a planted fixture (the named finding), so none of them is a test that cannot fail.
The real map, docs/design/capability-map.yaml, is written by S0/WP4a-U3; until then its tests are red.
"""

from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "org" / "schemas"
FIXTURES = Path(__file__).parent / "fixtures" / "capability_map"
REAL_MAP = ROOT / "docs" / "design" / "capability-map.yaml"
SUBSYSTEMS = {f"S{n}" for n in range(11)}
DEFAULT_PHASE = 2  # the phase a contract is first needed when a cell names none (R8)


def _load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _fixture(name: str):
    return _load(FIXTURES / name)


def _validator() -> Draft202012Validator:
    resources = [
        (p.name, Resource.from_contents(_load(p), default_specification=DRAFT202012))
        for p in sorted(SCHEMAS.glob("*.yaml"))
    ]
    return Draft202012Validator(
        _load(SCHEMAS / "capability-map.schema.yaml"),
        registry=Registry().with_resources(resources),
    )


def schema_findings(entries) -> list[str]:
    return [
        f"schema: {'/'.join(str(p) for p in e.absolute_path)}: {e.message}"
        for e in _validator().iter_errors(entries)
    ]


def owner_findings(entries, merged_away=frozenset()) -> list[str]:
    """Rule 1: one owner per capability; the owner is one of S0 to S10 and not a subsystem the decomposition merged."""
    found, seen = [], {}
    for e in entries:
        cap, owner = e["capability"], e["owner"]
        if owner not in SUBSYSTEMS:
            found.append(
                f"unknown-owner: {cap!r} is owned by {owner}, which is not S0 to S10"
            )
        if owner in merged_away:
            found.append(
                f"merged-away-owner: {cap!r} is owned by {owner}, which the decomposition merged away"
            )
        if cap in seen:
            how = "two owners" if seen[cap] != owner else "twice"
            found.append(
                f"capability-listed-twice: {cap!r} is listed {how} ({seen[cap]}, {owner})"
            )
        seen.setdefault(cap, owner)
    return found


def build_unit_findings(entries) -> list[str]:
    """R3: each build unit (kind, name) appears under exactly one owner across the whole map."""
    found, owners = [], {}
    for e in entries:
        for unit in e.get("build_units", []):
            key = (unit["kind"], unit["name"])
            owners.setdefault(key, set()).add(e["owner"])
    for (kind, name), who in sorted(owners.items()):
        if len(who) > 1:
            found.append(
                f"build-unit-two-owners: {kind} {name} is under {', '.join(sorted(who))}"
            )
    return found


def mutual_consumption_findings(cells) -> list[str]:
    """Rule 3: within one phase, if A consumes B's contract, B never consumes A's."""
    needed = {
        (c["provider"], c["consumer"], c.get("phase", DEFAULT_PHASE))
        for c in cells
        if c.get("contract", "none") != "none"
    }
    return [
        f"mutual-consumption: {a} and {b} consume each other's contract in phase {phase}"
        for (a, b, phase) in sorted(needed)
        if a < b and (b, a, phase) in needed
    ]


# --- the unevaluatedProperties assumption (the manifest schema of S0/WP4a-R9 relies on it) ------------------------


def test_unevaluated_properties_closes_an_object_through_allof():
    """Draft 2020-12 `unevaluatedProperties: false` sees properties named inside `allOf`, and refuses the rest."""
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "allOf": [{"properties": {"a": {"type": "string"}}}],
        "properties": {"b": {"type": "string"}},
        "unevaluatedProperties": False,
    }
    v = Draft202012Validator(schema)
    assert not list(v.iter_errors({"a": "x", "b": "y"}))
    assert [e.message for e in v.iter_errors({"a": "x", "c": "z"})] != []


# --- the schema (R3: build_units optional, no other new property) ---------------------------------------------------


def test_schema_is_a_valid_draft_2020_12_schema():
    Draft202012Validator.check_schema(_load(SCHEMAS / "capability-map.schema.yaml"))


@pytest.mark.parametrize("name", ["good.yaml", "build_units_ok.yaml"])
def test_schema_accepts(name):
    assert schema_findings(_fixture(name)) == []


def test_build_units_is_optional_for_a_capability_no_code_implements():
    entries = _fixture("build_units_ok.yaml")
    assert "build_units" not in entries[-1]
    assert schema_findings(entries) == []


@pytest.mark.parametrize(
    "name, fragment",
    [
        ("unit_bad_kind.yaml", "haskell"),
        ("unit_extra_property.yaml", "version"),
        ("capability_extra_property.yaml", "phase"),
        ("unknown_owner.yaml", "S11"),
    ],
)
def test_schema_refuses_planted(name, fragment):
    found = schema_findings(_fixture(name))
    assert found, f"{name} was accepted by the schema"
    assert any(fragment in f for f in found), found


# --- rule 1: one owner per capability --------------------------------------------------------------------------------


def test_owner_checks_are_clean_on_a_good_map():
    assert owner_findings(_fixture("good.yaml")) == []


@pytest.mark.parametrize(
    "name, merged, finding_id",
    [
        ("two_owners.yaml", frozenset(), "capability-listed-twice"),
        ("listed_twice.yaml", frozenset(), "capability-listed-twice"),
        ("unknown_owner.yaml", frozenset(), "unknown-owner"),
        ("merged_away_owner.yaml", frozenset({"S5"}), "merged-away-owner"),
    ],
)
def test_owner_check_flags_planted(name, merged, finding_id):
    found = owner_findings(_fixture(name), merged)
    assert [f for f in found if f.startswith(finding_id + ":")], found


# --- R3: one owner per build unit ------------------------------------------------------------------------------------


def test_build_unit_check_is_clean_on_a_good_map():
    assert build_unit_findings(_fixture("build_units_ok.yaml")) == []


def test_build_unit_check_flags_one_package_under_two_owners():
    found = build_unit_findings(_fixture("unit_two_owners.yaml"))
    assert [f for f in found if f.startswith("build-unit-two-owners:")], found


def test_a_kind_and_name_pair_is_one_unit_so_the_same_name_in_two_kinds_is_not_a_clash():
    entries = [
        {
            "capability": "a",
            "owner": "S2",
            "build_units": [{"kind": "lean", "name": "x"}],
        },
        {
            "capability": "b",
            "owner": "S3",
            "build_units": [{"kind": "rust", "name": "x"}],
        },
    ]
    assert build_unit_findings(entries) == []


# --- rule 3: dependencies point one way within a phase ---------------------------------------------------------------


def test_mutual_check_is_clean_when_one_side_consumes_nothing():
    assert mutual_consumption_findings(_fixture("one_way.yaml")) == []


def test_mutual_pair_in_one_phase_is_flagged():
    found = mutual_consumption_findings(_fixture("mutual_same_phase.yaml"))
    assert [f for f in found if f.startswith("mutual-consumption:")], found


def test_mutual_pair_with_no_phase_field_counts_as_phase_2():
    cells = _fixture("mutual_default_phase.yaml")
    assert "phase" not in cells[0]
    found = mutual_consumption_findings(cells)
    assert [f for f in found if "phase 2" in f], found


def test_mutual_pair_in_two_different_phases_is_not_flagged():
    assert mutual_consumption_findings(_fixture("mutual_two_phases.yaml")) == []


# --- the real map (written by S0/WP4a-U3) ----------------------------------------------------------------------------


@pytest.fixture(scope="module")
def real_map():
    assert REAL_MAP.is_file(), (
        "docs/design/capability-map.yaml does not exist yet (S0/WP4a-U3 writes it)"
    )
    return _load(REAL_MAP)


def test_real_map_matches_the_schema(real_map):
    assert schema_findings(real_map) == []


def test_real_map_has_one_owner_per_capability(real_map):
    assert owner_findings(real_map) == []


def test_real_map_has_one_owner_per_build_unit(real_map):
    assert build_unit_findings(real_map) == []


def test_real_map_every_subsystem_s1_to_s10_owns_a_capability(real_map):
    owners = {e["owner"] for e in real_map}
    assert {f"S{n}" for n in range(1, 11)} - owners == set()
