"""THROWAWAY SPIKE (S0/WP23-U8): tests for the failure runner (R19). Written before the runner.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --offline --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_failures.py

What is here and what is not:
- The cheap rows (2, 3, 5, 6, 7, 8, 9 and the tenth case) are run for real: a clean control (green) and the injected defect (red).
- Rows 1 and 4 start containers in the real runner; here only their verdict logic is exercised, on data (the delivered clean
  records, which must NOT be read as caught, and the recorded defective shapes, which must be). `run.sh failures` runs Lean.
- Every row is also tried against a stand-in for its defence that does not defend: the row must then read "not triggered", never
  "caught" (a test that cannot fail is not a test).
- A runner variant built to ignore one defect exits non-zero, for each of the nine.
"""

import json
import os
import pathlib
import sys

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from failures import rows, run_failures  # noqa: E402

CHEAP = (2, 3, 5, 6, 7, 8, 9)
R19_WORDS = {
    1: ("Abs(x)", "x"),
    2: ("nonnegative assumption", "ingestion"),
    3: ("eagerly simplifying", "relation"),
    4: ("x ≥ 0", "dropped"),
    5: ("unsupported", "AST"),
    6: ("another theorem version", "provenance"),
    7: ("omits a named declaration", "audit"),
    8: ("crashes or times out", "no result"),
    9: ("changed after confirmation", "historical"),
}


@pytest.fixture(scope="module")
def ctx(tmp_path_factory):
    return rows.Context(spike=SPIKE, work=tmp_path_factory.mktemp("work"), lean=False)


def row(n):
    return {r.n: r for r in rows.ROWS}[n]


# ---- the table ---------------------------------------------------------------------------------------------------------


def test_the_table_has_the_nine_recipe_defects_in_order_and_a_tenth_planted_case():
    assert [r.n for r in rows.ROWS] == list(range(1, 10))
    assert rows.TENTH.n == 10
    for r in rows.ROWS:
        assert all(word in (r.defect + " " + r.expected) for word in R19_WORDS[r.n]), (r.n, r.defect, r.expected)
        assert r.cites.strip(), f"row {r.n} cites no existing test, fixture or record"
    assert "not injected" in rows.TENTH.defect.lower()


def test_the_rows_only_cite_files_that_exist():
    for r in list(rows.ROWS) + [rows.TENTH]:
        for path in r.cited_paths:
            assert (SPIKE / path).exists(), f"row {r.n} cites {path}, which does not exist"


# ---- the cheap rows are caught, with a green control -------------------------------------------------------------------


@pytest.mark.parametrize("n", CHEAP)
def test_the_defect_is_red_when_injected_and_green_without_it(ctx, n):
    got = run_failures.evaluate(row(n), ctx)
    assert got["clean"]["fired"] is False, got["clean"]["observed"]
    assert got["injected"]["fired"] is True, got["injected"]["observed"]
    assert got["result"] == "caught"
    assert got["clean"]["observed"] and got["injected"]["observed"]


def test_the_tenth_case_injects_nothing_and_reads_not_triggered(ctx):
    got = run_failures.evaluate(rows.TENTH, ctx)
    assert got["result"] == "not triggered"
    assert got["clean"]["fired"] is False and got["injected"]["fired"] is False


@pytest.mark.parametrize("n", CHEAP)
def test_a_runner_variant_built_to_ignore_one_defect_reads_not_triggered(ctx, n):
    got = run_failures.evaluate(row(n), ctx, ignore=True)
    assert got["result"] == "not triggered"
    assert "ignored" in got["injected"]["observed"]


def test_the_observations_are_the_expected_ones(ctx):
    assert "initial domain was altered" in run_failures.evaluate(row(2), ctx)["injected"]["observed"]
    assert "True" in run_failures.evaluate(row(3), ctx)["injected"]["observed"]
    obs5 = run_failures.evaluate(row(5), ctx)["injected"]["observed"]
    assert "sin" in obs5 and "Lambda" in obs5 and "function" in obs5 and "no Lean text" in obs5
    assert "source_pin" in run_failures.evaluate(row(6), ctx)["injected"]["observed"]
    obs7 = run_failures.evaluate(row(7), ctx)["injected"]["observed"]
    assert "not a member of the export" in obs7 and "not established" in obs7
    obs8 = run_failures.evaluate(row(8), ctx)["injected"]["observed"]
    assert "crashed" in obs8 and "timed out" in obs8 and "no result" in obs8
    obs9 = run_failures.evaluate(row(9), ctx)["injected"]["observed"]
    assert "not confirmed" in obs9 and "history" in obs9


