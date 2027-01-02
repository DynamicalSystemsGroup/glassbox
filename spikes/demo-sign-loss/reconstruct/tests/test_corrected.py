"""THROWAWAY SPIKE (S0/WP23-U10): tests for the corrected-claim binding driver (`reconstruct/corrected.py`). No Lean or docker is started:
the container run is replaced by a canned one, so these test what the host does with a result: the judgement, the binding record it
writes (and that `intent/status` accepts exactly that record), and the refusal of every planted overwrite of a trusted output.
The Lean-backed plants (dropped hypothesis, flipped relation) are in `reconstruct/test_corrected.sh`.
"""

import contextlib
import json
import os
import pathlib
import shutil
import sys

import pytest

RECON = pathlib.Path(__file__).resolve().parent.parent
SPIKE = RECON.parent
for _p in (RECON, SPIKE, SPIKE / "reflect"):
    sys.path.insert(0, str(_p))

import compiler
import corrected
import corrected_lean as cl
import loader
import roundtrip as rt
from intent import choices, labels, status

RECORD = SPIKE / "reflect" / "out" / "cancellation.json"
DIGEST = "sha256:" + "a" * 64


# ---- the compiler's implication chain and the generated file ------------------------------------------------------------


def _loaded(mutate=None):
    record = json.loads(RECORD.read_text())
    if mutate:
        mutate(record)
        record = loader.seal(record)
    return record


def test_the_delivered_record_compiles_to_an_implication_and_a_file_that_names_the_constant_by_reference():
    text, statement = cl.generate(_loaded())
    assert statement == "def reconstructed (x : ℝ) : Prop := (0 : ℝ) ≤ x → Real.sqrt (x ^ 2) = x"
    assert "theorem corrected_resolves : (∀ x : ℝ, reconstructed x) = type_of% cancellation := rfl" in text
    assert "theorem corrected_check : ∀ x : ℝ, reconstructed x := cancellation" in text
    assert "import SignLoss.Claims" in text
    assert "cancellation.json" not in text and "reflect:cancellation" not in text  # no field of the record is in the Lean text


def test_a_record_without_hypotheses_compiles_to_the_unrestricted_statement():
    text, statement = cl.generate(_loaded(lambda r: r.update(hypotheses=[])))
    assert statement == "def reconstructed (x : ℝ) : Prop := Real.sqrt (x ^ 2) = x"  # which Lean refuses against the constant's type


def test_compile_statement_with_no_hypothesis_is_compile_definition():
    loaded = loader.load(_loaded(lambda r: r.update(hypotheses=[])))
    assert compiler.compile_statement((), loaded.relation, loaded.variables) == compiler.compile_definition(loaded.relation, loaded.variables)


def test_an_unsupported_hypothesis_is_named_and_gives_no_text():
    def ge(r):  # x >= 0 is sympy's GreaterThan: outside the compiler's fragment
        r["hypotheses"] = [{"tree": {"op": "Ge", "args": [{"op": "var", "name": "x"}, {"op": "num", "value": 0}]}, "sympy": "Ge(x, 0)"}]

    with pytest.raises(cl.Refused) as err:
        cl.generate(_loaded(ge))
    assert err.value.name == "unsupported-node"


@pytest.mark.parametrize(
    "mutate, name",
    [(lambda r: r.update(declaration="magnitude"), "declaration-not-cancellation"), (lambda r: r.update(record_sha256="0" * 64), "record-not-loadable")],
)
def test_a_record_for_another_declaration_or_with_a_wrong_seal_is_refused(mutate, name):
    record = _loaded()
    if name == "record-not-loadable":
        mutate(record)
    else:
        mutate(record)
        record = loader.seal(record)
    with pytest.raises(cl.Refused) as err:
        cl.generate(record)
    assert err.value.name == name


# ---- a canned run: what the host makes of a Lean result ------------------------------------------------------------------------


