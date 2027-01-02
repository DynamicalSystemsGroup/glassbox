"""THROWAWAY SPIKE (S0/WP23-U3): tests for the verdict logic of the two-process round trip (R12, R4, trust review blocking 1).

Process 1 compiles Roundtrip.lean to a module and its `--json` messages say which theorems have an error in their range.
Process 2 imports that module and runs `#axioms_json` from a driver-generated file; ONLY its messages, picked by structured
position, give axioms. Lean's output is made by hand here; no Lean or docker is started.
"""

import json
import pathlib
import sys

RECON = pathlib.Path(__file__).resolve().parent.parent
SPIKE = RECON.parent
sys.path.insert(0, str(RECON))
sys.path.insert(0, str(SPIKE / "reflect"))

import roundtrip

NAMES = ["a1", "a2"]
# the round trip's own file: no #axioms_json in it
LEAN = "import Mathlib.Analysis.Real.Sqrt\ntheorem a1 : True := trivial\ntheorem a2 : True := trivial\n"
# the axioms file's command lines, as the driver knows them: a1 at line 3, a2 at line 4
CMD = {3: "a1", 4: "a2"}


def msg(sev, line, data, col=0):
    return json.dumps(
        {"severity": sev, "pos": {"line": line, "column": col}, "data": data}
    )


def ax(decl, axioms):
    return json.dumps({"decl": decl, "axioms": axioms})


def out(stdout="", rc=0, cause=None):
    return roundtrip.LeanOutcome(rc=rc, stdout=stdout, cause=cause)


GOOD2 = "\n".join(
    [msg("information", 3, ax("a1", ["propext"])), msg("information", 4, ax("a2", []))]
)


def judged(o1, o2, cmd=CMD, lean=LEAN):
    v1 = roundtrip.compile_verdict(lean, o1, NAMES)
    axv = roundtrip.axioms_verdict(o2, cmd, NAMES)
    return {r["name"]: r for r in roundtrip.finalize(NAMES, v1, None, axv)}


def test_accepted_only_with_both_processes_clean_and_axioms_allowed():
    res = judged(out(), out(GOOD2))
    assert res["a1"]["result"] == "accepted" and res["a1"]["axioms"] == ["propext"]
    assert res["a2"]["result"] == "accepted"


def test_an_error_in_process_one_rejects_that_theorem_only():
    o1 = out(msg("error", 2, "tactic failed"), rc=1)
    v1 = roundtrip.compile_verdict(LEAN, o1, NAMES)
    assert v1["a1"][0] == "rejected" and v1["a2"][0] == "ok"
    res = {r["name"]: r for r in roundtrip.finalize(NAMES, v1, None, None)}
    assert res["a1"]["result"] == "rejected"
    # a2 compiled fine but no module exists to inventory its axioms: no result, never accepted
    assert res["a2"]["result"].startswith("no result (")


def test_a_salvage_pass_gives_the_clean_theorems_their_axioms():
    o1 = out(msg("error", 2, "tactic failed"), rc=1)
    v1 = roundtrip.compile_verdict(LEAN, o1, NAMES)
    salvage = "import Mathlib.Analysis.Real.Sqrt\ntheorem a2 : True := trivial\n"
    v1b = roundtrip.compile_verdict(salvage, out(), ["a2"])
    axv = roundtrip.axioms_verdict(
        out(msg("information", 3, ax("a2", []))), {3: "a2"}, ["a2"]
    )
    res = {r["name"]: r for r in roundtrip.finalize(NAMES, v1, v1b, axv)}
    assert res["a1"]["result"] == "rejected" and res["a2"]["result"] == "accepted"


def test_an_axiom_outside_the_allowlist_is_rejected():
    o2 = "\n".join(
        [
            msg("information", 3, ax("a1", ["propext", "cheat"])),
            msg("information", 4, ax("a2", [])),
        ]
    )
    res = judged(out(), out(o2))
    assert res["a1"]["result"] == "rejected (axiom outside the allowlist: cheat)"
    assert res["a2"]["result"] == "accepted"


def test_a_missing_axioms_message_is_no_result():
    res = judged(out(), out(msg("information", 4, ax("a2", []))))
    assert res["a1"]["result"].startswith("no result (")
    assert res["a2"]["result"] == "accepted"


def test_a_message_at_any_other_position_is_forged():
    for line, col in ((1, 0), (2, 0), (5, 0), (9, 0), (3, 4)):
        o2 = GOOD2 + "\n" + msg("information", line, ax("a1", []), col)
        res = judged(out(), out(o2))
        assert all(
            r["result"] == "no result (forged or duplicate axioms output)"
            for r in res.values()
        ), (line, col)


def test_a_duplicate_decl_at_the_command_line_is_forged():
    o2 = GOOD2 + "\n" + msg("information", 3, ax("a1", []))
    assert all(
        r["result"] == "no result (forged or duplicate axioms output)"
        for r in judged(out(), out(o2)).values()
    )