# ---- each probe reads "not triggered" against a defence that does not defend ---------------------------------------------


def test_row1_a_clean_round_trip_is_not_read_as_the_broken_mapping_rejected():
    doc = json.loads((SPIKE / "reconstruct/out/roundtrip.json").read_text())
    text = (SPIKE / "reconstruct/out/Roundtrip.lean").read_text()
    assert rows.probe_abs_mapping(0, doc, text).fired is False
    assert rows.probe_abs_mapping(1, doc, text).fired is False  # an exit code alone is not the observation


def test_row1_the_recorded_defective_shape_is_read_as_caught():
    doc = json.loads((SPIKE / "reconstruct/out/roundtrip.json").read_text())
    text = (SPIKE / "reconstruct/out/Roundtrip.lean").read_text()
    for t in doc["theorems"]:
        if t["name"] in ("abs_semantics", "roundtrip"):
            t["result"] = "rejected"
    doc["overall"] = "fail"
    bad_text = text.replace("|x| = (if 0 ≤ x then x else -x) :=", "|x| = x :=")
    assert rows.ABS_AS_X in bad_text, "the fixture must contain the mutated operator statement"
    assert rows.probe_abs_mapping(1, doc, bad_text).fired is True
    # the same shape with the -3 refutation no longer accepted is not the expected observation
    for t in doc["theorems"]:
        if t["name"] == "broken_mapping_refuted":
            t["result"] = "rejected"
    assert rows.probe_abs_mapping(1, doc, bad_text).fired is False


def test_row2_an_opening_that_does_not_refuse_is_not_caught(ctx):
    planted = lambda record, pin: {"state": "established", "domain": "all real numbers", "control": {"input": "-3"}}  # noqa: E731
    altered = rows.make_altered_record(ctx.work / "row2-planted")  # the record with 0 <= x assigned at ingestion
    obs = rows.probe_domain_altered(altered, ctx.spike / "lean/captures/source-pin.txt", build_open=planted)
    assert obs.fired is False
    assert rows.probe_domain_altered(altered, ctx.spike / "lean/captures/source-pin.txt").fired is True  # the real defence


def test_row2_the_literal_nonnegative_symbol_is_caught_and_a_non_defending_opening_is_not(ctx):
    pin = ctx.spike / "lean/captures/source-pin.txt"
    obs = rows.probe_nonnegative_symbol(pin)
    assert obs.fired is True and obs.facts["symbol_is_nonnegative"] is True  # the defect really was in, and the opening refused it
    planted = lambda record, pin: {"state": "established", "domain": "all real numbers", "control": {"input": "-3"}}  # noqa: E731
    assert rows.probe_nonnegative_symbol(pin, build_open=planted).fired is False
    import loader

    assert loader.Symbol.__module__.startswith("sympy")  # the in-process plant was restored


def test_row2_inject_runs_the_literal_defect_and_is_caught(ctx):
    obs = rows.row2_inject(ctx)
    assert obs.fired is True
    assert obs.facts["symbol_is_nonnegative"] is True  # the literal defect (a nonnegative symbol) was the one injected
    assert "SymbolAssumptionError" in obs.observed  # and the loader's refusal of it is what was observed


def test_row2_inject_needs_both_forms_refused(ctx, monkeypatch):
    real = rows.probe_domain_altered

    def lax_on_the_hypothesis_form(record_path, pin_path, build_open=None):
        obs = real(record_path, pin_path, build_open)
        if pathlib.Path(record_path) != SPIKE / rows.RECORD:  # the altered record: a stand-in that does not refuse it
            return rows.Obs(False, "the opening stands (no refusal)", {})
        return obs

    monkeypatch.setattr(rows, "probe_domain_altered", lax_on_the_hypothesis_form)
    assert rows.row2_inject(ctx).fired is False