def canned(result_for=None, rc1=0, rc2=0, cause=None):
    """A stand-in for corrected.run_check: process 1 clean (or with errors in the named theorems' ranges), process 2 with allowlisted axioms."""

    def run_check(lean_text, claims_bytes, names, timeout_s):
        rejected = list(result_for or [])
        spans = rt._theorem_spans(lean_text, names)
        msgs = [json.dumps({"severity": "error", "pos": {"line": spans[n][0], "column": 0}, "data": "type mismatch"}) for n in rejected]
        o1 = rt.LeanOutcome(1 if rejected else rc1, "\n".join(msgs), cause, 1.0, "docker run ... compile")
        axioms_text, cmd_lines = cl.build_axioms_file(names)
        out2 = "\n".join(
            json.dumps({"severity": "information", "pos": {"line": line, "column": 0}, "data": json.dumps({"decl": n, "axioms": ["Classical.choice", "Quot.sound", "propext"]})})
            for line, n in cmd_lines.items()
        )
        o2 = None if (rejected or cause) else rt.LeanOutcome(rc2, out2, None, 1.0, "docker run ... axioms")
        versions = {"lean": rt._pinned_lean_string(), "mathlib_rev": rt.expected_pins()["mathlib_rev"]}
        return o1, o2, cmd_lines, axioms_text if o2 is not None else "", versions, []

    return run_check


@pytest.fixture
def root(tmp_path, monkeypatch):
    for rel in (
        "reflect/out/cancellation.json", "lean/SignLoss/Claims.lean", "lean/SignLoss/Refutation.lean", "lean/captures/results.json",
        "lean/captures/source-pin.txt", "lean/lean-toolchain", "lean/lake-manifest.json", "audit/report.json", "audit/comparator.json",
        "reconstruct/out/Roundtrip.lean", "reconstruct/out/roundtrip.json", "reflect/out/magnitude.json", "reflect/out/reflection.json",
        "lean/inside/statements.sh", "explore/out/rows.json", "intent/designated_user.json",
    ):  # fmt: skip
        dest = tmp_path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SPIKE / rel, dest)
    monkeypatch.setattr(rt, "_exclusive", lambda *a, **k: contextlib.nullcontext())
    monkeypatch.setattr(corrected, "image_digest", lambda: DIGEST)
    return tmp_path


def run_main(root, monkeypatch, runner):
    monkeypatch.setattr(corrected, "run_check", runner)
    return corrected.main(["--root", str(root)])


def formal_of(root):
    return choices.choose(status.Paths.under(root), "cancellation")["formal"]


def test_an_accepted_canned_run_writes_a_binding_the_status_reads_as_established(root, monkeypatch):
    assert run_main(root, monkeypatch, canned()) == 0
    binding = json.loads((root / "reconstruct/out/corrected.json").read_text())
    assert binding["result"] == "accepted" and binding["exit_code"] == 0 and type(binding["exit_code"]) is int
    assert binding["image_digest"] == DIGEST and binding["declaration"] == "cancellation"
    assert binding["input"]["record_sha256"] == json.loads(RECORD.read_text())["record_sha256"]
    assert binding["generated_file_sha256"] == cl.sha256_text((root / "reconstruct/out/Corrected.lean").read_text())
    assert [t["name"] for t in binding["theorems"]] == list(cl.THEOREMS)
    row = formal_of(root)
    assert row["state"] == labels.ESTABLISHED and row["binding"]["bound"] is True


@pytest.mark.parametrize("rejected", [["corrected_resolves"], ["corrected_check"], ["corrected_resolves", "corrected_check"]])
def test_a_canned_rejection_is_recorded_as_rejected_and_is_not_established(root, monkeypatch, rejected):
    assert run_main(root, monkeypatch, canned(result_for=rejected)) == 1
    binding = json.loads((root / "reconstruct/out/corrected.json").read_text())
    assert binding["result"] == "rejected"
    assert {t["name"]: t["result"].split(" ")[0] for t in binding["theorems"]}[rejected[0]] == "rejected"
    row = formal_of(root)
    assert row["state"] == labels.NOT_ESTABLISHED and "'rejected'" in row["cause"]


def test_a_crash_is_no_result_never_accepted_and_never_established(root, monkeypatch):
    assert run_main(root, monkeypatch, canned(rc1=139, cause="Lean exited 139 (crash or signal)")) == 5
    binding = json.loads((root / "reconstruct/out/corrected.json").read_text())
    assert binding["result"].startswith("no result") and binding["exit_code"] is None
    assert formal_of(root)["state"] == labels.NOT_ESTABLISHED


