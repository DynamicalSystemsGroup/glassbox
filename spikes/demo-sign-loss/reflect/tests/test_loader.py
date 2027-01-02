"""THROWAWAY SPIKE (S0/WP23-U2): tests for reflect/loader.py (R7, R8, R6's import scan). Written before the loader.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/reflect/tests
The records come from `run.sh reflect` (reflect/out/*.json); these tests do not start Lean.
"""

import ast
import copy
import dataclasses
import json
import pathlib

import pytest
import sympy
from sympy import Abs, Eq, Symbol
from sympy.logic.boolalg import BooleanAtom

import loader

REFLECT = pathlib.Path(__file__).resolve().parent.parent
OUT = REFLECT / "out"


def record(name: str) -> dict:
    path = OUT / f"{name}.json"
    assert path.exists(), f"{path} is missing: run `run.sh reflect` first"
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def primary() -> dict:
    return record("reflection")


@pytest.fixture(scope="module")
def loaded(primary):
    return loader.load(primary)


# ---- R7: the structure -------------------------------------------------------------------------------------------

def test_relation_is_a_live_unevaluated_eq(loaded):
    rel = loaded.relation
    assert isinstance(rel, Eq)
    assert not isinstance(rel, BooleanAtom)
    assert rel is not sympy.true and rel != True  # noqa: E712  (S.true compares equal to True)
    assert str(rel.lhs) == "sqrt(x**2)"
    assert str(rel) == "Eq(sqrt(x**2), Abs(x))"


def test_lhs_is_an_unevaluated_sqrt_of_a_square(loaded):
    lhs = loaded.relation.lhs
    assert lhs.is_Pow and lhs.exp == sympy.Rational(1, 2)
    assert lhs.base.is_Pow and lhs.base.exp == 2
    assert lhs.base.base == loaded.variables[0]
    assert lhs != loaded.variables[0] and lhs != Abs(loaded.variables[0])


def test_rhs_is_an_unevaluated_abs(loaded):
    rhs = loaded.relation.rhs
    x = loaded.variables[0]
    assert isinstance(rhs, Abs) and rhs.args == (x,)
    assert str(rhs) == "Abs(x)"


def test_symbol_is_real(loaded):
    (x,) = loaded.variables
    assert isinstance(x, Symbol) and x.name == "x"
    assert x.is_real is True
    # the symbol inside the relation is that same real symbol
    assert loaded.relation.free_symbols == {x}


def test_domain_quantifier_hypotheses_and_record_id_are_carried(loaded, primary):
    assert loaded.domain == "Real"
    assert loaded.quantifier == "forall"
    assert loaded.hypotheses == ()
    assert loaded.record_id == primary["reflection_id"]
    assert loaded.declaration == "Real.sqrt_sq_eq_abs"