def test_row3_a_loader_that_does_not_guard_is_not_caught(ctx):
    record = json.loads((SPIKE / "reflect/out/reflection.json").read_text())
    assert rows.probe_eager_simplify(lambda rec: object(), record).fired is False


def test_row4_the_delivered_clean_results_are_not_read_as_a_dropped_hypothesis():
    from intent import status

    results = json.loads((SPIKE / "lean/captures/results.json").read_text())
    paths = status.Paths.under(SPIKE)
    formal = {n: status.declaration_formal(paths, n) for n in ("cancellation", "unrestricted_false")}
    obs = rows.probe_dropped_hypothesis(results, formal)
    assert obs.fired is False
    assert formal["cancellation"]["state"] == "established"


def test_row4_a_rejected_cancellation_with_the_negation_checked_is_read_as_caught():
    results = json.loads((SPIKE / "lean/captures/results.json").read_text())
    for d in results["declarations"]:
        if d["name"] == "cancellation":
            d["result"] = "rejected"
            d["exit_code"] = 1
        elif d["name"] in ("magnitude", "negative_counterexample"):
            d["result"] = "could not run or no result"  # PM return 1 (item 2): a rejected cancellation is the module's rejection, see _dropped_shape
    for f in results["files"]:
        if f["file"] == "SignLoss/Claims.lean":
            f["outcome"] = "rejected"
    fake = {
        "cancellation": {"state": "not established", "routes": {"a": "rejected", "b": "rejected"}, "text": "not established"},
        "unrestricted_false": {"state": "not established", "routes": {"a": "accepted", "b": "rejected"}, "text": "not established"},
    }
    assert rows.probe_dropped_hypothesis(results, fake).fired is True
    # a record that words the unrestricted claim "proved" is never the expected observation
    results["claims"][0]["status"] = "proved"
    assert rows.probe_dropped_hypothesis(results, fake).fired is False


def _dropped_shape(cancellation="rejected", others="could not run or no result", claims_file="rejected"):
    """The shape of the delivered failures/out/row4-injected-results.json, with one part changed."""
    results = json.loads((SPIKE / "failures/out/row4-injected-results.json").read_text())
    for d in results["declarations"]:
        if d["name"] == "cancellation":
            d["result"] = cancellation
        elif d["name"] in ("magnitude", "negative_counterexample"):
            d["result"] = others
    for f in results["files"]:
        if f["file"] == "SignLoss/Claims.lean":
            f["outcome"] = claims_file
    return results


_FORMAL_NOT_ESTABLISHED = {
    "cancellation": {"state": "not established", "routes": {"a": "rejected", "b": "rejected"}, "text": "not established"},
    "unrestricted_false": {"state": "not established", "routes": {"a": "accepted", "b": "rejected"}, "text": "not established"},
}


def test_row4_the_delivered_injected_shape_is_caught():
    assert rows.probe_dropped_hypothesis(_dropped_shape(), _FORMAL_NOT_ESTABLISHED).fired is True


@pytest.mark.parametrize(
    "cancellation",
    ["could not run or no result", "no result", "timeout", "crash", "rejected (statement mismatch)", "rejected (axiom outside the allowlist: sorryAx)", None],
)
def test_row4_anything_but_exactly_rejected_for_cancellation_is_not_caught(cancellation):
    """`no result` (a lake or Claims-module failure, a timeout, a crash) says nothing about the dropped hypothesis: it is never `caught`."""
    results = _dropped_shape(cancellation=cancellation)
    if cancellation is None:
        results["declarations"] = [d for d in results["declarations"] if d["name"] != "cancellation"]
    assert rows.probe_dropped_hypothesis(results, _FORMAL_NOT_ESTABLISHED).fired is False


def test_row4_a_whole_module_failure_is_not_the_cancellations_own_rejection():
    """Every Claims declaration reading `no result` while the file is not rejected (a lake or toolchain failure), or every one
    `rejected` (the errors are not in cancellation's own range), is not the expected observation."""
    assert rows.probe_dropped_hypothesis(_dropped_shape(claims_file="no result"), _FORMAL_NOT_ESTABLISHED).fired is False
    assert rows.probe_dropped_hypothesis(_dropped_shape(claims_file="accepted"), _FORMAL_NOT_ESTABLISHED).fired is False
    assert rows.probe_dropped_hypothesis(_dropped_shape(others="rejected"), _FORMAL_NOT_ESTABLISHED).fired is False