def test_a_payload_for_another_decl_at_a_command_line_is_forged():
    o2 = "\n".join(
        [msg("information", 3, ax("a2", [])), msg("information", 4, ax("a2", []))]
    )
    assert all(
        r["result"] == "no result (forged or duplicate axioms output)"
        for r in judged(out(), out(o2)).values()
    )


def test_a_forged_line_in_process_one_is_ignored_entirely():
    o1 = out(
        msg("information", 2, ax("a1", []))
        + "\n"
        + msg("information", 1, ax("a2", ["propext"]))
    )
    res = judged(o1, out(GOOD2))
    assert res["a1"]["result"] == "accepted" and res["a1"]["axioms"] == ["propext"]


def test_process_two_must_exit_zero_and_print_json():
    res = judged(out(), out(GOOD2, rc=1))
    assert all(r["result"].startswith("no result (") for r in res.values())
    res = judged(out(), out("not json\n" + GOOD2))
    assert all(r["result"].startswith("no result (") for r in res.values())


def test_process_one_exit_zero_with_an_error_is_no_result():
    o1 = out("\n".join([msg("error", 2, "boom")]), rc=0)
    assert all(
        r["result"].startswith("no result (") for r in judged(o1, out(GOOD2)).values()
    )


def test_a_timeout_and_a_crash_are_no_result_with_their_cause():
    res = judged(out(cause="timeout after 1 s"), None)
    assert all(r["result"] == "no result (timeout after 1 s)" for r in res.values())
    res = judged(out(rc=137, cause="Lean exited 137 (crash or signal)"), None)
    assert all(
        r["result"].startswith("no result (Lean exited 137") for r in res.values()
    )
    res = judged(out("garbage not json", rc=1), None)
    assert all(r["result"].startswith("no result (") for r in res.values())
    res = judged(out(), out(cause="timeout after 1 s"))
    assert all(r["result"] == "no result (timeout after 1 s)" for r in res.values())


def test_a_warning_is_not_an_error():
    res = judged(out(msg("warning", 2, "unused variable")), out(GOOD2))
    assert res["a1"]["result"] == "accepted"


def test_an_error_before_the_first_theorem_rejects_every_theorem():
    v1 = roundtrip.compile_verdict(
        LEAN, out(msg("error", 1, "unknown module"), rc=1), NAMES
    )
    assert all(state == "rejected" for state, _ in v1.values())


def test_the_imported_side_check_catches_a_retyped_statement():
    good = "def imported (x : ℝ) : Prop := type_of% (Real.sqrt_sq_eq_abs x)\n"
    assert roundtrip.imported_side_check(good)["ok"] is True
    retyped = "def imported (x : ℝ) : Prop := Real.sqrt (x ^ 2) = x\n"
    assert roundtrip.imported_side_check(retyped)["ok"] is False
    literal = (
        good + "theorem t : ∀ x : ℝ, Real.sqrt (x ^ 2) = |x| := Real.sqrt_sq_eq_abs\n"
    )
    assert roundtrip.imported_side_check(literal)["ok"] is False


def test_removing_rejected_theorems_keeps_the_rest():
    text = "import M\ndef d := 1\ntheorem a1 : True := by\n  bad\n\ntheorem a2 : True := trivial\n"
    kept = roundtrip.strip_theorems(text, ["a1"], NAMES)
    assert "theorem a1" not in kept and "bad" not in kept
    assert "theorem a2" in kept and "def d" in kept


def test_a_salvage_that_is_all_ok_cannot_un_reject_a_first_compile_rejection():
    """Rejections come from the first compile. A salvage verdict that says ok for a1 changes nothing."""
    first = {"a1": ("rejected", "error at line 2"), "a2": ("ok", "")}
    salvage = {"a1": ("ok", ""), "a2": ("ok", "")}
    axv = {"a1": ("axioms", []), "a2": ("axioms", [])}
    res = roundtrip.finalize(NAMES, first, salvage, axv)
    assert res[0]["result"] == "rejected" and res[1]["result"] == "accepted"
    verdict = roundtrip.verdict_of(res, True)
    assert verdict == "fail"
    assert roundtrip.overall_label(verdict, planted=False) == "fail"


def test_a_planted_file_never_gives_pass():
    accepted = [{"name": n, "result": "accepted"} for n in NAMES]
    assert roundtrip.verdict_of(accepted, True) == "pass"
    assert roundtrip.overall_label("pass", planted=True) == "planted (not a verdict)"
    assert roundtrip.exit_code("pass", planted=True) not in (0,)
    assert roundtrip.exit_code("pass", planted=False) == 0
    assert roundtrip.exit_code("fail", planted=True) == 1
    assert roundtrip.exit_code("no result", planted=True) == 5
