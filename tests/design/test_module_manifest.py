"""Structure tests for the domain module manifest of S0/WP4a (requirement R7).

These tests prove the FORM of the declaration. The trust reviewer's reading proves that the record does not claim more
than the schema checks (the schema guarantees the declaration only: whether the module's Lean holds an `axiom` is LD1's
audit, and real shadowing is refused at load by S9's namespace check).

The fixed layout the planted manifests use (the scope fixes the checks, the tests fix the field names; a change goes back
to the scope): `name`, `version`, `core_version` (the core version range, required), `dependencies` (package name to an
exact pin such as "2.1.0"), `hooks`: a mapping with at most one entry per hook kind of docs/interpretation-loop.md
section 4, the kinds being `narration_vocabulary`, `ingest_readers`, `drafter_context`, `lean_definitions` (with a
`lean_namespace` field whose pattern refuses the reserved prefixes Lean and Mathlib), `reflection_entries` and
`experiment_checks`. Every object is closed (`unevaluatedProperties: false`) except the dependencies map.

Each planted manifest under fixtures/manifest/ is the valid `base.yaml` with ONE change. It is run against a reference
schema kept beside it (a self-check that the plant is refused for its named reason; never the design's schema) and
against the real schema docs/design/module-manifest.schema.yaml (red until that document is written).

Layout fixed by these tests beyond the scope text (the ACE confirms or corrects): `hooks` is a mapping (not a list) keyed
by the six snake_case kind names above; the field names `name`, `version`, `core_version`, `dependencies`, `hooks`,
`lean_namespace` and the per-hook item fields used in fixtures/manifest/base.yaml (the real schema must accept that
file); a refusal must be FLAT, naming the offending key in the error message or its path (as `unevaluatedProperties`
or `additionalProperties` errors do), not hidden inside `oneOf`/`anyOf` context errors.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from test_design_record import (
    DESIGN,
    md_tables,
    mutated,
    norm,
    require,
    sentences,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "manifest"
SCHEMA_PATH = DESIGN / "module-manifest.schema.yaml"
EXAMPLES = DESIGN / "module-manifest-examples"
LIFECYCLE_PATH = DESIGN / "module-manifest.md"

HOOK_KINDS = {
    "narration_vocabulary",
    "ingest_readers",
    "drafter_context",
    "lean_definitions",
    "reflection_entries",
    "experiment_checks",
}
# Names a module must have no field for (B1, B8): trust, status and effects on them, and the two banned dependencies.
FORBIDDEN_FIELDS = {
    "axiom",
    "axioms",
    "skip_confirm",
    "status",
    "label",
    "validation_status",
    "network",
    "model",
    "verdict",
}
STEPS = ("discover", "validate", "resolve pins", "load", "activate", "unload")
LIFECYCLE_COLUMNS = ["step", "what happens", "failure mode", "what the user sees"]

# (fixture, token that must appear in a refusal, validator keyword, minimum depth of the refused object's path)
PLANTED = [
    ("axiom-top-level.yaml", "axiom", "unevaluatedProperties", 0),
    ("axiom-nested.yaml", "axiom", "unevaluatedProperties", 3),
    ("hook-skip-confirm.yaml", "skip_confirm", "unevaluatedProperties", 1),
    ("field-status.yaml", "status", "unevaluatedProperties", 0),
    ("field-label.yaml", "label", "unevaluatedProperties", 0),
    ("field-validation-status.yaml", "validation_status", "unevaluatedProperties", 0),
    ("reflection-network.yaml", "network", "unevaluatedProperties", 2),
    ("reflection-model.yaml", "model", "unevaluatedProperties", 2),
    ("experiment-verdict-feeds-status.yaml", "verdict", "unevaluatedProperties", 3),
    ("lean-namespace-mathlib.yaml", "lean_namespace", "pattern", 3),
    ("lean-namespace-lean.yaml", "lean_namespace", "pattern", 3),
    ("dependency-unpinned.yaml", "numpy", "pattern", 2),
    ("hook-unknown-kind.yaml", "frobnicate", "unevaluatedProperties", 1),
    ("missing-core-version.yaml", "core_version", "required", 0),
]


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def refusals(schema: dict, instance) -> list:
    return list(Draft202012Validator(schema).iter_errors(instance))


def names_token(err, token: str) -> bool:
    return token in err.message or token in [str(p) for p in err.absolute_path]


def real_schema() -> dict:
    return yaml.safe_load(require(SCHEMA_PATH))


def reference_schema() -> dict:
    return load(FIXTURES / "reference.schema.yaml")


# ---------------------------------------------------- the fixtures prove themselves


def test_manifest_reference_schema_is_a_valid_2020_12_schema_and_accepts_the_base_manifest():
    schema = reference_schema()
    Draft202012Validator.check_schema(schema)
    assert refusals(schema, load(FIXTURES / "base.yaml")) == []


@pytest.mark.parametrize(
    ("name", "token", "keyword", "depth"), PLANTED, ids=[p[0] for p in PLANTED]
)
def test_manifest_planted_fixture_is_refused_by_the_reference_schema_for_its_named_reason_only(
    name, token, keyword, depth
):
    errs = refusals(reference_schema(), load(FIXTURES / name))
    assert errs, f"{name} was accepted"
    assert all(e.validator == keyword and names_token(e, token) for e in errs), [
        (e.validator, e.message) for e in errs
    ]
    assert any(len(e.absolute_path) >= depth for e in errs)


# ------------------------------------------------------------- the real schema


def test_manifest_schema_is_a_2020_12_schema_with_no_field_for_trust_or_status():
    schema = real_schema()
    assert schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema"
    Draft202012Validator.check_schema(schema)
    names = {k for node in subschemas(schema) for k in node.get("properties", {})}
    assert not names & FORBIDDEN_FIELDS, names & FORBIDDEN_FIELDS


def test_manifest_schema_is_closed_at_every_depth_except_the_dependencies_map():
    schema = real_schema()
    open_nodes = []
    for node in subschemas(schema):
        object_like = node.get("type") == "object" or "properties" in node
        if not object_like:
            continue
        closed = (
            node.get("unevaluatedProperties") is False
            or node.get("additionalProperties") is False
        )
        is_map = (
            isinstance(node.get("additionalProperties"), dict)
            and "properties" not in node
        )
        if not closed and not is_map and "allOf" not in node:
            open_nodes.append(node)
    assert open_nodes == [], f"{len(open_nodes)} object schema(s) left open"
    maps = [
        n for n in subschemas(schema) if isinstance(n.get("additionalProperties"), dict)
    ]
    assert len(maps) <= 1, "only the pinned-dependencies map may take free keys"


def test_manifest_schema_has_exactly_one_entry_per_hook_kind():
    schema = real_schema()
    hooks = resolve(schema, schema["properties"]["hooks"])
    assert set(hooks["properties"]) == HOOK_KINDS


def test_manifest_schema_lean_namespace_field_refuses_the_reserved_prefixes():
    schema = real_schema()
    patterns = [
        node["properties"]["lean_namespace"].get("pattern", "")
        for node in subschemas(schema)
        if "lean_namespace" in node.get("properties", {})
    ]
    assert patterns, "no `lean_namespace` field in the schema"
    assert all("Mathlib" in p and "Lean" in p for p in patterns)


def test_manifest_base_fixture_is_valid_under_the_real_schema():
    assert refusals(real_schema(), load(FIXTURES / "base.yaml")) == []


@pytest.mark.parametrize(
    ("name", "token", "keyword", "depth"), PLANTED, ids=[p[0] for p in PLANTED]
)
def test_manifest_planted_fixture_is_refused_by_the_real_schema_with_its_named_message(
    name, token, keyword, depth
):
    errs = refusals(real_schema(), load(FIXTURES / name))
    assert errs, f"{name} was accepted"
    hit = [e for e in errs if names_token(e, token) and len(e.absolute_path) >= depth]
    assert hit, f"{name}: no refusal names {token!r}: " + "; ".join(
        e.message for e in errs
    )
    if keyword == "pattern":
        assert any(e.validator == "pattern" for e in hit), [
            (e.validator, e.message) for e in hit
        ]
    if keyword == "required":
        assert any(e.validator == "required" for e in hit), [
            (e.validator, e.message) for e in hit
        ]


def test_manifest_examples_validate_and_differ_in_their_hook_sets():
    schema = real_schema()
    if not EXAMPLES.is_dir():
        pytest.fail(
            "docs/design/module-manifest-examples/ is not written yet", pytrace=False
        )
    files = sorted(EXAMPLES.glob("*.yaml"))
    assert len(files) >= 2, "the basic-maths test module and a second stub are required"
    hook_sets = set()
    for path in files:
        data = load(path)
        assert refusals(schema, data) == [], path.name
        hook_sets.add(frozenset(data["hooks"]))
    assert len(hook_sets) >= 2, "the second stub must supply a different hook set"
    names = [load(p)["name"] for p in files]
    assert len(set(names)) == len(names)
    assert any("basic" in n and "math" in n for n in names), names


def subschemas(node):
    """Every subschema of a JSON Schema document (the `properties` mapping itself is not one)."""
    if not isinstance(node, dict):
        return
    yield node
    for key in ("properties", "patternProperties", "$defs", "definitions"):
        for sub in (node.get(key) or {}).values():
            yield from subschemas(sub)
    for key in (
        "items",
        "additionalProperties",
        "unevaluatedProperties",
        "not",
        "if",
        "then",
        "else",
        "contains",
    ):
        yield from subschemas(node.get(key))
    for key in ("allOf", "anyOf", "oneOf", "prefixItems"):
        for sub in node.get(key) or []:
            yield from subschemas(sub)


def resolve(root: dict, node: dict) -> dict:
    ref = node.get("$ref")
    if not ref:
        return node
    assert ref.startswith("#/"), ref
    target = root
    for part in ref[2:].split("/"):
        target = target[part]
    return resolve(root, target)


# ---------------------------------------------------- module-manifest.md (lifecycle)


def check_lifecycle(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    table = next(
        (
            t
            for t in md_tables(text)
            if [norm(h) for h in t["header"]] == LIFECYCLE_COLUMNS
        ),
        None,
    )
    if table is None:
        return {
            "MM-lifecycle-table-missing": f"no table with the columns {LIFECYCLE_COLUMNS}"
        }
    rows = {norm(r[0]): r for r in table["rows"] if len(r) == 4}
    for step in STEPS:
        row = rows.get(step)
        if row is None:
            found[f"MM-step-missing:{step}"] = f"the lifecycle has no row for {step!r}"
            continue
        for column, cell in zip(LIFECYCLE_COLUMNS[1:], row[1:], strict=True):
            if not norm(cell):
                found[f"MM-cell-empty:{step}:{column}"] = (
                    f"{step!r}: {column!r} is empty"
                )
    if "load" in rows and "namespace check" not in norm(" ".join(rows["load"])):
        found["MM-load-namespace-check"] = "the load step has no namespace check"
    n = norm(text)
    if "leaves the core unchanged" not in n:
        found["MM-failed-load-leaves-core-unchanged"] = (
            "the record does not state that a module which fails to load leaves the core unchanged"
        )
    if "guarantees the declaration only" not in n:
        found["MM-declaration-only"] = (
            "the record does not say that the schema guarantees the declaration only"
        )
    floor = ("axiom", "sorry", "implemented_by", "extern", "partial def")
    if not any(
        "does not guarantee" in norm(s)
        and all(tok in norm(s) for tok in floor)
        and "ld1" in norm(s)
        for s in sentences(text)
    ):
        found["MM-lean-floor-not-guaranteed"] = (
            "no sentence says the schema does not guarantee the module's Lean holds no axiom, sorry, "
            "implemented_by, extern or partial def, and that LD1's audit catches it"
        )
    if "a module whose lean holds an axiom" not in n:
        found["MM-negative-test-axiom"] = (
            "the negative test 'a module whose Lean holds an axiom' is not titled"
        )
    if "a module whose lean redefines or shadows a core or mathlib name" not in n:
        found["MM-negative-test-shadow"] = (
            "the negative test 'a module whose Lean redefines or shadows a core or Mathlib name' is not titled"
        )
    return found


def fixture_lifecycle() -> str:
    return (FIXTURES / "good-module-manifest.md").read_text(encoding="utf-8")


def test_manifest_lifecycle_document_passes_form():
    found = check_lifecycle(require(LIFECYCLE_PATH))
    assert found == {}, found


def test_manifest_lifecycle_good_fixture_passes():
    assert check_lifecycle(fixture_lifecycle()) == {}


LIFECYCLE_MUTATIONS = [
    (
        "a step row removed",
        "| unload | the hooks are removed and the module's Lean is dropped | a hook that cannot be removed | the session is marked and the user is told to restart |\n",
        "",
        "MM-step-missing:unload",
    ),
    (
        "a failure mode left empty",
        "| a schema error, with its path |",
        "|  |",
        "MM-cell-empty:validate:failure mode",
    ),
    (
        "the user sees nothing",
        '| "no module found at <path>" |',
        "|  |",
        "MM-cell-empty:discover:what the user sees",
    ),
    (
        "the load step without its namespace check",
        "after the namespace check",
        "after reading it",
        "MM-load-namespace-check",
    ),
    (
        "a failed load that leaves the core changed",
        "leaves the core unchanged",
        "may leave the core half loaded",
        "MM-failed-load-leaves-core-unchanged",
    ),
    (
        "the declaration-only statement missing",
        "guarantees the declaration only",
        "guarantees the module",
        "MM-declaration-only",
    ),
    (
        "a floor item missing from what is not guaranteed",
        "`implemented_by`, ",
        "",
        "MM-lean-floor-not-guaranteed",
    ),
    (
        "the axiom negative test untitled",
        "A module whose Lean holds an `axiom`",
        "A module with a bad axiom",
        "MM-negative-test-axiom",
    ),
    (
        "the shadowing negative test untitled",
        "redefines or shadows a core or Mathlib name",
        "reuses a name",
        "MM-negative-test-shadow",
    ),
]


@pytest.mark.parametrize(
    ("why", "old", "new", "code"),
    LIFECYCLE_MUTATIONS,
    ids=[m[0] for m in LIFECYCLE_MUTATIONS],
)
def test_manifest_lifecycle_run_time_mutations_of_the_good_fixture_are_refused(
    why, old, new, code
):
    found = check_lifecycle(mutated(fixture_lifecycle(), old, new))
    assert code in found, found