def test_row4_a_could_not_run_shape_reads_not_triggered_through_the_runner(ctx):
    results = _dropped_shape(cancellation="could not run or no result", claims_file="no result")
    planted = rows.Row(98, "planted", "d", "e", "c", (), clean=lambda c: rows.Obs(False, "ok"),
                       inject=lambda c: rows.probe_dropped_hypothesis(results, _FORMAL_NOT_ESTABLISHED))
    assert run_failures.evaluate(planted, ctx)["result"] == "not triggered"


def test_row3_any_exception_is_not_the_structure_guard_firing():
    record = json.loads((SPIKE / "reflect/out/reflection.json").read_text())

    def crashes(rec):
        raise ValueError("the loader fell over for another reason")

    with pytest.raises(ValueError):
        rows.probe_eager_simplify(crashes, record)  # never turned into `fired`
    planted = rows.Row(97, "planted", "d", "e", "c", (), clean=lambda c: rows.Obs(False, "ok"), inject=lambda c: rows.probe_eager_simplify(crashes, record))
    got = run_failures.evaluate(planted, rows.Context(spike=SPIKE, work=pathlib.Path("."), lean=False))
    assert got["result"].startswith("no result (") and "ValueError" in got["result"]


def test_row3_the_guard_refusing_for_another_reason_is_not_the_relation_collapsing():
    record = json.loads((SPIKE / "reflect/out/reflection.json").read_text())

    class ReflectionGuardError(Exception):
        pass

    def refuses(rec):
        raise ReflectionGuardError("the record names an unsupported node 'Lambda'")

    assert rows.probe_eager_simplify(refuses, record).fired is False


def test_row3_the_real_collapse_message_is_caught():
    record = json.loads((SPIKE / "reflect/out/reflection.json").read_text())

    class ReflectionGuardError(Exception):
        pass

    def collapses(rec):
        raise ReflectionGuardError("the relation collapsed to True: the claim was evaluated away (True)")

    assert rows.probe_eager_simplify(collapses, record).fired is True


@pytest.mark.parametrize("problem", ["explore/out/curve.svg: sidecar is missing", "rows.json: cannot be read", "rows.json row k=-11: a field is missing", "figure: no provenance"])
def test_row6_a_validator_failing_for_an_unrelated_reason_is_not_caught(ctx, problem):
    planted = ctx.work / "row6-wrong-reason"
    assert rows.probe_foreign_provenance(lambda out, record, pin: [problem], planted, ctx.spike, make=True).fired is False


def test_row6_a_problem_naming_the_row_and_source_pin_is_caught(ctx):
    planted = ctx.work / "row6-right-reason"
    problem = "rows.json row k=-11: provenance field source_pin names '000', the current one is 'abc'"
    assert rows.probe_foreign_provenance(lambda out, record, pin: [problem], planted, ctx.spike, make=True).fired is True


@pytest.mark.parametrize(
    "formal_cause, audit_cause",
    [
        ("the checker crashed", "the checker timed out after 1 s"),  # the crash names no cause
        ("the checker crashed: ValueError: something else", "the checker timed out after 1 s"),  # a different cause
        ("the checker crashed: RuntimeError: simulated checker crash", "the checker failed"),  # no timeout
        ("no cause given", "no cause given"),
    ],
)
def test_row8_a_no_result_with_a_different_or_missing_cause_is_not_caught(formal_cause, audit_cause):
    def other(paths, checkers=None, timeout=1.0):
        causes = {"formal": formal_cause, "audit": audit_cause}
        return [{"key": k, "state": "no result", "text": "no result", "cause": causes.get(k)} for k in ("formal", "audit", "roundtrip", "simulation", "intent")]

    assert rows.probe_checker_no_result(SPIKE, compute_all=other).fired is False