def test_the_relation_is_built_from_the_tree_not_the_string(primary):
    # Break the SymPy string: the loaded relation must not change, because the loader never reads it.
    broken = copy.deepcopy(primary)
    broken["sympy"] = "this is not sympy ((("
    assert str(loader.load(loader.seal(broken)).relation) == "Eq(sqrt(x**2), Abs(x))"
    # And change the tree: the loaded relation changes with it.
    changed = copy.deepcopy(primary)
    changed["relation"]["args"][1] = {"op": "var", "name": "x"}
    assert str(loader.load(loader.seal(changed)).relation) == "Eq(sqrt(x**2), x)"
    src = (REFLECT / "loader.py").read_text()
    tree = ast.parse(src)
    called = {n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", "") for n in ast.walk(tree) if isinstance(n, ast.Call)}
    assert not {"sympify", "parse_expr", "eval", "exec"} & called


def test_hypotheses_are_loaded_for_cancellation():
    ld = loader.load(record("cancellation"))
    assert len(ld.hypotheses) == 1
    assert str(ld.hypotheses[0]) == "0 <= x"
    assert str(ld.relation) == "Eq(sqrt(x**2), x)"


def test_magnitude_loads_the_same_relation():
    assert loader.load(record("magnitude")).relation == loader.load(record("reflection")).relation


# ---- R7: the guards raise -----------------------------------------------------------------------------------------

def test_guard_raises_on_a_planted_true_relation(loaded):
    for planted in (True, sympy.true, sympy.S.true):
        bad = dataclasses.replace(loaded, relation=planted)
        with pytest.raises(loader.ReflectionGuardError, match="True"):
            loader.guard(bad)


def test_guard_raises_on_a_planted_left_side_of_x(loaded):
    x = loaded.variables[0]
    bad = dataclasses.replace(loaded, relation=Eq(x, Abs(x), evaluate=False))
    with pytest.raises(loader.ReflectionGuardError, match="left side"):
        loader.guard(bad)
    bad = dataclasses.replace(loaded, relation=Eq(Abs(x), Abs(x), evaluate=False))
    with pytest.raises(loader.ReflectionGuardError, match="left side"):
        loader.guard(bad)


def test_guard_raises_on_an_evaluated_relation_and_on_a_non_real_symbol(loaded):
    x = loaded.variables[0]
    # what SymPy makes of the same claim if asked to evaluate: a bare True
    assert sympy.Eq(sympy.sqrt(Symbol("y", real=True) ** 2), Abs(Symbol("y", real=True))) == sympy.true
    bad = dataclasses.replace(loaded, variables=(Symbol("x"),))
    with pytest.raises(loader.ReflectionGuardError, match="real"):
        loader.guard(bad)
    bad = dataclasses.replace(loaded, relation=sympy.sqrt(x**2))
    with pytest.raises(loader.ReflectionGuardError):
        loader.guard(bad)


def test_guard_passes_on_the_loaded_object(loaded):
    loader.guard(loaded)


def test_lhs_rhs_must_be_inspectable(loaded):
    bad = dataclasses.replace(loaded, relation=sympy.Symbol("x", real=True))
    with pytest.raises(loader.ReflectionGuardError, match="lhs"):
        loader.guard(bad)


# ---- R6: unsupported -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name,construct", [
    ("unsupported-sqrt-shift", "Real.sqrt"),
    ("unsupported-exp", "Real.exp"),
    ("unsupported-exists", "Exists"),
    ("unsupported-nat", "domain Nat"),
])
def test_unsupported_record_raises_a_named_error(name, construct):
    rec = record(name)
    with pytest.raises(loader.UnsupportedReflection) as err:
        loader.load(rec)
    assert err.value.construct == construct
    assert construct in str(err.value)


# ---- R8: the semantic attachments ----------------------------------------------------------------------------------

def test_attachments_name_the_three_semantic_items(primary):
    atts = {a["id"]: a["text"] for a in primary["attachments"]}
    assert set(atts) == {"real-domain", "nonneg-root-convention", "radicand-scope"}
    assert "Real numbers" in atts["real-domain"]
    assert "nonnegative root" in atts["nonneg-root-convention"]
    assert "0 on negative" in atts["radicand-scope"] and "x ^ 2" in atts["radicand-scope"]
    assert primary["attachments"], "an empty attachments list must never be read as 'no choices'"


def test_loader_carries_the_attachments(loaded, primary):
    assert [a["id"] for a in loaded.attachments] == [a["id"] for a in primary["attachments"]]


def test_the_sqrt_shift_reason_is_the_zero_on_negatives_caveat():
    rec = record("unsupported-sqrt-shift")
    assert "0 on negative" in rec["reason"]


# ---- R6: no model client in reflect/ -------------------------------------------------------------------------------

MODEL_CLIENTS = {
    "openai", "anthropic", "claude", "langchain", "litellm", "transformers", "cohere", "ollama", "llama_cpp",
    "google", "mistralai", "together", "groq", "vertexai", "boto3", "huggingface_hub", "httpx", "requests", "urllib3",
}


def test_no_model_client_is_imported_anywhere_in_reflect():
    seen = set()
    for path in REFLECT.rglob("*.py"):
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                seen |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                seen.add(node.module.split(".")[0])
    assert not (seen & MODEL_CLIENTS), f"model-client or network import: {seen & MODEL_CLIENTS}"
    lean_imports = set()
    for path in REFLECT.rglob("*.lean"):
        for line in path.read_text().splitlines():
            if line.startswith("import "):
                lean_imports.add(line.split()[1].split(".")[0])
    assert lean_imports <= {"Mathlib", "Lean", "SignLoss", "Reflect", "Fixtures", "PoisonFixtures", "MathlibEvil"}, lean_imports


# ---- push-back round: binding, whole-tree guard, degenerate relations, numerals, duplicate names -------------------------

X = {"op": "var", "name": "x"}


def num(n):
    return {"op": "num", "value": n}


def mkrec(relation, hypotheses=(), variables=({"name": "x", "domain": "Real"},)):
    """A hand-made, sealed supported record (for plants the reflector would never write)."""
    rec = {
        "record_type": "glassbox.reflection", "reflection_id": "test:planted", "declaration": "planted",
        "variables": [dict(v) for v in variables], "quantification": "forall",
        "hypotheses": [{"tree": h, "sympy": ""} for h in hypotheses], "relation": relation,
        "sympy": "", "attachments": [],
    }
    return loader.seal(rec)


