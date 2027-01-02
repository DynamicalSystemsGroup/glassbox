"""THROWAWAY SPIKE (S0/WP23-U4): tests for explore/ (R9). Written before the code.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_explore.py
The reflection record comes from `run.sh reflect` (reflect/out/reflection.json); nothing here starts Lean or a container.
Sample agreement is evidence about a grid, never a proof; no test here treats it as one.
"""

import ast
import copy
import json
import os
import pathlib
import sys
from fractions import Fraction

import pytest
from sympy import Integer, Rational

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import loader  # noqa: E402
from explore import independent, provenance, rows as rows_mod, run_explore, safeio  # noqa: E402

EXPLORE = SPIKE / "explore"
RECORD = SPIKE / "reflect" / "out" / "reflection.json"
PIN = SPIKE / "lean" / "captures" / "source-pin.txt"
OUTPUTS = ("rows.json", "curve.svg", "curve.json", "gap-histogram.svg", "gap-histogram.json")


def make_rows(record_path=RECORD, pin_path=PIN):
    loaded, meta = provenance.load_reflection(record_path)
    pin = provenance.read_pin(pin_path)
    prov = provenance.make_provenance(loaded, meta, pin)
    return rows_mod.build_rows(loaded, prov)


@pytest.fixture(scope="module")
def rows():
    return make_rows()


def by_input(rows, value):
    (row,) = [r for r in rows if r["input"] == value]
    return row


def planted_record(tmp_path, rhs):
    """A sealed copy of the real record whose right-hand tree is `rhs` (so the reflected expression changes)."""
    record = json.loads(RECORD.read_text())
    record = copy.deepcopy(record)
    record["relation"]["args"][1] = rhs
    sealed = loader.seal(record)
    path = tmp_path / "planted-reflection.json"
    path.write_text(json.dumps(sealed))
    return path


# ---- the counts: outputs to test, never constants in the code ---------------------------------------------------------

def test_there_are_33_rows_k_over_2(rows):
    assert len(rows) == 33
    assert [r["input"] for r in rows] == [Rational(k, 2) for k in range(-16, 17)]


def test_the_counts(rows):
    summary = rows_mod.summarise(rows)
    assert sum(1 for r in rows if r["theorem_agrees"]) == 33  # the magnitude equality holds at all 33
    negatives = [r for r in rows if r["input"] < 0]
    nonneg = [r for r in rows if r["input"] >= 0]
    assert len(negatives) == 16 and len(nonneg) == 17
    assert not any(r["expectation_agrees"] for r in negatives)  # the 16 negatives fail cancellation
    assert all(r["expectation_agrees"] for r in nonneg)  # the 17 nonnegatives satisfy it
    assert summary["rows"] == 33
    assert summary["theorem_agreements"] == 33
    assert summary["negative_inputs"] == 16 and summary["negative_inputs_failing_cancellation"] == 16
    assert summary["nonnegative_inputs"] == 17 and summary["nonnegative_inputs_satisfying_cancellation"] == 17


def test_at_minus_three_both_sides_are_three_and_the_gap_is_six(rows):
    row = by_input(rows, Integer(-3))
    assert row["lhs"] == 3 and row["rhs"] == 3 and row["gap"] == 6
    assert row["theorem_agrees"] is True and row["expectation_agrees"] is False


def test_theorem_and_expectation_are_separate_fields(rows):
    for r in rows:
        assert isinstance(r["theorem_agrees"], bool) and isinstance(r["expectation_agrees"], bool)
        assert r["theorem_agrees"] == (r["lhs"] == r["rhs"])
        assert r["expectation_agrees"] == (r["lhs"] == r["input"])
    # they differ on the negatives: that separation is the point
    assert any(r["theorem_agrees"] and not r["expectation_agrees"] for r in rows)


def test_every_value_is_a_rational_or_a_bool(rows):
    for r in rows:
        for key in ("input", "lhs", "rhs", "gap"):
            assert isinstance(r[key], Rational), (r["sample_id"], key, r[key])
        assert r["gap"] == r["lhs"] - r["input"]
        for key in ("theorem_agrees", "expectation_agrees"):
            assert type(r[key]) is bool


def test_a_value_that_is_not_exact_is_refused(tmp_path):
    # sqrt of a non-square rational stays a symbolic root in SymPy: not a Rational, so not a verdict
    rhs = {"op": "sqrt", "args": [{"op": "num", "value": 2}]}
    with pytest.raises(rows_mod.ExactnessError):
        make_rows(planted_record(tmp_path, rhs))


# ---- not hard-coded: a changed reflected expression changes the rows ----------------------------------------------------