def test_row5_a_compiler_that_guesses_is_not_caught():
    import compiler

    x = __import__("sympy").Symbol("x", real=True)
    guessing = lambda relation, variables: compiler.Compiled("def reconstructed (x : ℝ) : Prop := (0 : ℝ) = x")  # noqa: E731
    assert rows.probe_unsupported(guessing, x).fired is False


def test_row6_a_validator_that_accepts_everything_is_not_caught(ctx):
    planted = ctx.work / "row6-planted"
    assert rows.probe_foreign_provenance(lambda out, record, pin: [], planted, ctx.spike, make=True).fired is False


def test_row7_a_report_that_covers_the_omitted_declaration_is_not_caught(ctx):
    def covers_everything(rec):
        return {
            "result": "pass",
            "declarations": [{"name": n, "result": "accepted", "reasons": [], "member": True} for n in rec["names"]],
            "formal_status": {"route_b_replay": "accepted"},
        }

    assert rows.probe_omitted_declaration(ctx.work / "row7-planted", build_report=covers_everything, omit=True).fired is False


def test_row8_a_checker_that_hides_a_crash_is_not_caught(ctx):
    def swallowing(paths, checkers=None, timeout=1.0):
        return [{"key": k, "state": "established", "text": "checked", "cause": None} for k in ("formal", "audit", "roundtrip", "simulation", "intent")]

    assert rows.probe_checker_no_result(ctx.spike, compute_all=swallowing).fired is False


def test_row9_a_status_that_ignores_the_change_is_not_caught(ctx):
    obs = rows.probe_claim_changed(ctx.work / "row9-planted", change=True, intent_status=lambda paths, claim=None: {"state": "confirmed", "history": [{"matches_current": True}]})
    assert obs.fired is False


# ---- the runner -------------------------------------------------------------------------------------------------------


