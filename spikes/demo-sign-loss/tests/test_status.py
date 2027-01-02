"""THROWAWAY SPIKE (S0/WP23-U5): tests for the five statuses (R15). Written before the code.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_status.py
Nothing here starts Lean or a container. Every mutation is made on a copy of the records in a temporary directory.
"""

import copy
import json
import os
import pathlib
import shutil
import sys
import threading

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from intent import labels, run_intent, safeio, status  # noqa: E402

# every record the statuses (and the intent baseline) can read, relative to the spike root
EVIDENCE = (
    "lean/captures/results.json",
    "audit/report.json",
    "audit/comparator.json",
    "reconstruct/out/roundtrip.json",
    "reconstruct/out/Roundtrip.lean",
    "explore/out/rows.json",
    "reflect/out/magnitude.json",
    "reflect/out/cancellation.json",
    "reflect/out/reflection.json",
    "intent/designated_user.json",
    # the sources and pins the host re-hashes and compares (freshness, pins)
    "lean/SignLoss/Claims.lean",
    "lean/SignLoss/Refutation.lean",
    "lean/inside/statements.sh",
    "lean/lean-toolchain",
    "lean/lake-manifest.json",
    "lean/captures/source-pin.txt",
)
KEYS = list(labels.STATUS_KEYS)


@pytest.fixture
def scratch(tmp_path):
    """A copy of the records under a temporary root, with the same layout as the spike."""
    for rel in EVIDENCE:
        dest = tmp_path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SPIKE / rel, dest)
    return status.Paths.under(tmp_path)


def edit(path, fn):
    data = json.loads(pathlib.Path(path).read_text())
    fn(data)
    pathlib.Path(path).write_text(json.dumps(data, indent=1))


def by_key(statuses):
    return {s["key"]: s for s in statuses}


def test_five_statuses_in_order_with_titles(scratch):
    got = status.compute_all(scratch)
    assert [s["key"] for s in got] == KEYS
    assert [s["title"] for s in got] == [labels.STATUS_TITLES[k] for k in KEYS]
    for s in got:
        assert s["state"] in {
            labels.ESTABLISHED,
            labels.NOT_ESTABLISHED,
            labels.NO_RESULT,
            labels.PENDING,
            labels.NOT_CONFIRMED,
            labels.CONFIRMED,
        }


def test_delivered_records_give_four_established_and_intent_pending():
    got = by_key(status.compute_all(status.Paths.under(SPIKE)))
    for key in ("formal", "audit", "roundtrip", "simulation"):
        assert got[key]["state"] == labels.ESTABLISHED, got[key]
    assert got["intent"]["state"] == labels.PENDING
    assert got["intent"]["text"].startswith("pending")


def test_each_route_is_named_for_each_declaration(scratch):
    formal = status.formal_status(scratch)
    rows = {r["name"]: r for r in formal["declarations"]}
    assert {"magnitude", "negative_counterexample", "cancellation", "unrestricted_false"} <= set(rows)
    for r in rows.values():
        assert r["routes"] == {"a": "accepted", "b": "accepted"}
        assert r["state"] == labels.ESTABLISHED


def test_unrestricted_cancellation_is_refuted_never_proved(scratch):
    formal = status.formal_status(scratch)
    row = {r["name"]: r for r in formal["declarations"]}["unrestricted_false"]
    assert row["text"] == "refuted (negation checked)"
    for r in formal["declarations"]:
        assert "proved" not in r["text"].lower(), r
    assert "proved" not in formal["text"].lower()


def test_a_record_that_says_proved_for_the_refutation_is_refused(scratch):
    def plant(d):
        d["claims"][0]["status"] = "proved"

    edit(scratch.results, plant)
    formal = status.formal_status(scratch)
    row = {r["name"]: r for r in formal["declarations"]}["unrestricted_false"]
    assert row["state"] == labels.NOT_ESTABLISHED
    assert "proved" not in row["text"].lower()
    assert formal["state"] == labels.NOT_ESTABLISHED


def test_route_b_rejection_or_absence_is_not_established(scratch):
    def plant(d):
        d["declarations"] = [x for x in d["declarations"] if x["name"] != "cancellation"]

    edit(scratch.report, plant)
    row = {r["name"]: r for r in status.formal_status(scratch)["declarations"]}["cancellation"]
    assert row["state"] == labels.NOT_ESTABLISHED
    assert "route (b)" in row["cause"]


# ---- removal, and independence ------------------------------------------------------------------------------------


@pytest.mark.parametrize("rel", [r for r in EVIDENCE if not r.startswith("reflect/") and not r.startswith("intent/")])
def test_removing_a_file_changes_exactly_the_statuses_that_own_it(scratch, rel):
    """Each status changes only when its own files change; a removed file gives `not established` with the cause."""
    before = by_key(status.compute_all(scratch))
    os.remove(scratch.root / rel)
    after = by_key(status.compute_all(scratch))
    for key in KEYS:
        owns = rel in before[key]["evidence_files"]
        if owns:
            assert after[key]["state"] == labels.NOT_ESTABLISHED, (rel, key, after[key])
            assert after[key]["cause"], (rel, key)
            assert pathlib.Path(rel).name in after[key]["cause"], (rel, key, after[key]["cause"])
        else:
            assert after[key] == before[key], (rel, key)
    assert any(rel in s["evidence_files"] for s in before.values()) or rel.endswith("comparator.json")


def test_comparator_is_in_no_status_evidence_list(scratch):
    for s in status.compute_all(scratch):
        assert "audit/comparator.json" not in s["evidence_files"]


def test_unreadable_evidence_is_not_established_with_the_cause(scratch):
    scratch.rows.write_text("{ this is not json")
    sim = status.simulation_status(scratch)
    assert sim["state"] == labels.NOT_ESTABLISHED
    assert "unreadable" in sim["cause"]


