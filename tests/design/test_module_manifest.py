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

import re
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from test_design_record import (
    DESIGN,
    list_items,
    md_tables,
    mutated,
    negated,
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


# ------------------------------------------------------------ the U7 follow-ups: the loopholes of the form tests
#
# The walk above skips nodes with `allOf`, counts only `additionalProperties` maps and reads `properties` keys of the
# nodes it reaches. The checks below close those loopholes. Each is run over small planted schemas under
# fixtures/manifest/schema-*.yaml (red) and over the real schema (green). Known limit of all of them: they read the
# schema's own keywords and do not follow `$ref` (the real schema has none); a schema that hides an open object behind
# a `$ref` to another file is not seen.

FORBIDDEN_KEYS = {
    "axiom",
    "skip_confirm",
    "status",
    "label",
    "validation_status",
    "export_check",
    "network",
    "model",
    "verdict",
}
RESERVED_PREFIXES = (
    "Lean",
    "Mathlib",
    "Init",
    "Std",
    "Lake",
    "Batteries",
    "Core",
    "Qq",
    "Aesop",
)
DEPENDENCIES_PATH = "#/properties/dependencies"


MAP_CHILDREN = (
    "properties",
    "patternProperties",
    "$defs",
    "definitions",
    "dependentSchemas",
)
ONE_CHILD = (
    "items",
    "additionalProperties",
    "unevaluatedProperties",
    "unevaluatedItems",
    "not",
    "if",
    "then",
    "else",
    "contains",
    "propertyNames",
)
LIST_CHILDREN = ("allOf", "anyOf", "oneOf", "prefixItems")
BRANCHING = ("allOf", "anyOf", "oneOf")


def walk_schema(node, path: str = "#", covered: bool = False):
    """(path, node, covered) for every subschema. `covered` is True for a branch of allOf, anyOf or oneOf whose parent
    says `unevaluatedProperties: false`, which closes the parent's whole evaluated set, branches included."""
    if not isinstance(node, dict):
        return
    yield path, node, covered
    closes = node.get("unevaluatedProperties") is False
    for key in MAP_CHILDREN:
        for name, sub in (node.get(key) or {}).items():
            yield from walk_schema(sub, f"{path}/{key}/{name}")
    for key in ONE_CHILD:
        yield from walk_schema(node.get(key), f"{path}/{key}")
    for key in LIST_CHILDREN:
        for i, sub in enumerate(node.get(key) or []):
            yield from walk_schema(
                sub, f"{path}/{key}/{i}", covered=closes and key in BRANCHING
            )


def open_schema_findings(schema: dict) -> list[tuple[str, str]]:
    """(path, code) for every way a schema takes a key it did not name: an object node not closed by
    `unevaluatedProperties: false` or `additionalProperties: false` (nodes with allOf, anyOf and oneOf included), any
    `patternProperties`, and any `additionalProperties` or `unevaluatedProperties` that is not false. Only the
    pinned-dependencies map (#/properties/dependencies) may take free keys through `additionalProperties`."""
    found: list[tuple[str, str]] = []
    for path, node, covered in walk_schema(schema):
        keys = ("properties", "patternProperties", "additionalProperties")
        object_like = node.get("type") == "object" or any(k in node for k in keys)
        is_dependencies = path == DEPENDENCIES_PATH
        if node.get("patternProperties"):
            found.append((path, "pattern-properties"))
        if (
            "additionalProperties" in node
            and node["additionalProperties"] is not False
            and not is_dependencies
        ):
            found.append((path, "open-additional-properties"))
        if (
            "unevaluatedProperties" in node
            and node["unevaluatedProperties"] is not False
        ):
            found.append((path, "open-unevaluated-properties"))
        closed = (
            node.get("unevaluatedProperties") is False
            or node.get("additionalProperties") is False
        )
        if object_like and not closed and not covered and not is_dependencies:
            found.append((path, "unclosed"))
    return found


def forbidden_name_findings(schema: dict) -> set[str]:
    """The forbidden names a schema could let in: a `properties` key or `required` entry that is one, or a
    `patternProperties` key (a regular expression) that matches one, at any depth. Known limit: a name spelled
    differently (a synonym) is not a forbidden name; the trust reviewer's reading covers that."""
    found: set[str] = set()
    for _, node, _ in walk_schema(schema):
        found |= set(node.get("properties") or {}) & FORBIDDEN_KEYS
        found |= {n for n in node.get("required") or [] if n in FORBIDDEN_KEYS}
        for pattern in node.get("patternProperties") or {}:
            found |= {n for n in FORBIDDEN_KEYS if re.search(pattern, n)}
    return found


def namespace_gaps(schema: dict) -> set[str]:
    """Values the `lean_namespace` pattern gets wrong: a reserved prefix, a name under one, either with a trailing
    newline, that it accepts; an allowed name with a trailing newline that it accepts; and (`over:`) an allowed name
    that it refuses. Known limit: the list of cases is this list of nine prefixes; a tenth reserved prefix is the
    load step's namespace check, and the core's own root namespace is added by S9 when S5 fixes it."""
    gaps: set[str] = set()
    for prefix in RESERVED_PREFIXES:
        for form, _ in NAMESPACE_FORMS:
            value = form.format(p=prefix)
            if not refuses_namespace(schema, value):
                gaps.add(value)
    if not refuses_namespace(schema, "BasicMaths\n"):
        gaps.add("BasicMaths\n")
    for value in ("BasicMaths", "Leanish", "LeanX.Foo", "Corez"):
        if refuses_namespace(schema, value):
            gaps.add(f"over:{value}")
    return gaps


AUDIT_RESTS_ON_WEAK = re.compile(
    r"\baudit\b[^.;]*\b(?:rests?|relies|rely|depends?|is based|is taken|comes?|is decided|is read)\b"
    r"[^.;]*(?:#print axioms|exit status|collectaxioms)"
)


def check_audit_basis(text: str) -> dict[str, str]:
    """A sentence says the audit rests on the export route and not on `#print axioms` or the exit status. Known
    limit: it proves the sentence is there; that the library's audit does so is LD1's and S2's contract test. It refuses
    a non-negated sentence in which "audit" is followed by a verb of resting (rests, relies, depends, is based, is
    taken, is decided, is read) and then `#print axioms`, `collectAxioms` or the exit status; a sentence that mixes a
    denial with such a claim ("... not on X, but also on the exit status") is skipped because it is negated, and a
    phrasing outside the verb list passes."""
    found: dict[str, str] = {}
    stated = False
    for sent in sentences(text):
        n = norm(sent)
        if "audit rests on the export route" in n and re.search(
            r"\band not on #print axioms or the exit status\b", n
        ):
            stated = True
        # a sentence that rests the audit on the exit status or `#print axioms`, and does not deny it
        if AUDIT_RESTS_ON_WEAK.search(n) and not negated(sent):
            found["MM-audit-basis-contradicted"] = (
                f"a sentence rests the audit on the exit status or `#print axioms`: {sent.strip()!r}"
            )
    if not stated:
        found["MM-audit-basis"] = (
            "no sentence says the audit rests on the export route and not on `#print axioms` or the exit status"
        )
    return found


NEG_TESTS = {
    "MM-NEG-axiom": "a module whose lean holds an axiom",
    "MM-NEG-shadow": "a module whose lean redefines or shadows a core or mathlib name",
}


def check_negative_test_ids(text: str) -> dict[str, str]:
    """Each negative test of the module contract is a list item that opens with its identifier and then its title."""
    found: dict[str, str] = {}
    items = [norm(i) for i in list_items(text)]
    for ident, title in NEG_TESTS.items():
        if not any(i.startswith(f"{ident.lower()}: {title}") for i in items):
            found[ident] = f"no list item opens '{ident}: {title}'"
    return found


def fixture_schema(name: str) -> dict:
    return load(FIXTURES / name)


def finding_paths(findings, code: str) -> set[str]:
    return {path for path, c in findings if c == code}


# ---- closure: allOf, anyOf and oneOf nodes are judged; patternProperties and open additionalProperties are counted


def test_manifest_open_real_schema_is_closed_everywhere_but_the_dependencies_map():
    assert open_schema_findings(real_schema()) == []


def test_manifest_open_good_fixture_with_an_allof_node_and_the_dependencies_map_passes():
    assert open_schema_findings(fixture_schema("schema-good-with-allof.yaml")) == []


def test_manifest_open_a_node_carrying_allof_anyof_or_oneof_is_not_skipped():
    found = open_schema_findings(fixture_schema("schema-composition-open.yaml"))
    assert {
        "#/properties/via_allof",
        "#/properties/via_anyof",
        "#/properties/via_oneof",
    } <= finding_paths(found, "unclosed"), found


def test_manifest_open_pattern_properties_are_counted_as_open():
    found = open_schema_findings(fixture_schema("schema-pattern-properties.yaml"))
    assert finding_paths(found, "pattern-properties") == {"#"}, found


def test_manifest_open_additional_properties_other_than_false_are_counted_outside_dependencies():
    found = open_schema_findings(
        fixture_schema("schema-additional-properties-open.yaml")
    )
    assert finding_paths(found, "open-additional-properties") == {
        "#/properties/extras",
        "#/properties/hooks/properties/narration_vocabulary",
    }, found


# ---- forbidden names: every key at every depth, patternProperties included


def test_manifest_forbidden_real_schema_has_no_forbidden_key_at_any_depth():
    assert forbidden_name_findings(real_schema()) == set()


def test_manifest_forbidden_names_deep_under_items_and_allof_are_found():
    assert forbidden_name_findings(fixture_schema("schema-forbidden-deep.yaml")) == {
        "verdict",
        "export_check",
        "model",
    }


def test_manifest_forbidden_names_matched_by_a_pattern_properties_key_are_found():
    assert forbidden_name_findings(
        fixture_schema("schema-forbidden-under-pattern.yaml")
    ) == {"axiom", "skip_confirm"}


# ---- the reserved namespace prefixes, each with a trailing newline


def refuses_namespace(schema: dict, value: str) -> bool:
    patterns = [
        node["properties"]["lean_namespace"]["pattern"]
        for node in subschemas(schema)
        if "lean_namespace" in node.get("properties", {})
    ]
    assert patterns, "no `lean_namespace` pattern"
    return all(
        any(Draft202012Validator({"type": "string", "pattern": p}).iter_errors(value))
        for p in patterns
    )


NAMESPACE_FORMS = [
    ("{p}", "the bare prefix"),
    ("{p}.Sub", "a name under the prefix"),
    ("{p}\n", "the prefix with a trailing newline"),
    ("{p}.Sub\n", "a name under the prefix with a trailing newline"),
]


@pytest.mark.parametrize("prefix", RESERVED_PREFIXES)
@pytest.mark.parametrize(
    "form", [f for f, _ in NAMESPACE_FORMS], ids=[w for _, w in NAMESPACE_FORMS]
)
def test_manifest_namespace_every_reserved_prefix_is_refused_by_the_real_schema(
    prefix, form
):
    value = form.format(p=prefix)
    assert refuses_namespace(real_schema(), value), f"{value!r} was accepted"


@pytest.mark.parametrize("value", ["BasicMaths", "Leanish", "LeanX.Foo", "Corez"])
def test_manifest_namespace_a_name_that_only_starts_like_a_reserved_prefix_is_accepted(
    value,
):
    assert not refuses_namespace(real_schema(), value)


def test_manifest_namespace_a_trailing_newline_on_an_allowed_name_is_refused():
    assert refuses_namespace(real_schema(), "BasicMaths\n")


def test_manifest_namespace_real_schema_has_no_gap():
    assert namespace_gaps(real_schema()) == set()


@pytest.mark.parametrize(
    ("name", "gaps"),
    [
        (
            "schema-namespace-no-aesop.yaml",
            {"Aesop", "Aesop.Sub"},
        ),
        ("schema-namespace-no-newline-guard.yaml", {"BasicMaths\n"}),
    ],
    ids=["a reserved prefix missing from the list", "no trailing-newline guard"],
)
def test_manifest_namespace_planted_schema_shows_its_gap(name, gaps):
    assert namespace_gaps(fixture_schema(name)) == gaps


# ---- module-manifest.md: the audit rests on the export route; the negative tests carry their identifiers


def fixture_ids_document() -> str:
    return (FIXTURES / "good-module-manifest-ids.md").read_text(encoding="utf-8")


def test_manifest_audit_basis_real_document_says_the_audit_rests_on_the_export_route():
    assert check_audit_basis(require(LIFECYCLE_PATH)) == {}


def test_manifest_audit_basis_good_fixture_passes_and_still_passes_the_lifecycle_check():
    assert check_audit_basis(fixture_ids_document()) == {}
    assert check_lifecycle(fixture_ids_document()) == {}


AUDIT_BASIS_MUTATIONS = [
    (
        "the audit rests on print axioms",
        "That audit rests on the export route",
        "That audit rests on `#print axioms`",
    ),
    (
        "the audit rests on the exit status",
        "That audit rests on the export route",
        "That audit rests on the exit status of the checked file",
    ),
    (
        "the refusal of print axioms and the exit status is dropped",
        ", and not on `#print axioms` or the exit status of the checked file",
        "",
    ),
    (
        "the refusal names only print axioms",
        "`#print axioms` or the exit status of the checked file",
        "`#print axioms`",
    ),
]


@pytest.mark.parametrize(
    ("why", "old", "new"),
    AUDIT_BASIS_MUTATIONS,
    ids=[m[0] for m in AUDIT_BASIS_MUTATIONS],
)
@pytest.mark.parametrize("source", ["fixture", "real"])
def test_manifest_audit_basis_mutations_are_refused(why, old, new, source):
    text = fixture_ids_document() if source == "fixture" else require(LIFECYCLE_PATH)
    assert "MM-audit-basis" in check_audit_basis(mutated(text, old, new))


def test_manifest_negative_test_ids_real_document_and_fixture_carry_both():
    assert check_negative_test_ids(require(LIFECYCLE_PATH)) == {}
    assert check_negative_test_ids(fixture_ids_document()) == {}


NEG_PLANTED = [
    ("MM-NEG-axiom", "- MM-NEG-axiom: A module whose Lean", "- A module whose Lean"),
    (
        "MM-NEG-shadow",
        "- MM-NEG-shadow: A module whose Lean",
        "- A module whose Lean",
    ),
]


@pytest.mark.parametrize(
    ("ident", "old", "new"), NEG_PLANTED, ids=[p[0] for p in NEG_PLANTED]
)
@pytest.mark.parametrize("source", ["fixture", "real"])
def test_manifest_negative_test_without_its_identifier_is_refused(
    ident, old, new, source
):
    text = fixture_ids_document() if source == "fixture" else require(LIFECYCLE_PATH)
    found = check_negative_test_ids(mutated(text, old, new))
    assert set(found) == {ident}, found
    assert found[ident]


CONTRADICTIONS = [
    "The audit also rests on the exit status of the checked file.",
    "The audit rests on `#print axioms` output and on the export route.",
    "The audit relies on `collectAxioms` and the exit status together.",
]


@pytest.mark.parametrize("sentence", CONTRADICTIONS)
@pytest.mark.parametrize("source", ["fixture", "real"])
def test_manifest_audit_basis_a_sentence_resting_the_audit_on_the_exit_status_or_print_axioms_is_refused(
    sentence, source
):
    text = fixture_ids_document() if source == "fixture" else require(LIFECYCLE_PATH)
    planted = mutated(
        text,
        "## What the schema guarantees\n\n",
        f"## What the schema guarantees\n\n{sentence}\n\n",
    )
    assert "MM-audit-basis-contradicted" in check_audit_basis(planted)