def test_changing_the_reflected_expression_changes_the_rows(tmp_path, rows):
    x = {"op": "var", "name": "x"}
    # Eq(sqrt(x**2), x): the expectation itself; theorem agreement now holds only where x >= 0
    changed = make_rows(planted_record(tmp_path, x))
    assert sum(1 for r in changed if r["theorem_agrees"]) == 17
    assert by_input(changed, Integer(-3))["rhs"] == -3
    assert changed[0]["provenance"]["expression"] != rows[0]["provenance"]["expression"]
    # Eq(sqrt(x**2), Abs(x) + 1): no point agrees, and the right side follows the tree
    plus_one = {"op": "add", "args": [{"op": "abs", "args": [x]}, {"op": "num", "value": 1}]}
    changed2 = make_rows(planted_record(tmp_path, plus_one))
    assert sum(1 for r in changed2 if r["theorem_agrees"]) == 0
    assert by_input(changed2, Integer(-3))["rhs"] == 4
    assert [r["rhs"] for r in changed2] == [abs(r["input"]) + 1 for r in changed2]


def test_the_rows_bind_to_the_loaded_objects_by_type_not_by_text():
    text = (EXPLORE / "rows.py").read_text()
    assert "sympify" not in text and "parse_expr" not in text and "eval(" not in text and "exec(" not in text
    assert "loaded.relation" in text  # the loaded, guarded relation is the only source of the expression


def test_a_record_with_a_broken_hash_is_refused(tmp_path):
    record = json.loads(RECORD.read_text())
    record["relation"]["args"][1] = {"op": "var", "name": "x"}  # changed, not re-sealed
    path = tmp_path / "unsealed.json"
    path.write_text(json.dumps(record))
    with pytest.raises(loader.RecordHashMismatch):
        provenance.load_reflection(path)


# ---- the independent recomputation: integers only ------------------------------------------------------------------------

def test_the_independent_recomputation_equals_the_rows(rows):
    independent_rows = independent.recompute()
    assert len(independent_rows) == 33
    for r, ind in zip(rows, independent_rows):
        assert Fraction(int(r["input"].p), int(r["input"].q)) == ind["input"]
        assert Fraction(int(r["lhs"].p), int(r["lhs"].q)) == ind["root"]
        assert Fraction(int(r["rhs"].p), int(r["rhs"].q)) == ind["root"]
        assert Fraction(int(r["gap"].p), int(r["gap"].q)) == ind["gap"]
    assert independent_rows[0]["square"] == Fraction(64)  # (-8)**2, from k = -16, by integers


def test_the_independent_recomputation_refuses_a_non_square():
    with pytest.raises(ValueError):
        independent.exact_root(Fraction(2))


# ---- no float in a verdict path ---------------------------------------------------------------------------------------

def _verdict_modules():
    return sorted(p for p in EXPLORE.glob("*.py") if p.name != "figures.py")


def float_violations(source: str, module: str) -> list[str]:
    """What the scan refuses in a verdict module (anything that can make a float, a complex or a numeric approximation)."""
    banned_names = {"float", "N", "Float", "complex", "getattr", "eval", "exec", "__import__", "globals", "vars"}
    banned_attrs = {"evalf", "float", "sqrt", "n", "N", "Float", "complex", "__getattribute__"}
    banned_modules = {"numpy", "decimal", "statistics", "cmath"}
    found = []
    tree = ast.parse(source)
    for node in ast.walk(tree):
        where = f"{module}:{getattr(node, 'lineno', '?')}"
        if isinstance(node, ast.Name) and node.id in banned_names:
            found.append(f"{where} name {node.id}")
        if isinstance(node, ast.Attribute) and node.attr in banned_attrs:
            found.append(f"{where} attribute {node.attr}")
        if isinstance(node, ast.Constant) and isinstance(node.value, (float, complex)):
            found.append(f"{where} constant")
        if isinstance(node, (ast.BinOp, ast.AugAssign)) and isinstance(node.op, ast.Div):
            found.append(f"{where} division")  # true division makes floats
        if isinstance(node, ast.Import):
            for a in node.names:
                root = a.name.split(".")[0]
                if root in banned_modules:
                    found.append(f"{where} import {a.name}")
                if root == "math" and (module != "independent.py" or a.name != "math" or a.asname):
                    found.append(f"{where} import {a.name} (only `import math` in independent.py, for math.isqrt)")
        if isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root in banned_modules:
                found.append(f"{where} from {node.module} import")
            if root == "math":
                found.append(f"{where} from math import (use `import math` in independent.py, for math.isqrt)")
            for a in node.names:  # an alias hides nothing: the original name is checked
                if a.name in banned_names | banned_attrs:
                    found.append(f"{where} imports {a.name}")
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "math" and node.attr != "isqrt":
            found.append(f"{where} math.{node.attr} (only math.isqrt is allowed)")
    return found