def test_a_partial_run_prints_rows_exits_by_the_selected_rows_and_writes_nothing(tmp_path, capsys):
    before = sorted(p.name for p in (SPIKE / "failures" / "out").glob("*")) if (SPIKE / "failures" / "out").exists() else []
    rc = run_failures.main(["--rows", "2,3,10", "--work", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "PARTIAL RUN" in out and "not a delivery result" in out
    assert out.count("caught") >= 2 and "not triggered" in out
    after = sorted(p.name for p in (SPIKE / "failures" / "out").glob("*")) if (SPIKE / "failures" / "out").exists() else []
    assert before == after


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6, 7, 8, 9])
def test_a_runner_variant_built_to_ignore_one_defect_exits_non_zero(tmp_path, capsys, n):
    rc = run_failures.main(["--rows", str(n), "--ignore", str(n), "--work", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc != 0
    assert "not triggered" in out and "ignored" in out


def test_ignore_needs_a_real_row():
    with pytest.raises(SystemExit):
        run_failures.main(["--ignore", "11"])


def test_the_exit_code_is_zero_only_when_all_nine_are_caught_and_the_tenth_is_not_triggered():
    nine = [{"n": n, "result": "caught"} for n in range(1, 10)]
    tenth = {"n": 10, "result": "not triggered"}
    assert run_failures.verdict_ok(nine + [tenth]) is True
    assert run_failures.verdict_ok(nine[:-1] + [{"n": 9, "result": "not triggered"}, tenth]) is False
    assert run_failures.verdict_ok(nine + [{"n": 10, "result": "caught"}]) is False
    assert run_failures.verdict_ok(nine[:-1] + [{"n": 9, "result": "no result (docker is not available)"}, tenth]) is False
    assert run_failures.verdict_ok(nine[:-1] + [{"n": 9, "result": "false alarm"}, tenth]) is False


def test_a_result_set_missing_a_row_never_reads_as_a_pass():
    full = [{"n": n, "result": "caught"} for n in range(1, 10)] + [{"n": 10, "result": "not triggered"}]
    assert run_failures.verdict_ok(full) is True
    for missing in range(1, 11):
        assert run_failures.verdict_ok([r for r in full if r["n"] != missing]) is False, missing
    assert run_failures.verdict_ok([]) is False


def test_the_document_states_its_caveats_and_what_all_nine_caught_covers():
    results = [{"n": n, "key": "k", "defect": "d", "expected": "e", "cites": "c", "clean": {}, "injected": {}, "result": "caught"} for n in range(1, 10)]
    results.append({"n": 10, "key": "k", "defect": "d", "expected": "e", "cites": "c", "clean": {}, "injected": {}, "result": "not triggered"})
    doc = run_failures.build_document(results, {})
    text = " ".join(doc["caveats"])
    assert "rows 1 and 4" in text.lower() and "route (a)" in text and "P2" in text
    assert "F2" in text and "U10" in text
    assert "only the nine rows as worded" in doc["all_nine_caught_means"]
    assert "not" in doc["all_nine_caught_means"] and "recipe" in doc["all_nine_caught_means"]


def test_a_false_alarm_is_named_when_the_guard_fires_on_the_clean_system(ctx, monkeypatch):
    def always(*args, **kwargs):
        return rows.Obs(True, "fired")

    planted = rows.Row(99, "planted", "d", "e", "c", (), clean=always, inject=always)
    assert run_failures.evaluate(planted, ctx)["result"] == "false alarm"


def test_a_probe_that_raises_is_no_result_with_its_cause(ctx):
    def boom(*args, **kwargs):
        raise RuntimeError("docker is not available")

    planted = rows.Row(99, "planted", "d", "e", "c", (), clean=lambda c: rows.Obs(False, "ok"), inject=boom)
    got = run_failures.evaluate(planted, ctx)
    assert got["result"].startswith("no result (") and "docker is not available" in got["result"]


def test_the_delivered_store_is_not_touched_by_the_cheap_rows(ctx):
    store = SPIKE / "intent" / "store"
    before = sorted(str(p.relative_to(store)) for p in store.rglob("*"))
    run_failures.evaluate(row(9), ctx)
    run_failures.evaluate(rows.TENTH, ctx)
    assert sorted(str(p.relative_to(store)) for p in store.rglob("*")) == before


# ---- the delivered results (produced by `run.sh failures`; red until it has run) ------------------------------------------


def test_the_delivered_results_say_nine_caught_and_the_tenth_not_triggered():
    path = SPIKE / "failures" / "out" / "results.json"
    assert path.is_file(), "failures/out/results.json has not been generated: run `run.sh failures`"
    doc = json.loads(path.read_text())
    assert doc["schema"] == "s0-wp23-failures-1"
    assert "desk and builder evidence, never counted toward R-30 or the user tests" in doc["label"]
    assert [r["n"] for r in doc["rows"]] == list(range(1, 11))
    assert [r["result"] for r in doc["rows"][:9]] == ["caught"] * 9
    assert doc["rows"][9]["result"] == "not triggered"
    assert doc["all_nine_caught"] is True and doc["tenth_not_triggered"] is True
    for r in doc["rows"]:
        assert r["clean"]["fired"] is False
    assert all(r["injected"]["fired"] for r in doc["rows"][:9]) and doc["rows"][9]["injected"]["fired"] is False


def test_the_delivered_copied_out_files_match_their_recorded_hashes():
    import hashlib

    doc = json.loads((SPIKE / "failures" / "out" / "results.json").read_text())
    assert set(doc["copied_out"]) == {"row1-injected-Roundtrip.lean", "row4-injected-results.json"}
    for name, sha in doc["copied_out"].items():
        path = SPIKE / "failures" / "out" / name
        assert path.is_file() and not path.is_symlink() and os.lstat(path).st_nlink == 1
        assert hashlib.sha256(path.read_bytes()).hexdigest() == sha


def test_the_delivered_row1_file_is_the_mutated_operator_statement_and_row4_is_the_rejected_cancellation():
    lean = (SPIKE / "failures" / "out" / "row1-injected-Roundtrip.lean").read_text()
    assert rows.ABS_AS_X in lean
    results = json.loads((SPIKE / "failures" / "out" / "row4-injected-results.json").read_text())
    by_name = {d["name"]: d for d in results["declarations"]}
    assert by_name["cancellation"]["result"] != "accepted"
    assert by_name["unrestricted_false"]["result"] == "accepted"
    assert results["claims"][0]["status"] == "refuted (negation checked)"
    assert "proved" not in json.dumps(results["claims"])