def test_flipping_the_simulation_records_leaves_the_other_four_unchanged(scratch):
    before = by_key(status.compute_all(scratch))

    def flip(d):
        d["rows"][20]["theorem_agrees"] = not d["rows"][20]["theorem_agrees"]

    edit(scratch.rows, flip)
    after = by_key(status.compute_all(scratch))
    assert after["simulation"]["state"] == labels.NOT_ESTABLISHED
    assert after["simulation"] != before["simulation"]
    for key in ("formal", "audit", "roundtrip", "intent"):
        assert after[key] == before[key], key


def test_flipping_the_other_records_leaves_simulation_unchanged(scratch):
    before = by_key(status.compute_all(scratch))
    edit(scratch.report, lambda d: d.update(result="fail"))
    edit(scratch.roundtrip, lambda d: d.update(overall="fail"))
    edit(scratch.results, lambda d: d["declarations"][0].update(result="rejected"))
    after = by_key(status.compute_all(scratch))
    assert after["simulation"] == before["simulation"]
    assert after["intent"] == before["intent"]


def test_simulation_counts_must_match_the_rows(scratch):
    edit(scratch.rows, lambda d: d["counts"].update(theorem_agreements=32))
    sim = status.simulation_status(scratch)
    assert sim["state"] == labels.NOT_ESTABLISHED
    assert "counts" in sim["cause"]


def test_simulation_shows_both_comparisons_and_never_calls_it_a_proof(scratch):
    sim = status.simulation_status(scratch)
    assert sim["state"] == labels.ESTABLISHED
    assert sim["details"]["theorem_agreements"] == {"agree": 33, "of": 33}
    assert sim["details"]["expectation_agreements"] == {"agree": 17, "of": 33}
    assert labels.SIMULATION in [x["text"] for x in sim["labels"]]
    assert labels.SIMULATION not in sim["text"]
    rows = json.loads(scratch.rows.read_text())
    assert {"source": "explore/out/rows.json", "field": "evidence_note", "text": rows["evidence_note"]} in sim["labels"]


# ---- crash and timeout ------------------------------------------------------------------------------------------


def test_a_checker_that_crashes_is_no_result_with_the_cause(scratch):
    def boom(paths):
        raise RuntimeError("checker exploded")

    before = by_key(status.compute_all(scratch))
    got = by_key(status.compute_all(scratch, checkers={"audit": boom}))
    assert got["audit"]["state"] == labels.NO_RESULT
    assert "RuntimeError" in got["audit"]["cause"] and "checker exploded" in got["audit"]["cause"]
    for word in ("proved", "refuted", "false", "refused", "established"):
        assert word not in got["audit"]["text"].replace("not established", "")
    for key in ("formal", "roundtrip", "simulation", "intent"):
        assert got[key] == before[key]


def test_a_checker_that_times_out_is_no_result_with_the_cause(scratch):
    release = threading.Event()

    def slow(paths):
        release.wait(10)
        return {"state": labels.ESTABLISHED}

    try:
        got = by_key(status.compute_all(scratch, checkers={"roundtrip": slow}, timeout=0.2))
    finally:
        release.set()
    assert got["roundtrip"]["state"] == labels.NO_RESULT
    assert "timed out" in got["roundtrip"]["cause"]
    assert got["roundtrip"]["state"] != labels.ESTABLISHED


def test_a_checker_that_returns_nonsense_is_no_result(scratch):
    got = by_key(status.compute_all(scratch, checkers={"formal": lambda paths: "success"}))
    assert got["formal"]["state"] == labels.NO_RESULT
    assert "malformed" in got["formal"]["cause"]


def test_a_recorded_checker_crash_or_timeout_is_no_result(scratch):
    """The records themselves say `no result (cause)` for a replay or a theorem that crashed or timed out."""

    def plant(d):
        d["tools"][2]["result"] = "no result (timeout)"
        d["tools"][2]["cause"] = "killed by the time limit"

    edit(scratch.report, plant)
    audit = status.audit_status(scratch)
    assert audit["state"] == labels.NO_RESULT
    assert "timeout" in audit["cause"]

    def plant_rt(d):
        d["theorems"][1]["result"] = "no result (crash)"

    edit(scratch.roundtrip, plant_rt)
    rt = status.roundtrip_status(scratch)
    assert rt["state"] == labels.NO_RESULT
    assert "crash" in rt["cause"]

    def plant_a(d):
        d["declarations"][0]["result"] = "no result (timeout)"

    edit(scratch.results, plant_a)
    assert status.formal_status(scratch)["state"] == labels.NO_RESULT


# ---- the audit -----------------------------------------------------------------------------------------------------


def test_audit_reads_the_record_and_says_all_or_nothing(scratch):
    audit = status.audit_status(scratch)
    report = json.loads(scratch.report.read_text())
    assert audit["state"] == labels.ESTABLISHED
    assert {"source": None, "field": "route_b", "text": labels.ROUTE_B} in audit["labels"]  # says all-or-nothing, verbatim
    assert "all-or-nothing" not in audit["text"]
    assert {"source": "audit/report.json", "field": "replay_semantics", "text": report["replay_semantics"]} in audit["labels"]
    assert {"source": "audit/report.json", "field": "caveat", "text": report["caveat"]} in audit["labels"]
    d = audit["details"]
    assert d["export_sha256"] == report["exports"]["audit"]["sha256"]
    assert {t["tool"] for t in d["tools"]} == {"leanchecker", "leanchecker-paranoid", "lean4lean"}
    for t in d["tools"]:
        assert t["version"] and t["command"] and t["exit_code"] == 0 and t["report_sha256"]
    assert d["membership"]["cancellation"]["member"] is True
    assert d["membership"]["cancellation"]["axioms"]


@pytest.mark.parametrize(
    "plant",
    [
        lambda d: d.update(result="fail"),
        lambda d: d["freshness"].update(fresh=False),
        lambda d: d["tools"][0].update(result="rejected"),
        lambda d: d["tools"][1].update(exit_code=1),
        lambda d: d["exports"]["audit"].update(hash_verified=False),
        lambda d: d["declarations"][2].update(member=False),
        lambda d: d["declarations"][2].update(axioms_within_allowlist=False),
        lambda d: d["formal_status"].update(comparator_consulted=True),
    ],
)
def test_one_failed_audit_check_fails_the_whole_audit(scratch, plant):
    edit(scratch.report, plant)
    audit = status.audit_status(scratch)
    assert audit["state"] == labels.NOT_ESTABLISHED
    assert audit["cause"]