def test_record_hash_is_recomputed_and_a_tampered_tree_with_the_same_hash_is_refused(primary):
    assert primary["record_sha256"] == loader.record_hash(primary)
    tampered = copy.deepcopy(primary)
    tampered["relation"]["args"][0]["args"][0]["op"] = "abs"  # the tree changes, record_sha256 is left as it was
    assert tampered["record_sha256"] == primary["record_sha256"]
    with pytest.raises(loader.RecordHashMismatch):
        loader.load(tampered)


def test_a_record_without_a_hash_is_refused(primary):
    bare = {k: v for k, v in primary.items() if k != "record_sha256"}
    with pytest.raises(loader.MalformedRecord, match="record_sha256"):
        loader.load(bare)


def test_record_has_origin_and_the_labelled_trust_note(primary):
    assert primary["origin"] == "pinned Mathlib"
    assert "loaded no claim file" in primary["trust"] and "unkeyed self-hash" in primary["trust"]
    assert "carries no proof status" in primary["trust"]
    assert "shares the process with the claim file" in record("magnitude")["trust"]
    mag = record("magnitude")
    assert mag["origin"] == "claim file (code)" and "repository" not in mag["source_pin"]


def test_whole_tree_guard_catches_an_inner_collapse_with_the_tree_kept(loaded):
    x = loaded.variables[0]
    # sqrt(x**2) became sqrt(x): every side-level check (head Pow, exponent 1/2, not x, not Abs(x)) still passes
    bad = dataclasses.replace(loaded, relation=Eq(sympy.Pow(x, sympy.Rational(1, 2), evaluate=False), Abs(x, evaluate=False), evaluate=False))
    with pytest.raises(loader.ReflectionGuardError, match="tree"):
        loader.guard(bad)
    # and the right side's inside
    bad = dataclasses.replace(loaded, relation=Eq(loaded.relation.lhs, Abs(x + 1, evaluate=False), evaluate=False))
    with pytest.raises(loader.ReflectionGuardError, match="tree"):
        loader.guard(bad)


def test_whole_tree_guard_checks_each_hypothesis():
    ld = loader.load(record("cancellation"))
    x = ld.variables[0]
    bad = dataclasses.replace(ld, hypotheses=(sympy.Le(1, x, evaluate=False),))
    with pytest.raises(loader.ReflectionGuardError, match="hypothes"):
        loader.guard(bad)
    bad = dataclasses.replace(ld, hypotheses=())
    with pytest.raises(loader.ReflectionGuardError, match="hypothes"):
        loader.guard(bad)


def test_sub_neg_and_add_reordering_are_accepted_by_the_whole_tree_guard():
    tree = {"op": "Eq", "args": [
        {"op": "add", "args": [X, {"op": "sub", "args": [X, num(1)]}]},
        {"op": "mul", "args": [{"op": "neg", "args": [X]}, {"op": "sub", "args": [num(2), X]}]}]}
    ld = loader.load(mkrec(tree))
    loader.guard(ld)
    # the same claim with Add's operands swapped is the same tree for the guard (compared as multisets)
    lhs = ld.relation.lhs
    swapped = dataclasses.replace(ld, relation=Eq(sympy.Add(lhs.args[1], lhs.args[0], evaluate=False), ld.relation.rhs, evaluate=False))
    loader.guard(swapped)
    # but a sub that lost its sign is refused
    wrong = dataclasses.replace(ld, relation=Eq(sympy.Add(lhs.args[0], lhs.args[1].args[0], evaluate=False), ld.relation.rhs, evaluate=False))
    with pytest.raises(loader.ReflectionGuardError, match="tree"):
        loader.guard(wrong)


def test_a_degenerate_eq_x_x_tree_loads():
    """The tree is the truth. A record whose relation is `Eq(x, x)` states exactly that, and SymPy with evaluate=False keeps it
    an unevaluated Eq. The guards defend the tree against SymPy (True, collapse, a different structure), not the reader against
    what the tree says; a trivial claim is a faithful load. Likewise a bare variable on the left when the tree says so."""
    ld = loader.load(mkrec({"op": "Eq", "args": [X, X]}))
    assert isinstance(ld.relation, Eq) and ld.relation.lhs == ld.relation.rhs == ld.variables[0]
    ld = loader.load(mkrec({"op": "Eq", "args": [X, {"op": "abs", "args": [X]}]}))
    assert str(ld.relation) == "Eq(x, Abs(x))"


@pytest.mark.parametrize("bad", [2.5, "2", True, -1, None])
def test_num_values_must_be_non_negative_ints(bad):
    with pytest.raises(loader.MalformedRecord, match="num"):
        loader.load(mkrec({"op": "Eq", "args": [X, num(bad)]}))