PLANTS = {
    "sympy.N(x)": "import sympy\ny = sympy.N(x)\n",
    "from sympy import Float": "from sympy import Float\n",
    "sympy.Float('0.5')": "import sympy\ny = sympy.Float('0.5')\n",
    "math.log(x)": "import math\ny = math.log(x)\n",
    "v /= 2": "v = 4\nv /= 2\n",
    "getattr(x, 'evalf')()": "y = getattr(x, 'evalf')()\n",
    "from sympy import N as M": "from sympy import N as M\ny = M(x)\n",
    "import cmath": "import cmath\n",
    "complex(1)": "y = complex(1)\n",
}


@pytest.mark.parametrize("plant", sorted(PLANTS))
def test_the_scan_catches_each_planted_float_path(plant):
    assert float_violations(PLANTS[plant], "rows.py"), f"the scan missed: {plant}"


def test_the_scan_allows_exactly_math_isqrt_in_independent_only():
    assert float_violations("import math\ny = math.isqrt(x)\n", "independent.py") == []
    assert float_violations("import math\ny = math.isqrt(x)\n", "rows.py")
    assert float_violations("from math import isqrt\n", "rows.py")
    assert float_violations("import math\ny = math.floor(x)\n", "independent.py")
    assert float_violations("import math as m\ny = m.log(x)\n", "independent.py")


def test_ast_scan_no_float_in_a_verdict_path():
    assert {p.name for p in _verdict_modules()} >= {"rows.py", "provenance.py", "independent.py", "safeio.py", "run_explore.py"}
    for path in _verdict_modules():
        assert float_violations(path.read_text(), path.name) == [], path.name


def test_only_the_run_target_reaches_the_drawing_code():
    for path in _verdict_modules():
        if path.name == "run_explore.py":
            continue
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                assert "figures" not in (node.module or "") and all(a.name != "figures" for a in node.names), path.name
            if isinstance(node, ast.Import):
                assert all("figures" not in a.name for a in node.names), path.name


# ---- the run: the outputs are trusted, written only by host code, refusing symlinks ------------------------------------------

def test_generate_writes_the_five_outputs(tmp_path):
    out = tmp_path / "out"
    run_explore.generate(out, RECORD, PIN)
    assert sorted(p.name for p in out.iterdir()) == sorted(OUTPUTS)
    doc = json.loads((out / "rows.json").read_text())
    assert len(doc["rows"]) == 33
    assert doc["counts"]["negative_inputs_failing_cancellation"] == 16
    row = [r for r in doc["rows"] if r["input"] == "-3"][0]
    assert (row["lhs"], row["rhs"], row["gap"]) == ("3", "3", "6")
    assert row["theorem_agrees"] is True and row["expectation_agrees"] is False
    assert "never a proof" in doc["evidence_note"]


def test_generate_is_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    run_explore.generate(a, RECORD, PIN)
    run_explore.generate(b, RECORD, PIN)
    for name in OUTPUTS:
        assert (a / name).read_bytes() == (b / name).read_bytes()


def test_the_committed_outputs_are_current_and_valid():
    out = EXPLORE / "out"
    assert out.is_dir(), "run `run.sh explore` first"
    assert provenance.validate_outputs(out, RECORD, PIN) == []


@pytest.mark.parametrize("name", OUTPUTS)
def test_a_planted_symlink_at_an_output_is_refused_and_the_target_is_untouched(tmp_path, name):
    out = tmp_path / "out"
    out.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("trusted\n")
    os.symlink(victim, out / name)
    with pytest.raises(safeio.UnsafeWrite):
        run_explore.generate(out, RECORD, PIN)
    assert victim.read_text() == "trusted\n"


@pytest.mark.parametrize("name", OUTPUTS)
def test_a_planted_hard_link_at_an_output_is_refused_and_the_target_is_untouched(tmp_path, name):
    out = tmp_path / "out"
    out.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("trusted\n")
    os.link(victim, out / name)
    with pytest.raises(safeio.UnsafeWrite):
        run_explore.generate(out, RECORD, PIN)
    assert victim.read_text() == "trusted\n"


def test_a_symlinked_output_directory_is_refused(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "out"
    os.symlink(real, link)
    with pytest.raises(safeio.UnsafeWrite):
        run_explore.generate(link, RECORD, PIN)
    assert list(real.iterdir()) == []


def test_a_planted_directory_at_an_output_name_is_refused(tmp_path):
    out = tmp_path / "out"
    (out / "rows.json").mkdir(parents=True)
    with pytest.raises(safeio.UnsafeWrite):
        run_explore.generate(out, RECORD, PIN)


def test_a_rewrite_replaces_a_regular_file(tmp_path):
    out = tmp_path / "out"
    run_explore.generate(out, RECORD, PIN)
    (out / "rows.json").write_text("stale")
    run_explore.generate(out, RECORD, PIN)
    assert json.loads((out / "rows.json").read_text())["rows"]
    assert not [p for p in out.iterdir() if p.name.startswith(".")]  # no temp file left