def test_a_rejected_replay_also_blocks_the_formal_status(scratch):
    edit(scratch.report, lambda d: d["declarations"][0].update(result="not accepted", reasons=["replay leanchecker: rejected"]))
    formal = status.formal_status(scratch)
    assert formal["state"] == labels.NOT_ESTABLISHED
    row = {r["name"]: r for r in formal["declarations"]}["magnitude"]
    assert row["state"] == labels.NOT_ESTABLISHED and "rejected" in row["cause"]


# ---- the round trip ------------------------------------------------------------------------------------------------


def test_roundtrip_carries_the_u3_limit_wherever_it_is_shown(scratch):
    rt = status.roundtrip_status(scratch)
    assert rt["state"] == labels.ESTABLISHED
    assert labels.U3_THEOREMS not in rt["text"]
    assert {"source": None, "field": "u3_theorems", "text": labels.U3_THEOREMS} in rt["labels"]
    caveat = json.loads(scratch.roundtrip.read_text())["caveat"]
    assert {"source": "reconstruct/out/roundtrip.json", "field": "caveat", "text": caveat} in rt["labels"]
    # and when it is not established, too
    os.remove(scratch.roundtrip)
    rt = status.roundtrip_status(scratch)
    assert rt["state"] == labels.NOT_ESTABLISHED and rt["text"] == "not established"
    assert labels.U3_THEOREMS in [x["text"] for x in rt["labels"]]


def test_roundtrip_needs_the_generated_file_it_names(scratch):
    (scratch.root / "reconstruct/out/Roundtrip.lean").write_text("-- changed after the check\n")
    rt = status.roundtrip_status(scratch)
    assert rt["state"] == labels.NOT_ESTABLISHED
    assert "generated_file_sha256" in rt["cause"]


@pytest.mark.parametrize(
    "plant",
    [
        lambda d: d.update(overall="fail"),
        lambda d: d["theorems"][0].update(result="rejected"),
        lambda d: d["theorems"][0].update(route="b"),
        lambda d: d.update(version_problem="toolchain differs"),
        lambda d: d.update(refused_files=["x"]),
    ],
)
def test_roundtrip_failures_are_not_established(scratch, plant):
    edit(scratch.roundtrip, plant)
    assert status.roundtrip_status(scratch)["state"] == labels.NOT_ESTABLISHED


# ---- the comparator ------------------------------------------------------------------------------------------------


def test_the_comparator_never_raises_a_status(scratch):
    base = status.compute_all(scratch)
    # a planted comparator record that claims acceptance and a formal check
    edit(
        scratch.comparator,
        lambda d: (
            d.update(formal_checked=True, result="accepted"),
            [a.update(result="accepted", formal_checked=True) for a in d["attempts"]],
        ),
    )
    assert status.compute_all(scratch) == base
    os.remove(scratch.comparator)
    assert status.compute_all(scratch) == base


def test_the_comparator_cannot_rescue_a_failed_formal_status(scratch):
    edit(scratch.comparator, lambda d: [a.update(result="accepted", formal_checked=True) for a in d["attempts"]])
    edit(scratch.report, lambda d: d["declarations"][0].update(result="not accepted", reasons=["structural type check: different"]))
    assert status.formal_status(scratch)["state"] == labels.NOT_ESTABLISHED
    assert status.audit_status(scratch)["state"] == labels.NOT_ESTABLISHED


def test_route_c_is_shown_only_as_evidence(scratch):
    note = status.comparator_note(scratch)
    assert note["evidence_only"] is True and note["formal_checked"] is False
    assert note["note"] == labels.ROUTE_C
    edit(scratch.comparator, lambda d: d.update(formal_checked=True))
    assert status.comparator_note(scratch)["formal_checked"] is False
    os.remove(scratch.comparator)
    note = status.comparator_note(scratch)
    assert note["evidence_only"] is True and note["formal_checked"] is False and note["results"] == []


# ---- labels verbatim -----------------------------------------------------------------------------------------------


def test_labels_are_the_records_words_verbatim(scratch):
    formal = status.formal_status(scratch)
    results = json.loads(scratch.results.read_text())
    report = json.loads(scratch.report.read_text())
    assert {"source": "lean/captures/results.json", "field": "caveat", "text": results["caveat"]} in formal["labels"]
    p2 = report["declarations"][0]["p2_note"]
    assert {"source": "audit/report.json", "field": "p2_note", "text": p2} in formal["labels"]
    assert {"source": "lean/captures/results.json", "field": "claims[0].status", "text": "refuted (negation checked)"} in formal["labels"]


def test_read_label_refuses_empty_text():
    with pytest.raises(ValueError):
        labels.read_label("x.json", "caveat", "  ")


# ---- the trusted output: status.json, written by host code only -------------------------------------------------------


def test_status_json_is_written_and_validated(scratch, tmp_path):
    out = tmp_path / "out"
    assert run_intent.main(["--root", str(scratch.root), "--out-dir", str(out)]) == 0
    doc = json.loads((out / "status.json").read_text())
    assert [s["key"] for s in doc["statuses"]] == KEYS
    assert doc["route_c"]["formal_checked"] is False and doc["route_c"]["evidence_only"] is True
    assert doc["identity_check"] == labels.IDENTITY_CHECK
    # deterministic
    first = (out / "status.json").read_bytes()
    run_intent.main(["--root", str(scratch.root), "--out-dir", str(out)])
    assert (out / "status.json").read_bytes() == first


