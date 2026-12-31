"""Lettered package, unit, goal and delivery-record ids (S0/WP2a R5, the core's part): schemas and the path rule."""

import pytest
from conftest import jl, put, run_check
from recordslib.schemas import SchemaRegistry

VALID = {
    "package": ["S0/WP1a", "S3/WP2", "S10/WP15"],
    "unit": ["S0/WP1a-U1", "S3/WP2-U4"],
    "scope_id": ["S0/WP1a-G1", "S0/WP2a-R14", "S0-G1"],
}
MALFORMED = {
    "package": ["S0/WP1A", "S0/WP-1a", "S11/WP1a"],
    "unit": ["S0/WP1a-U", "S0/WP1a-X1", "S11/WP1a-U1", "S0/WP1A-U1"],
    "scope_id": ["S0/WP1A-G1", "S0/WP-1a-G1", "S0/WP1a-X1", "S11/WP1a-G1"],
}


@pytest.fixture
def registry(tree):
    return SchemaRegistry(tree / "org" / "schemas")


@pytest.mark.parametrize(
    ("name", "value"), [(n, v) for n, vs in VALID.items() for v in vs]
)
def test_valid_ids_accepted(registry, name, value):
    assert list(registry.validate_def(name, value)) == []


@pytest.mark.parametrize(
    ("name", "value"), [(n, v) for n, vs in MALFORMED.items() for v in vs]
)
def test_malformed_ids_refused(registry, name, value):
    assert list(registry.validate_def(name, value))


def test_ref_resolves_across_schema_files(registry):
    """worklog.schema.yaml refers to _defs.schema.yaml#/$defs/...: a malformed package is caught through the ref."""
    line = {
        "ts": "2027-01-04T15:12:00Z",
        "subsystem": "S0",
        "package": "S0/WP1A",
        "unit": "",
        "type": "T8",
        "event": "proposed",
        "est": None,
        "realized": None,
        "actor": "ACE",
        "note": "",
    }
    assert list(registry.validate("worklog.schema.yaml", line))
    line["package"] = "S0/WP1a"
    assert list(registry.validate("worklog.schema.yaml", line)) == []


@pytest.mark.parametrize("name", ["S0/WP1a", "S0/WP1b", "S0/WP15", "S0/WP2b"])
def test_delivery_record_path_valid(tree, name):
    put(tree, f"ops/records/{name}.yaml", "x: 1\n")
    _code, lines = run_check(tree)
    # a known record (schema findings possible, an unknown path never)
    assert not any(l.startswith("record-unknown") for l in lines)


@pytest.mark.parametrize(
    "path",
    [
        "ops/records/S0/WP1A.yaml",
        "ops/records/S0/WP-1a.yaml",
        "ops/records/S11/WP1a.yaml",
    ],
)
def test_delivery_record_path_malformed(tree, path):
    put(tree, path, "x: 1\n")
    code, lines = run_check(tree)
    assert code == 1
    assert any(l.startswith(f"record-unknown {path}") for l in lines)


def test_lettered_scope_file_name(tree):
    put(tree, "ops/work-packages/S0/WP1A-scope-of-work.md", "x")
    assert any(l.startswith("record-unknown") for l in run_check(tree)[1])
    jl  # noqa: B018