def test_a_version_text_that_is_not_the_pin_gives_no_result(root, monkeypatch):
    run = canned()

    def wrong(*a, **k):
        out = list(run(*a, **k))
        out[4] = {"lean": "Lean (version 4.0.0, x, commit " + "0" * 40 + ", Release)", "mathlib_rev": "0" * 40}
        return tuple(out)

    assert run_main(root, monkeypatch, wrong) == 5
    binding = json.loads((root / "reconstruct/out/corrected.json").read_text())
    assert binding["result"].startswith("no result") and binding["lean_version"] is None and binding["version_problem"]


def test_a_record_that_does_not_load_writes_nothing_and_exits_3(root, monkeypatch):
    path = root / "reflect/out/cancellation.json"
    data = json.loads(path.read_text())
    data["hypotheses"] = []
    path.write_text(json.dumps(data))  # not resealed
    assert run_main(root, monkeypatch, canned()) == 3
    assert not (root / "reconstruct/out/corrected.json").exists()


def test_the_judge_is_never_accepted_without_the_axiom_inventory(root):
    text, _ = cl.generate(_loaded())
    o1 = rt.LeanOutcome(0, "", None, 1.0, "c")
    results, _ = corrected.judge(text, o1, None, {}, list(cl.THEOREMS), {}, None)
    assert [r["result"] for r in results] == ["no result (no compiled module to inventory axioms from)"] * 2
    assert corrected.overall_result(results).startswith("no result")


# ---- the planted overwrites of every trusted output -------------------------------------------------------------------------


def plant(kind, out_dir, name, victim):
    target = out_dir / name
    if kind == "symlink":
        os.symlink(victim, target)
    elif kind == "hardlink":
        os.link(victim, target)
    elif kind == "directory":
        target.mkdir()
    else:
        raise AssertionError(kind)


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "directory"])
@pytest.mark.parametrize("name", corrected.OUT_FILES)
def test_a_planted_overwrite_of_a_trusted_output_is_refused_and_the_victim_is_untouched(root, monkeypatch, name, kind):
    out_dir = root / "reconstruct" / "out"
    victim = root / "victim.txt"
    victim.write_bytes(b"VICTIM")
    plant(kind, out_dir, name, victim)
    assert run_main(root, monkeypatch, canned()) == 7
    assert victim.read_bytes() == b"VICTIM"
    entry = out_dir / name  # the planted entry itself is left as planted: nothing was written through or over it
    assert {"symlink": entry.is_symlink(), "hardlink": os.stat(entry).st_nlink == 2, "directory": entry.is_dir()}[kind]
    if name != "corrected.json":
        assert not (out_dir / "corrected.json").exists()  # a refused log leaves no binding


@pytest.mark.parametrize("name", corrected.OUT_FILES)
def test_a_symlinked_output_directory_is_refused_and_its_target_untouched(root, monkeypatch, name):
    out_dir = root / "reconstruct" / "out"
    elsewhere = root / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / name).write_bytes(b"VICTIM")
    shutil.rmtree(out_dir)
    os.symlink(elsewhere, out_dir)
    assert run_main(root, monkeypatch, canned()) == 7
    assert sorted(p.name for p in elsewhere.iterdir()) == [name]
    assert (elsewhere / name).read_bytes() == b"VICTIM"


def test_a_refused_log_leaves_no_new_binding(root, monkeypatch):
    out_dir = root / "reconstruct" / "out"
    victim = root / "victim.txt"
    victim.write_bytes(b"VICTIM")
    assert run_main(root, monkeypatch, canned()) == 0
    good = (out_dir / "corrected.json").read_bytes()
    (out_dir / "corrected.lean1.jsonl").unlink()
    os.symlink(victim, out_dir / "corrected.lean1.jsonl")
    assert run_main(root, monkeypatch, canned(result_for=["corrected_check"])) == 7
    assert (out_dir / "corrected.json").read_bytes() == good  # the refused run wrote no new binding (the old one is untouched)
    assert victim.read_bytes() == b"VICTIM"


def test_a_symlink_in_the_scratch_directory_is_refused_by_the_reading_code(tmp_path):
    victim_file = tmp_path / "victim"
    victim_file.write_bytes(b"VICTIM")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    os.symlink(victim_file, scratch / "lean1.rc")
    with pytest.raises(rt.Unsafe):
        rt._safe_read(scratch, "lean1.rc")