def test_planted_symlink_at_status_json_is_refused_and_its_target_untouched(scratch, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("precious")
    os.symlink(victim, out / "status.json")
    assert run_intent.main(["--root", str(scratch.root), "--out-dir", str(out)]) != 0
    assert victim.read_text() == "precious"
    assert (out / "status.json").is_symlink()


def test_planted_hard_link_at_status_json_is_refused_and_its_target_untouched(scratch, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    victim = tmp_path / "victim.txt"
    victim.write_text("precious")
    os.link(victim, out / "status.json")
    assert run_intent.main(["--root", str(scratch.root), "--out-dir", str(out)]) != 0
    assert victim.read_text() == "precious"


def test_planted_symlinked_out_dir_is_refused(scratch, tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    os.symlink(real, tmp_path / "out")
    assert run_intent.main(["--root", str(scratch.root), "--out-dir", str(tmp_path / "out")]) != 0
    assert not (real / "status.json").exists()


def test_safeio_write_file_refuses_directory_and_odd_names(tmp_path):
    (tmp_path / "status.json").mkdir()
    with pytest.raises(safeio.UnsafeWrite):
        safeio.write_file(tmp_path, "status.json", b"x")
    with pytest.raises(safeio.UnsafeWrite):
        safeio.write_file(tmp_path, "../x", b"x")


def test_no_model_or_network_imports_in_the_verdict_modules():
    import ast

    banned = {"socket", "urllib", "http", "requests", "anthropic", "openai", "subprocess", "httpx"}
    for name in ("labels", "safeio", "status", "choices", "store", "run_intent"):
        tree = ast.parse((SPIKE / "intent" / f"{name}.py").read_text())
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                mods = [node.module.split(".")[0]]
            assert not (set(mods) & banned), (name, mods)
            assert not (isinstance(node, ast.Call) and getattr(node.func, "id", "") in {"eval", "exec"}), name


# ---- fix pass 1: the reviewers' labels, verbatim ---------------------------------------------------------------------

EXACT_LABELS = {
    "ROUTE_B": (
        "Independently replayed by leanchecker, leanchecker-paranoid and lean4lean from one export whose hash the exporting "
        "container recorded and the host re-checked before each replay. Each named declaration is a member of the export, and "
        "its axioms, read from the export, are within {propext, Classical.choice, Quot.sound}. The replay is all-or-nothing: "
        "one bad declaration fails every row."
    ),
    "U1_CLAIMS": (
        "Type structurally equal to the recipe statement, exported in a container that mounts only `Statements.lean`. Closes "
        "the forged olean and `skipKernelTC` holes and the statement-gate and axiom-allowlist holes route (a) left open."
    ),
    "U3_THEOREMS": (
        "Replayed and axiom-checked. The statement is compared only with a recompile of the same file, so this shows no "
        "tampering after the source, not that the statement is right. Closes the compiled-module and `#axioms_json` holes."
    ),
    "MATHLIB_ROW": "Type equal to an independent export of the pinned Mathlib.",
    "STILL_TRUSTED": (
        "Still trusted: the exporter, the replay kernels, the pinned volume, and statement meaning by constant name. Not "
        "covered: `initialize`-style code in a planted module (U3's P2 demo), the reflector, the compiler, SymPy, the plots "
        "and the user's intent."
    ),
    "ROUTE_C": (
        "Evidence only (`formal_checked: false`), never read by the audit. `lake comparator` could not run (no `bwrap`). The "
        "con-leche trial accepted; it is a separate trial, not route (c) and not a product claim."
    ),
    "SIMULATION": (
        "Sample agreement is evidence about this grid of points, never a proof. It does not establish a claim and does not "
        "stand in for Lean's own results; it shows what the reflected expression does at these exact points."
    ),
    "CONFIRM_ACTION": (
        "A confirmation is a file typed by whoever ran `confirm.py` at a terminal. It is not authenticated: the identity is "
        "asserted, a script can be made to look like a terminal, and anyone who can write the store can add a record. Read "
        "the words, time and linked evidence before relying on it."
    ),
    "REFUTED": "refuted (negation checked)",
    "IDENTITY_CHECK": "this checks the asserted identity against the configured role; it does not authenticate a person",
}


@pytest.mark.parametrize("name", sorted(EXACT_LABELS))
def test_each_label_is_the_exact_string(name):
    assert getattr(labels, name) == EXACT_LABELS[name]


def test_the_state_words_are_the_literal_words():
    assert labels.ESTABLISHED == "established"
    assert labels.NOT_ESTABLISHED == "not established"
    assert labels.NO_RESULT == "no result"
    assert labels.PENDING == "pending"
    assert labels.NOT_CONFIRMED == "not confirmed"
    assert labels.CONFIRMED == "confirmed"
    assert len({labels.ESTABLISHED, labels.NOT_ESTABLISHED, labels.NO_RESULT, labels.PENDING, labels.NOT_CONFIRMED, labels.CONFIRMED}) == 6


def _texts(row):
    return [x["text"] for x in row["labels"]]


def test_labels_are_attached_to_the_rows_they_scope(scratch):
    audit = status.audit_status(scratch)
    rows = {r["name"]: r for r in audit["details"]["rows"]}
    assert len(rows) == 11
    for r in rows.values():
        assert labels.ROUTE_B in _texts(r)
    for name in ("magnitude", "negative_counterexample", "cancellation", "unrestricted_false"):
        assert labels.U1_CLAIMS in _texts(rows[name]) and labels.U3_THEOREMS not in _texts(rows[name])
    for name in ("reconstructed", "roundtrip", "abs_semantics", "broken_mapping_refuted", "broken_mapping_not_general", "imported_resolves"):
        assert labels.U3_THEOREMS in _texts(rows[name]) and labels.U1_CLAIMS not in _texts(rows[name])
    assert labels.MATHLIB_ROW in _texts(rows["Real.sqrt_sq_eq_abs"])
    still = {"source": None, "field": "still_trusted", "text": labels.STILL_TRUSTED}
    assert still in audit["labels"] and still in status.formal_status(scratch)["labels"]
    for r in status.formal_status(scratch)["declarations"]:
        assert labels.ROUTE_B in _texts(r) and labels.U1_CLAIMS in _texts(r)


def test_the_simulation_label_is_the_constant_and_a_changed_note_is_refused(scratch):
    assert {"source": "explore/out/rows.json", "field": "evidence_note", "text": labels.SIMULATION} in status.simulation_status(scratch)["labels"]
    edit(scratch.rows, lambda d: d.update(evidence_note="Sample agreement proves it."))
    sim = status.simulation_status(scratch)
    assert sim["state"] == "not established" and "evidence_note" in sim["cause"]


# ---- fix pass 2: freshness is recomputed on the host ------------------------------------------------------------------


def _claims(scratch):
    return scratch.root / "lean/SignLoss/Claims.lean"


def test_a_changed_source_after_the_audit_is_not_established_in_the_row_and_the_audit(scratch):
    _claims(scratch).write_text(_claims(scratch).read_text() + "\n-- changed after the audit\n")
    for name in ("magnitude", "cancellation", "unrestricted_false"):
        row = status.declaration_formal(scratch, name)
        assert row["state"] == "not established" and "Claims.lean" in row["cause"], name
    assert status.formal_status(scratch)["state"] == "not established"
    audit = status.audit_status(scratch)
    assert audit["state"] == "not established" and "Claims.lean" in audit["cause"]


def test_current_differing_from_recorded_is_refused_even_when_fresh_is_true(scratch):
    edit(scratch.report, lambda d: d["freshness"]["sources"]["Claims.lean"].update(current="0" * 64))
    assert json.loads(scratch.report.read_text())["freshness"]["fresh"] is True
    assert status.declaration_formal(scratch, "magnitude")["state"] == "not established"
    audit = status.audit_status(scratch)
    assert audit["state"] == "not established" and "current" in audit["cause"]
    edit(scratch.report, lambda d: d["freshness"]["inputs"]["Audit.lean"].update(current="0" * 64))
    assert status.audit_status(scratch)["state"] == "not established"


def test_a_recorded_hash_that_the_live_file_does_not_have_is_refused(scratch):
    def plant(d):
        d["freshness"]["sources"]["Refutation.lean"].update(current="1" * 64, recorded="1" * 64)

    edit(scratch.report, plant)
    row = status.declaration_formal(scratch, "unrestricted_false")
    assert row["state"] == "not established" and "Refutation.lean" in row["cause"]
    edit(scratch.report, lambda d: d["freshness"]["inputs"]["statements.sh"].update(current="2" * 64, recorded="2" * 64))
    assert status.audit_status(scratch)["state"] == "not established"


def test_the_inputs_of_results_must_be_the_files_the_audit_hashed(scratch):
    edit(scratch.results, lambda d: d["declarations"][0].update(file="SignLoss/Other.lean"))
    row = status.declaration_formal(scratch, "magnitude")
    assert row["state"] == "not established" and "Other.lean" in row["cause"]
    edit(scratch.report, lambda d: d["freshness"]["sources"].pop("Claims.lean"))
    assert status.declaration_formal(scratch, "cancellation")["state"] == "not established"


# ---- fix pass 3: the round trip is bound to the current reflection ----------------------------------------------------


def test_the_roundtrip_must_name_the_current_reflection(scratch):
    edit(scratch.roundtrip, lambda d: d["input"].update(reflection_id="reflect:Real.sqrt_sq_eq_abs:0000000000000000"))
    rt = status.roundtrip_status(scratch)
    assert rt["state"] == "not established" and "reflection_id" in rt["cause"]


def test_the_roundtrip_must_carry_the_current_record_hash(scratch):
    edit(scratch.roundtrip, lambda d: d["input"].update(record_sha256="3" * 64))
    rt = status.roundtrip_status(scratch)
    assert rt["state"] == "not established" and "record_sha256" in rt["cause"]


def test_a_newer_reflection_record_makes_the_old_roundtrip_not_established(scratch):
    import loader

    path = scratch.root / "reflect/out/reflection.json"
    record = json.loads(path.read_text())
    record["reflection_version"] = "glassbox-reflect/0.2"
    path.write_text(json.dumps(loader.seal(record)))
    assert status.roundtrip_status(scratch)["state"] == "not established"


# ---- fix pass 4: the unrestricted claim cannot lose its label ----------------------------------------------------------


def test_the_unrestricted_row_needs_a_refuted_claim_entry(scratch):
    edit(scratch.results, lambda d: d.update(claims=[]))
    row = status.declaration_formal(scratch, "unrestricted_false")
    assert row["state"] == "not established" and "refuted" in row["cause"]
    assert "proved" not in row["text"].lower()
    assert status.formal_status(scratch)["state"] == "not established"
    edit(scratch.results, lambda d: d.update(claims=[{"claim": "x", "status": "refuted (negation checked)", "evidence": "magnitude"}]))
    assert status.declaration_formal(scratch, "unrestricted_false")["state"] == "not established"


# ---- fix pass 8: the pins ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "plant",
    [
        lambda s: edit(s.results, lambda d: d.update(mathlib_rev="0" * 40)),
        lambda s: edit(s.results, lambda d: d.update(lean_version="Lean (version 4.36.0, other)")),
        lambda s: (s.root / "lean/lean-toolchain").write_text("leanprover/lean4:v4.36.0\n"),
        lambda s: edit(s.root / "lean/lake-manifest.json", lambda d: [p.update(rev="0" * 40) for p in d["packages"] if p["name"] == "mathlib"]),
        lambda s: (s.root / "lean/captures/source-pin.txt").write_text("pin: " + "0" * 40 + "\n"),
    ],
)
def test_a_pin_mismatch_is_not_established(scratch, plant):
    plant(scratch)
    row = status.declaration_formal(scratch, "magnitude")
    assert row["state"] == "not established" and "pin" in row["cause"]
    assert status.formal_status(scratch)["state"] == "not established"


# ---- fix pass 6: guards that survived mutants (each test below kills one) ----------------------------------------------


@pytest.mark.parametrize("name", ["magnitude", "negative_counterexample", "cancellation", "unrestricted_false"])
def test_the_formal_row_has_its_own_freshness_guard(scratch, name):
    """Mutant A: the row's `fresh` check switched off. Every hash still matches; only the flag says stale."""
    edit(scratch.report, lambda d: d["freshness"].update(fresh=False))
    row = status.declaration_formal(scratch, name)
    assert row["state"] == "not established" and "stale" in row["cause"]
    assert row["text"] == "not established"


@pytest.mark.parametrize("name", ["magnitude", "negative_counterexample", "cancellation", "unrestricted_false"])
def test_the_formal_row_has_its_own_comparator_guard(scratch, name):
    """Mutant B: the row's `comparator_consulted` check switched off."""
    edit(scratch.report, lambda d: d["formal_status"].update(comparator_consulted=True))
    row = status.declaration_formal(scratch, name)
    assert row["state"] == "not established" and "comparator" in row["cause"]
    edit(scratch.report, lambda d: d["formal_status"].pop("comparator_consulted"))
    assert status.declaration_formal(scratch, name)["state"] == "not established"


def test_write_new_never_replaces_an_existing_record(tmp_path):
    """Mutant C: O_EXCL changed to O_TRUNC."""
    safeio.write_new(tmp_path, "0001-aaaaaaaaaaaa.json", b"first")
    with pytest.raises(safeio.UnsafeWrite):
        safeio.write_new(tmp_path, "0001-aaaaaaaaaaaa.json", b"second")
    assert (tmp_path / "0001-aaaaaaaaaaaa.json").read_bytes() == b"first"


def test_write_new_refuses_a_planted_hard_link_or_symlink_at_the_name(tmp_path):
    victim = tmp_path / "victim.txt"
    victim.write_text("precious")
    out = tmp_path / "out"
    out.mkdir()
    os.link(victim, out / "hard.json")
    with pytest.raises(safeio.UnsafeWrite):
        safeio.write_new(out, "hard.json", b"overwritten")
    os.symlink(victim, out / "soft.json")
    with pytest.raises(safeio.UnsafeWrite):
        safeio.write_new(out, "soft.json", b"overwritten")
    assert victim.read_text() == "precious"


# ---- short pass: mutants that survived the second review ----------------------------------------------------------------


def test_the_roundtrip_must_name_the_declaration_of_the_current_reflection(scratch):
    """Mutant (b): the declaration comparison switched off. Id and hash still match; only the declaration differs."""
    edit(scratch.roundtrip, lambda d: d["input"].update(declaration="Real.some_other_theorem"))
    rt = status.roundtrip_status(scratch)
    assert rt["state"] == "not established" and "input.declaration" in rt["cause"]


def test_a_tampered_reflection_body_with_its_stored_hash_left_alone_is_not_established(scratch):
    """Mutant (c): the reflection record's own hash check switched off. The roundtrip's id and hash still equal the record's."""
    path = scratch.root / "reflect/out/reflection.json"
    record = json.loads(path.read_text())
    record["sympy"] = "Eq(sqrt(x**2), x)"  # the body changes; record_sha256 is left as it was
    path.write_text(json.dumps(record))
    rt = status.roundtrip_status(scratch)
    assert rt["state"] == "not established" and "record_sha256 is not the hash of the record" in rt["cause"]


def _every_label_text():
    return [
        labels.ROUTE_B,
        labels.U1_CLAIMS,
        labels.U3_THEOREMS,
        labels.MATHLIB_ROW,
        labels.STILL_TRUSTED,
        labels.ROUTE_C,
        labels.SIMULATION,
        labels.IDENTITY_CHECK,
        labels.CONFIRM_ACTION,
    ]


def test_a_label_is_never_part_of_the_state_text(scratch):
    """Labels live in `labels` only. A failed status reads exactly its state; no status text carries a label."""
    plants = [
        lambda: edit(scratch.roundtrip, lambda d: d.update(overall="fail")),
        lambda: edit(scratch.report, lambda d: d.update(result="fail")),
        lambda: edit(scratch.rows, lambda d: d["rows"][3].update(theorem_agrees=False)),
        lambda: edit(scratch.results, lambda d: d["declarations"][0].update(result="rejected")),
    ]
    for plant in [lambda: None, *plants]:
        plant()
        for s in status.compute_all(scratch):
            for text in _every_label_text():
                assert text not in s["text"], (s["key"], text[:40])
            if s["state"] in (labels.NOT_ESTABLISHED, labels.NO_RESULT):
                assert s["text"] == s["state"], s
    for key in ("roundtrip", "audit", "simulation", "formal"):
        boom = status.compute_all(scratch, checkers={key: lambda p: 1 / 0})
        got = {s["key"]: s for s in boom}[key]
        assert got["text"] == "no result", got


def test_the_failed_roundtrip_does_not_read_with_the_label_appended(scratch):
    edit(scratch.roundtrip, lambda d: d.update(overall="fail"))
    rt = status.roundtrip_status(scratch)
    assert rt["text"] == "not established"
    assert labels.U3_THEOREMS in [x["text"] for x in rt["labels"]]


def test_the_audit_text_has_no_paraphrase_of_all_or_nothing(scratch):
    assert not hasattr(labels, "AUDIT_ALL_OR_NOTHING")
    for s in status.compute_all(scratch):
        assert "all-or-nothing" not in s["text"]


# ---- reopened by the U6 review ------------------------------------------------------------------------------------------

U1_NAMES = ["magnitude", "negative_counterexample", "cancellation", "unrestricted_false"]


@pytest.mark.parametrize(
    "plant, word",
    [
        (lambda d: d.update(result="fail"), "audit result"),
        (lambda d: d["tools"][0].update(result="rejected"), "replay leanchecker"),
        (lambda d: d["tools"][2].update(exit_code=1), "exit code"),
        (lambda d: d.update(tools=d["tools"][:2]), "replay tool lean4lean appears 0 times"),
    ],
)
def test_a_failed_audit_fails_every_formal_row_though_the_rows_still_say_accepted(scratch, plant, word):
    edit(scratch.report, plant)
    report = json.loads(scratch.report.read_text())
    assert all(d["result"] == "accepted" for d in report["declarations"])  # the plant leaves every row accepted
    assert status.audit_status(scratch)["state"] == "not established"
    formal = status.formal_status(scratch)
    assert formal["state"] == "not established" and word in formal["cause"]
    for row in formal["declarations"]:
        assert row["state"] == "not established" and word in row["cause"], row
        assert row["text"] == "not established"
    for name in U1_NAMES:
        assert status.declaration_formal(scratch, name)["state"] == "not established"


@pytest.mark.parametrize(
    "plant",
    [
        lambda d: d.update(result="fail"),  # the audit's top level fails, rows still accepted
        lambda d: d["tools"][1].update(result="rejected"),  # one tool rejected, rows still accepted
        lambda d: d["declarations"][0].update(result="not accepted", reasons=["replay leanchecker: rejected"]),  # one row fails
    ],
)
def test_route_b_reads_established_only_when_top_level_tools_and_every_row_pass(scratch, plant):
    """The status never contradicts the label beside it (ROUTE_B: one bad declaration fails every row)."""
    assert status.formal_status(scratch)["state"] == "established"
    edit(scratch.report, plant)
    formal = status.formal_status(scratch)
    assert formal["state"] == "not established" and formal["cause"]
    for row in formal["declarations"]:
        assert row["routes"]["b"] != "accepted" or row["state"] == "not established"
        assert row["state"] == "not established", row


def test_a_replay_tool_with_no_result_gives_the_formal_rows_no_result(scratch):
    edit(scratch.report, lambda d: d["tools"][1].update(result="no result (timeout)", cause="killed by the time limit"))
    formal = status.formal_status(scratch)
    assert formal["state"] == "no result" and "timeout" in formal["cause"]
    assert all(r["state"] == "no result" for r in formal["declarations"])


def test_each_formal_row_carries_its_own_p2_note_with_the_declaration_name(scratch):
    report = json.loads(scratch.report.read_text())
    notes = {d["name"]: d["p2_note"] for d in report["declarations"]}
    for row in status.formal_status(scratch)["declarations"]:
        assert row["p2_note"] == {
            "source": "audit/report.json",
            "field": "p2_note",
            "text": notes[row["name"]],
            "declaration": row["name"],
        }


def test_copy_of_records_is_not_aliased(scratch):
    """Guard on the fixture itself: a mutation in the scratch root never reaches the delivered records."""
    before = (SPIKE / "explore/out/rows.json").read_bytes()
    edit(scratch.rows, lambda d: d.update(schema="changed"))
    assert (SPIKE / "explore/out/rows.json").read_bytes() == before
    assert copy.deepcopy(1) == 1


# ---- reopened twice: one verdict (two copies of one verdict drifted) ---------------------------------------------------------

ZERO_HASH = "0" * 64


def _tool_copy(d, src, dst):
    d["tools"][dst] = copy.deepcopy(d["tools"][src])


PLANTS_ONE_VERDICT = {
    # the audit was also wrong (tool set)
    "duplicate tool (lean4lean replaced by a copy of leanchecker)": lambda d: _tool_copy(d, 0, 2),
    "unknown tool name": lambda d: d["tools"][2].update(tool="nanoda"),
    "all three tools plus a fourth entry, a copy of leanchecker": lambda d: d["tools"].append(copy.deepcopy(d["tools"][0])),
    "audit export exit_code 0.0": lambda d: d["exports"]["audit"].update(exit_code=0.0),
    "audit export exit_code False": lambda d: d["exports"]["audit"].update(exit_code=False),
    "tool exit_code 0.0": lambda d: d["tools"][1].update(exit_code=0.0),
    "tool exit_code False": lambda d: d["tools"][1].update(exit_code=False),
    "freshness.inputs.Statements.lean entry removed": lambda d: d["freshness"]["inputs"].pop("Statements.lean"),
    "freshness.inputs.image entry removed": lambda d: d["freshness"]["inputs"].pop("image"),
    "tripled tool entry": lambda d: d.update(tools=[d["tools"][0]] * 3),
    # formal contradicted the audit
    "row member false but accepted": lambda d: d["declarations"][0].update(member=False),
    "row axioms outside the allowlist but accepted": lambda d: d["declarations"][1].update(axioms_within_allowlist=False),
    "route not b": lambda d: d.update(route="a"),
    "export_declarations 0": lambda d: d.update(export_declarations=0),
    "audit export hash not verified": lambda d: d["exports"]["audit"].update(hash_verified=False),
    "exports missing": lambda d: d.pop("exports"),
    "formal_status.route_b_replay rejected": lambda d: d["formal_status"].update(route_b_replay="rejected"),
    "non-dict entry in declarations": lambda d: d["declarations"].__setitem__(3, "not a row"),
    # structural
    "row structural type different but accepted": lambda d: d["declarations"][2]["structural_type"].update(result="different"),
    # the guard `if t.get("ran") is not True or t.get("hash_verified") is not True` (mutant: `if False:`)
    "tool ran false but accepted": lambda d: d["tools"][1].update(ran=False),
    "tool hash_verified false but accepted": lambda d: d["tools"][0].update(hash_verified=False),
}


@pytest.mark.parametrize("plant", list(PLANTS_ONE_VERDICT.values()), ids=list(PLANTS_ONE_VERDICT))
def test_formal_is_never_established_when_the_audit_is_not_and_both_name_a_cause(scratch, plant):
    assert status.audit_status(scratch)["state"] == "established"
    edit(scratch.report, plant)
    audit = status.audit_status(scratch)
    assert audit["state"] == "not established" and audit["cause"]
    formal = status.formal_status(scratch)
    assert formal["state"] == "not established" and formal["cause"]
    for row in formal["declarations"]:
        assert row["state"] == "not established" and row["cause"], row
    for name in U1_NAMES:
        assert status.declaration_formal(scratch, name)["state"] == "not established"


# Every field route (b) depends on: (path, a value of the wrong type, a wrong value, whether removing it is a mutation).
# An integer in a path is a list index.
def _route_b_fields(report):
    fields = [
        (("result",), 5, "fail", True),
        (("route",), 5, "a", True),
        (("exports",), [], {}, True),
        (("exports", "audit"), [], {}, True),
        (("exports", "audit", "hash_verified"), "yes", False, True),
        (("exports", "audit", "exit_code"), "0", 1, True),
        (("exports", "audit", "sha256"), 5, ZERO_HASH, True),
        (("exports", "audit", "sha256_host"), 5, ZERO_HASH, True),
        (("formal_status",), [], {}, True),
        (("formal_status", "route_b_replay"), 5, "rejected", True),
        (("formal_status", "comparator_consulted"), "no", True, True),
        (("export_declarations",), "many", 0, True),
        (("freshness",), [], {}, True),
        (("freshness", "fresh"), "yes", False, True),
        (("tools",), {}, [], True),
        (("declarations",), {}, [], True),
    ]
    fr = report["freshness"]
    for group in ("sources", "inputs"):
        for name in fr[group]:
            for leaf in ("current", "recorded"):
                fields.append((("freshness", group, name, leaf), 5, ZERO_HASH, True))
            if name in ("Claims.lean", "Refutation.lean", "Roundtrip.lean", "statements.sh", "Audit.lean", "Statements.lean", "image"):
                fields.append((("freshness", group, name), [], {}, True))
    for i in range(len(report["tools"])):
        fields.append((("tools", i), "tool", {}, True))
        for leaf, bad, wrong in (
            ("tool", 5, "other"),
            ("ran", "yes", False),
            ("hash_verified", "yes", False),
            ("result", 5, "rejected"),
            ("exit_code", "0", 1),
            ("report_sha256", 5, ""),
            ("version", 5, ""),
            ("command", 5, ""),
        ):
            fields.append((("tools", i, leaf), bad, wrong, True))
    for i in range(len(report["declarations"])):
        fields.append((("declarations", i), "row", {}, False))
        for leaf, bad, wrong in (
            ("member", "yes", False),
            ("axioms_within_allowlist", "yes", False),
            ("structural_type", "equal", {"result": "different"}),
            ("result", 5, "not accepted"),
            ("route", 5, "a"),
        ):
            fields.append((("declarations", i, leaf), bad, wrong, True))
        fields.append((("declarations", i, "structural_type", "result"), 5, "different", True))
    return fields


_GONE = object()


def _put(doc, path, value):
    for step in path[:-1]:
        doc = doc[step]
    if value is _GONE:
        doc.pop(path[-1])
    else:
        doc[path[-1]] = value


def _single_field_mutations(report):
    """(label, mutated report) for every field x {missing, None, wrong type, wrong value}."""
    for path, bad_type, bad_value, removable in _route_b_fields(report):
        kinds = [("None", None), ("wrong type", bad_type), ("wrong value", bad_value)]
        if removable:
            kinds.insert(0, ("missing", _GONE))
        if path[-1] == "exit_code":  # 0.0 and False both equal 0, so only a type check keeps them out
            kinds += [("wrong type (float)", 0.0), ("wrong type (bool)", False)]
        for kind, value in kinds:
            mutated = copy.deepcopy(report)
            _put(mutated, path, value)
            yield f"{'.'.join(map(str, path))} [{kind}]", mutated


def test_the_mutated_field_list_covers_each_route_b_precondition(scratch):
    report = json.loads(scratch.report.read_text())
    listed = {".".join(map(str, p)) for p, *_ in _route_b_fields(report)}
    for needed in (
        "result", "route", "exports.audit.hash_verified", "formal_status.route_b_replay", "export_declarations",
        "tools.0.ran", "tools.2.hash_verified", "tools.1.tool", "declarations.10.member", "declarations.0.axioms_within_allowlist",
        "declarations.4.structural_type.result", "declarations.5.result", "freshness.fresh", "freshness.sources.Claims.lean.current",
    ):  # fmt: skip
        assert needed in listed, needed
    assert len(list(_single_field_mutations(report))) > 400


def test_invariant_i_formal_is_never_established_unless_the_audit_is(scratch):
    """Over every single-field mutation of the delivered report.json, formal 'established' implies audit 'established'."""
    original = scratch.report.read_text()
    report = json.loads(original)
    seen_not_established = 0
    for label, mutated in _single_field_mutations(report):
        scratch.report.write_text(json.dumps(mutated, indent=1))
        audit, formal = status.audit_status(scratch), status.formal_status(scratch)
        assert formal["state"] != "established" or audit["state"] == "established", label
        for row in formal["declarations"]:
            assert row["state"] != "established" or audit["state"] == "established", label
        seen_not_established += audit["state"] != "established"
    assert seen_not_established > 400
    scratch.report.write_text(original)
    assert status.formal_status(scratch)["state"] == "established"


def test_invariant_ii_route_b_verdict_is_established_on_the_delivered_report_only(scratch):
    """The one verdict: established on the unmutated report, flipped by every mutation of every precondition field."""
    report = json.loads(scratch.report.read_text())
    assert status.route_b_verdict(scratch, report)["state"] == "established"
    survivors = []
    for label, mutated in _single_field_mutations(report):
        verdict = status.route_b_verdict(scratch, mutated)
        if verdict["state"] == "established":
            survivors.append(label)
        else:
            assert verdict["cause"], label
    assert survivors == []


def test_kind_has_no_rejected_distinction_and_words_map_as_the_callers_use_them():
    assert status._kind("accepted") == "accepted"
    assert status._kind("no result (timeout)") == "no result"
    for word in ("rejected", "not accepted", "fail", None, 5):
        assert status._kind(word) == "other"


def test_route_a_exit_code_must_be_the_integer_zero(scratch):
    for bad in (0.0, False):
        edit(scratch.results, lambda d, bad=bad: d["declarations"][0].update(exit_code=bad))
        assert status.formal_status(scratch)["state"] == "not established", bad
        shutil.copy(SPIKE / "lean/captures/results.json", scratch.results)


def test_the_old_piecemeal_checks_are_gone():
    for name in ("replay_problems", "all_rows_problems", "_route_b"):
        assert not hasattr(status, name), name