def test_duplicate_or_non_plain_variable_names_are_refused():
    dup = [{"name": "x", "domain": "Real"}, {"name": "x", "domain": "Real"}]
    with pytest.raises(loader.MalformedRecord, match="duplicate"):
        loader.load(mkrec({"op": "Eq", "args": [X, X]}, variables=dup))
    with pytest.raises(loader.MalformedRecord, match="plain"):
        loader.load(mkrec({"op": "Eq", "args": [{"op": "var", "name": "x₁"}] * 2}, variables=[{"name": "x₁", "domain": "Real"}]))


@pytest.mark.parametrize("name,construct", [
    ("unsupported-bad-mul", "non-standard instance HMul.hMul"),
    ("unsupported-bad-pow-sqrt", "non-standard instance HPow.hPow"),
    ("unsupported-bad-abs", "non-standard instance abs"),
    ("unsupported-bad-le", "non-standard instance LE.le"),
    ("unsupported-shadow", "shadowed binder"),
    ("unsupported-subscript", "non-plain binder name"),
])
def test_bogus_instance_and_binder_fixtures_are_refused_by_the_loader(name, construct):
    with pytest.raises(loader.UnsupportedReflection) as err:
        loader.load(record(name))
    assert err.value.construct == construct


# ---- push-back 2: input shape ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("bad", [None, [], "record", 3, ()])
def test_non_dict_input_raises_malformed_record(bad):
    with pytest.raises(loader.MalformedRecord):
        loader.load(bad)


def test_only_forall_quantification_is_loaded():
    rec = mkrec({"op": "Eq", "args": [X, X]})
    for q in ("exists", "none", None):
        bad = dict(rec, quantification=q)
        with pytest.raises(loader.MalformedRecord, match="quantification"):
            loader.load(loader.seal(bad))


def test_every_hypothesis_tree_must_be_a_relation():
    with pytest.raises(loader.MalformedRecord, match="hypothes"):
        loader.load(mkrec({"op": "Eq", "args": [X, X]}, hypotheses=[X]))
    with pytest.raises(loader.MalformedRecord, match="hypothes"):
        loader.load(mkrec({"op": "Eq", "args": [X, X]}, hypotheses=[{"op": "add", "args": [X, X]}]))
    ld = loader.load(mkrec({"op": "Eq", "args": [X, X]}, hypotheses=[{"op": "Lt", "args": [num(0), X]}]))
    assert str(ld.hypotheses[0]) == "0 < x"


@pytest.mark.parametrize("name", ["unsupported-poison-t1", "unsupported-poison-t2", "unsupported-poison-t3",
                                  "unsupported-poison-t5", "unsupported-poison-loc1"])
def test_poisoned_instance_records_are_refused_by_the_loader(name):
    with pytest.raises(loader.UnsupportedReflection) as err:
        loader.load(record(name))
    assert err.value.construct.startswith("non-standard instance")


@pytest.mark.parametrize("name", ["origin-mathlib-evil"])
def test_a_lookalike_module_is_not_pinned_mathlib(name):
    rec = record(name)
    assert rec["origin"] == "unknown module (code)"
    assert "repository" not in rec["source_pin"]
    assert "shares the process with the claim file" in rec["trust"]
    loader.load(rec)  # a supported record; the label is what tells the reader not to trust its origin


# ---- push-back 2, item 10: the primary reflection's inputs ------------------------------------------------------------

def test_primary_outside_list_is_exactly_the_reflector_and_is_bound_into_the_hash(primary):
    assert primary["loaded_modules_outside_core_mathlib"] == ["Reflect"]
    assert len(primary["loaded_modules_sha256"]) == 64 and primary["loaded_modules_count"] > 1000
    tampered = copy.deepcopy(primary)
    tampered["loaded_modules_outside_core_mathlib"] = []  # hiding the reflector from the list changes the record
    with pytest.raises(loader.RecordHashMismatch):
        loader.load(tampered)


def test_sidecar_matches_the_recorded_hash(primary):
    import hashlib
    text = (OUT / "reflection.modules.txt").read_text(encoding="utf-8")
    assert hashlib.sha256(text.rstrip("\n").encode()).hexdigest() == primary["loaded_modules_sha256"]


def test_claim_and_poison_runs_list_their_modules():
    assert "SignLoss.Claims" in record("magnitude")["loaded_modules_outside_core_mathlib"]
    assert "PoisonFixtures" in record("unsupported-poison-t1")["loaded_modules_outside_core_mathlib"]
