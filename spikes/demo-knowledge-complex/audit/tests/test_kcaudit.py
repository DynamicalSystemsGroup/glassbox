"""S0/WP25-U5: the reading side of route (b) (audit/kcaudit.py), over small exports built by exportlib. Written before the code.
Each test uses tmp_path; nothing runs Lean or docker (the docker-backed plants are in audit/test_audit.sh)."""

import json

import pytest

from exportlib import Builder
import kcaudit

NAMES = ["KC.Claims.c1", "KC.Claims.c2"]


def base_builder(c2_type="P", c2_uses_axiom=None):
    """A claims export: Prop-ish constants P and Q, claim c1 : P (proof `pf`), claim c2 : <c2_type>."""
    b = Builder()
    P, Q = b.const("P"), b.const("Q")
    b.definition("P", b.const("Prop"), b.const("True"))
    b.definition("Q", b.const("Prop"), b.const("True"))
    pf = b.const("pf")
    b.axiom("pf", P)
    b.thm("KC.Claims.c1", P, pf)
    ty = P if c2_type == "P" else Q
    val = b.const(c2_uses_axiom) if c2_uses_axiom else pf
    b.thm("KC.Claims.c2", ty, val)
    return b


def trusted_builder(stmt_type="P"):
    b = Builder()
    b.definition("P", b.const("Prop"), b.const("True"))
    b.definition("Q", b.const("Prop"), b.const("True"))
    P = b.const("P")
    Q = b.const("Q")
    # the harness's statements are DEFINITIONS `def stmt_<n> : Prop := <statement>`: no axiom enters the trusted environment
    b.definition("stmt_c1", b.const("Prop"), P)
    b.definition("stmt_c2", b.const("Prop"), P if stmt_type == "P" else Q)
    return b


def load(b, tmp_path, name):
    return kcaudit.Export(b.write(tmp_path / name))


# ---- membership

def test_membership_names_each_claim(tmp_path):
    e = load(base_builder(), tmp_path, "c.ndjson")
    assert kcaudit.membership(e, NAMES + ["KC.Claims.nope"]) == {"KC.Claims.c1": True, "KC.Claims.c2": True, "KC.Claims.nope": False}


def test_export_missing_a_claim_is_not_reported_as_covering_it(tmp_path):
    b = Builder()
    P = b.const("P")
    b.definition("P", b.const("Prop"), b.const("True"))
    b.axiom("pf", P)
    b.thm("KC.Claims.c1", P, b.const("pf"))   # c2 is absent from the export
    e = load(b, tmp_path, "c.ndjson")
    t = load(trusted_builder(), tmp_path, "t.ndjson")
    facts = good_facts()
    rep = kcaudit.build_report(facts, e, t, NAMES)
    assert rep["status"] == "not established"
    c2 = [c for c in rep["claims"] if c["name"] == "KC.Claims.c2"][0]
    assert rep["membership"]["KC.Claims.c2"] is False
    assert c2["result"] != "accepted" and c2["route"] == "a"
    assert "not a member" in c2["detail"] or "not in the export" in c2["detail"]


# ---- axioms

def test_axiom_inventory_reaches_through_dependencies(tmp_path):
    b = base_builder()
    e = load(b, tmp_path, "c.ndjson")
    inv = kcaudit.axiom_inventory(e, NAMES)
    assert inv["KC.Claims.c1"] == ["pf"]            # the proof mentions axiom pf; P is a definition, so not an axiom
    assert inv["KC.Claims.c2"] == ["pf"]
    assert kcaudit.axiom_inventory(e, ["KC.Claims.nope"]) == {"KC.Claims.nope": None}


def test_axiom_outside_the_list_is_rejected(tmp_path):
    e = load(base_builder(), tmp_path, "c.ndjson")
    inv = kcaudit.axiom_inventory(e, NAMES)
    out = kcaudit.axioms_outside(inv["KC.Claims.c1"])
    assert "pf" in out                      # an axiom that is not propext, Classical.choice or Quot.sound
    assert kcaudit.axioms_outside(["propext", "Classical.choice", "Quot.sound"]) == []
    t = load(trusted_builder(), tmp_path, "t.ndjson")
    rep = kcaudit.build_report(good_facts(), e, t, NAMES)
    assert rep["status"] == "not established"
    assert rep["axioms"]["ok"] is False
    assert "pf" in rep["axioms"]["outside"]["KC.Claims.c1"]


def test_allowed_axioms_only_passes(tmp_path):
    b = Builder()
    P = b.const("P")
    b.definition("P", b.const("Prop"), b.const("True"))
    b.axiom("propext", P)
    b.thm("KC.Claims.c1", P, b.const("propext"))
    b.thm("KC.Claims.c2", P, b.const("propext"))
    e = load(b, tmp_path, "c.ndjson")
    t = load(trusted_builder(), tmp_path, "t.ndjson")
    rep = kcaudit.build_report(good_facts(), e, t, NAMES)
    assert rep["axioms"]["ok"] is True
    assert rep["status"] == "established", rep["reasons"]


# ---- structural type

def test_structural_equal_and_different(tmp_path):
    c = load(base_builder(), tmp_path, "c.ndjson")
    t = load(trusted_builder(), tmp_path, "t.ndjson")
    assert kcaudit.structural(c, "KC.Claims.c1", t, "stmt_c1")[0] == "equal"
    c2 = load(base_builder(c2_type="Q"), tmp_path, "c2.ndjson")
    assert kcaudit.structural(c2, "KC.Claims.c2", t, "stmt_c2")[0] == "different"
    assert kcaudit.structural(c, "KC.Claims.zzz", t, "stmt_c2")[0] == "no result"


def test_exported_statement_with_a_different_type_is_rejected(tmp_path):
    c = load(base_builder(c2_type="Q"), tmp_path, "c.ndjson")   # c2 proves Q; the harness says P
    t = load(trusted_builder(), tmp_path, "t.ndjson")
    rep = kcaudit.build_report(good_facts(), c, t, NAMES)
    assert rep["status"] == "not established"
    assert rep["structural"]["KC.Claims.c2"]["result"] == "different"
    c2 = [x for x in rep["claims"] if x["name"] == "KC.Claims.c2"][0]
    assert c2["result"] == "rejected" and c2["route"] == "b"


def test_structural_compares_constants_not_print_text(tmp_path):
    # two statements that would print alike but name different constants are different
    b = Builder()
    b.axiom("A.P", b.const("Prop"))
    b.axiom("B.P", b.const("Prop"))
    b.axiom("pf", b.const("A.P"))
    b.thm("KC.Claims.c1", b.const("A.P"), b.const("pf"))
    t = Builder()
    t.axiom("A.P", t.const("Prop"))
    t.axiom("B.P", t.const("Prop"))
    t.definition("stmt_c1", t.const("Prop"), t.const("B.P"))
    assert kcaudit.structural(load(b, tmp_path, "c.ndjson"), "KC.Claims.c1", load(t, tmp_path, "t.ndjson"), "stmt_c1")[0] == "different"


# ---- provenance: a declaration under a shared name must be the same in both exports

def test_shared_declaration_that_differs_is_a_conflict(tmp_path):
    c = Builder()
    c.inductive("Eq", c.const("Prop"), "Eq.mk", c.const("Eq"))      # a forged Eq
    t = Builder()
    t.inductive("Eq", t.const("Type"), "Eq.refl", t.const("Eq"))     # the library's
    cc = load(c, tmp_path, "c.ndjson")
    tt = load(t, tmp_path, "t.ndjson")
    assert "Eq" in kcaudit.shared_conflicts(cc, tt)
    same = Builder()
    same.inductive("Eq", same.const("Type"), "Eq.refl", same.const("Eq"))
    assert kcaudit.shared_conflicts(load(same, tmp_path, "s.ndjson"), tt) == []


def test_forged_shared_declaration_makes_status_not_established(tmp_path):
    c = base_builder()
    c.definition("KC.f", c.const("P"), c.const("pf"))
    t = trusted_builder()
    t.definition("KC.f", t.const("Q"), t.const("P"))                 # the trusted export gives KC.f another body
    rep = kcaudit.build_report(good_facts(), load(c, tmp_path, "c.ndjson"), load(t, tmp_path, "t.ndjson"), NAMES)
    assert rep["status"] == "not established"
    assert "KC.f" in rep["shared_declarations"]["conflicts"]


# ---- freshness

def make_tree(root):
    (root / "KC" / "Data").mkdir(parents=True)
    (root / "KC" / "Claims.lean").write_text("theorem a : True := trivial\n")
    (root / "KC" / "Basic.lean").write_text("def x := 1\n")
    (root / "KC" / "Data" / "Clean.lean").write_text("def cx := 1\n")
    (root / "extra.sh").write_text("echo\n")
    return root


def test_freshness_unchanged_is_fresh(tmp_path):
    tree = make_tree(tmp_path / "lean")
    exp = tmp_path / "claims.ndjson"
    exp.write_text("x\n")
    man = kcaudit.make_manifest(tree, [tree / "extra.sh"], {"claims": exp}, {"image": "sha256:abc", "names": "n"})
    ok, why = kcaudit.freshness(man, tree, [tree / "extra.sh"], {"claims": exp}, {"image": "sha256:abc", "names": "n"})
    assert ok and why == []


def test_source_edit_without_a_new_export_fails_freshness(tmp_path):
    tree = make_tree(tmp_path / "lean")
    exp = tmp_path / "claims.ndjson"
    exp.write_text("x\n")
    man = kcaudit.make_manifest(tree, [tree / "extra.sh"], {"claims": exp}, {"image": "sha256:abc", "names": "n"})
    (tree / "KC" / "Claims.lean").write_text("theorem a : False := sorry\n")      # the source declaration is edited
    ok, why = kcaudit.freshness(man, tree, [tree / "extra.sh"], {"claims": exp}, {"image": "sha256:abc", "names": "n"})
    assert not ok and any("KC/Claims.lean" in w for w in why)


def test_freshness_catches_a_changed_export_a_new_file_and_a_new_image(tmp_path):
    tree = make_tree(tmp_path / "lean")
    exp = tmp_path / "claims.ndjson"
    exp.write_text("x\n")
    ctx = {"image": "sha256:abc", "names": "n"}
    man = kcaudit.make_manifest(tree, [tree / "extra.sh"], {"claims": exp}, ctx)
    exp.write_text("y\n")
    assert not kcaudit.freshness(man, tree, [tree / "extra.sh"], {"claims": exp}, ctx)[0]
    exp.write_text("x\n")
    (tree / "KC" / "Data" / "New.lean").write_text("def n := 2\n")
    ok, why = kcaudit.freshness(man, tree, [tree / "extra.sh"], {"claims": exp}, ctx)
    assert not ok and any("New.lean" in w for w in why)
    (tree / "KC" / "Data" / "New.lean").unlink()
    assert not kcaudit.freshness(man, tree, [tree / "extra.sh"], {"claims": exp}, {"image": "sha256:other", "names": "n"})[0]
    assert kcaudit.freshness(man, tree, [tree / "extra.sh"], {"claims": exp}, ctx)[0]


def test_freshness_without_a_manifest_is_not_fresh(tmp_path):
    tree = make_tree(tmp_path / "lean")
    ok, why = kcaudit.freshness(None, tree, [], {}, {})
    assert not ok and why


# ---- replay classification

@pytest.mark.parametrize("facts,want", [
    ({"rc": 0, "report_text": "Lean default kernel accepts the solution\n", "hash_ok": True}, "accepted"),
    ({"rc": 0, "report_text": "", "hash_ok": True}, "no result"),
    ({"rc": 1, "report_text": "bad\n", "hash_ok": True}, "rejected"),
    ({"rc": 124, "report_text": "", "hash_ok": True}, "no result"),
    ({"rc": 127, "report_text": "", "hash_ok": True}, "could not run"),
    ({"rc": None, "report_text": "", "hash_ok": True}, "could not run"),
    ({"rc": 0, "report_text": "ok\n", "hash_ok": False}, "no result"),
])
def test_classify_replay(facts, want):
    assert kcaudit.classify_replay(facts)[0] == want


# ---- the report as a whole

def good_replays():
    r = {"rc": 0, "report_text": "Lean default kernel accepts the solution\n", "hash_ok": True, "command": "x", "binary_sha256": "b" * 64,
         "toolchain": "Lean (version 4.37.0)", "seconds": 1, "report_sha256": "r" * 64}
    return {"leanchecker": dict(r), "leanchecker-paranoid": dict(r)}


def good_facts():
    return {"replays": good_replays(), "freshness": {"fresh": True, "reasons": []}, "pins_ok": True,
            "stages": [{"stage": "export", "command": "leanexport", "exit_code": 0, "seconds": 1}],
            "export": {"sha256": "e" * 64, "bytes": 10, "exit_code": 0}, "trusted_export": {"sha256": "f" * 64, "bytes": 10, "exit_code": 0},
            "route_a": {}, "could_not_run": None}


def fresh_good(tmp_path):
    b = Builder()
    P = b.const("P")
    b.definition("P", b.const("Prop"), b.const("True"))
    b.axiom("propext", P)
    b.thm("KC.Claims.c1", P, b.const("propext"))
    b.thm("KC.Claims.c2", P, b.const("propext"))
    return load(b, tmp_path, "c.ndjson"), load(trusted_builder(), tmp_path, "t.ndjson")


def test_all_pieces_present_is_established(tmp_path):
    c, t = fresh_good(tmp_path)
    rep = kcaudit.build_report(good_facts(), c, t, NAMES)
    assert rep["status"] == "established", rep["reasons"]
    assert [x["result"] for x in rep["claims"]] == ["accepted", "accepted"]
    assert all(x["route"] == "b" for x in rep["claims"])
    assert kcaudit.check_report_shape(rep) == []


@pytest.mark.parametrize("breaker", ["stale", "one-replay-rejected", "one-replay-missing", "pins", "export-failed"])
def test_each_missing_piece_makes_it_not_established(tmp_path, breaker):
    c, t = fresh_good(tmp_path)
    f = good_facts()
    if breaker == "stale":
        f["freshness"] = {"fresh": False, "reasons": ["KC/Claims.lean changed"]}
    elif breaker == "one-replay-rejected":
        f["replays"]["leanchecker-paranoid"].update(rc=1, report_text="kernel: bad\n")
    elif breaker == "one-replay-missing":
        del f["replays"]["leanchecker"]
    elif breaker == "pins":
        f["pins_ok"] = False
    elif breaker == "export-failed":
        f["export"]["exit_code"] = 1
    rep = kcaudit.build_report(f, c, t, NAMES)
    assert rep["status"] == "not established"
    assert rep["reasons"]
    assert all(x["result"] != "accepted" or x["route"] != "b" for x in rep["claims"])
    assert kcaudit.check_report_shape(rep) == []


def test_could_not_run_reads_route_a_only_and_carries_the_p2_text(tmp_path):
    f = good_facts()
    f["could_not_run"] = "no leanexport in the image"
    f["route_a"] = {"KC.Claims.c1": "accepted", "KC.Claims.c2": "accepted"}
    rep = kcaudit.build_report(f, None, None, NAMES)
    assert rep["status"] == "not established"
    for c in rep["claims"]:
        assert c["route"] == "a" and c["result"] == "accepted" and "P2" in c["p2"]
        assert c["route_b_result"] == "could not run"
    assert kcaudit.check_report_shape(rep) == []


def test_shape_check_refuses_a_claim_without_route_or_with_a_bad_result(tmp_path):
    c, t = fresh_good(tmp_path)
    rep = kcaudit.build_report(good_facts(), c, t, NAMES)
    bad = json.loads(json.dumps(rep))
    bad["claims"][0]["route"] = "c"
    assert kcaudit.check_report_shape(bad)
    bad = json.loads(json.dumps(rep))
    bad["claims"][0]["result"] = "verified"
    assert kcaudit.check_report_shape(bad)
    bad = json.loads(json.dumps(rep))
    bad["claims"][0]["route"] = "a"
    bad["claims"][0]["p2"] = ""
    assert kcaudit.check_report_shape(bad)          # route (a) standing alone must carry the P2 text


def test_report_says_what_it_certifies_and_what_it_does_not(tmp_path):
    c, t = fresh_good(tmp_path)
    rep = kcaudit.build_report(good_facts(), c, t, NAMES)
    assert "P2" in rep["certifies"] and "forge" in rep["certifies"]
    for w in ("library", "emitter", "SHACL", "meaning"):
        assert w in rep["does_not_certify"]


def u4_problems(rep):
    """What U4 reads (its field list): the problems it would name; empty when every field is present and rightly typed."""
    p = []
    if rep.get("route") != "b":
        p.append("route")
    s = rep.get("sources")
    if not (isinstance(s, dict) and s and all(isinstance(k, str) and isinstance(v, str) and len(v) == 64 for k, v in s.items())):
        p.append("sources")
    if not (isinstance(rep.get("freshness"), dict) and isinstance(rep["freshness"].get("export_matches_source"), bool)):
        p.append("freshness.export_matches_source")
    r = rep.get("replays")
    if not (isinstance(r, list) and [x.get("mode") for x in r] == ["default", "paranoid"]):
        p.append("replays")
    else:
        for x in r:
            if x.get("result") not in kcaudit.RESULTS or not (x.get("exit_code") is None or isinstance(x.get("exit_code"), int)):
                p.append("replays.result")
            if x.get("result") != "accepted" and not x.get("cause"):
                p.append("replays.cause")
            if x.get("result") == "accepted" and x.get("cause") is not None:
                p.append("replays.cause-null")
    for c in rep.get("claims", []):
        if not (isinstance(c.get("name"), str) and isinstance(c.get("in_export"), bool) and isinstance(c.get("type_matches"), bool)
                and isinstance(c.get("axioms"), list)):
            p.append("claims." + str(c.get("name")))
    return p


def test_report_has_exactly_the_fields_u4_reads(tmp_path):
    c, t = fresh_good(tmp_path)
    f = good_facts()
    f["sources"] = {"lean/KC/Cx.lean": "a" * 64}
    rep = kcaudit.build_report(f, c, t, NAMES)
    assert u4_problems(rep) == []
    assert rep["freshness"]["export_matches_source"] is True
    assert [x["mode"] for x in rep["replays"]] == ["default", "paranoid"]
    assert all(x["cause"] is None for x in rep["replays"])
    assert rep["claims"][0]["in_export"] is True and rep["claims"][0]["type_matches"] is True and rep["claims"][0]["axioms"] == ["propext"]
    assert rep["sources"] == {"lean/KC/Cx.lean": "a" * 64}


def test_u4_fields_when_things_go_wrong(tmp_path):
    c, t = fresh_good(tmp_path)
    f = good_facts()
    f["sources"] = {"lean/KC/Cx.lean": "a" * 64}
    f["freshness"] = {"fresh": False, "reasons": ["x"]}
    del f["replays"]["leanchecker-paranoid"]
    f["replays"]["leanchecker"].update(rc=1, report_text="bad")
    rep = kcaudit.build_report(f, c, t, NAMES)
    assert u4_problems(rep) == []
    assert rep["freshness"]["export_matches_source"] is False
    assert [x["result"] for x in rep["replays"]] == ["no result", "no result"] and all(x["cause"] for x in rep["replays"])   # stale: none is read
    f["freshness"] = {"fresh": True, "reasons": []}
    rep = kcaudit.build_report(f, c, t, NAMES)
    assert u4_problems(rep) == [] and rep["freshness"]["export_matches_source"] is True
    assert [x["result"] for x in rep["replays"]] == ["rejected", "no result"] and all(x["cause"] for x in rep["replays"])
    rep = kcaudit.build_report(dict(good_facts(), could_not_run="no tool", sources={"lean/KC/Cx.lean": "a" * 64}), None, None, NAMES)
    assert u4_problems(rep) == []
    assert all(x["result"] == "could not run" and x["cause"] for x in rep["replays"])
    assert all(x["in_export"] is False and x["type_matches"] is False and x["axioms"] == [] for x in rep["claims"])


def test_a_statement_that_is_an_axiom_is_not_accepted_as_a_definition(tmp_path):
    c, t = fresh_good(tmp_path)
    ax = trusted_builder()
    ax.axiom("stmt_c3", ax.const("P"))                 # an axiom under a statement name: the trusted environment holds no axiom
    rep = kcaudit.build_report(good_facts(), c, load(ax, tmp_path, "t2.ndjson"), NAMES)
    assert rep["status"] == "not established" and any("not a definition" in r for r in rep["reasons"])
    assert kcaudit.build_report(good_facts(), c, t, NAMES)["status"] == "established"


def test_a_claims_export_that_holds_a_statement_declaration_is_not_established(tmp_path):
    # the claim modules' environment must never include KCStmts: a stmt_ declaration in the claims export means it did
    b = Builder()
    P = b.const("P")
    b.definition("P", b.const("Prop"), b.const("True"))
    b.axiom("propext", P)
    b.thm("KC.Claims.c1", P, b.const("propext"))
    b.thm("KC.Claims.c2", P, b.const("propext"))
    b.definition("stmt_c1", b.const("Prop"), P)
    rep = kcaudit.build_report(good_facts(), load(b, tmp_path, "c.ndjson"), load(trusted_builder(), tmp_path, "t.ndjson"), NAMES)
    assert rep["status"] == "not established" and any("KCStmts" in r for r in rep["reasons"])


def test_the_axiom_check_reads_the_claims_export_only(tmp_path):
    c, t = fresh_good(tmp_path)
    tb = trusted_builder()
    tb.axiom("kc_bogus", tb.const("P"))
    tb.definition("stmt_c4", tb.const("Prop"), tb.const("kc_bogus"))      # the trusted export reaches an axiom outside the list
    rep = kcaudit.build_report(good_facts(), c, load(tb, tmp_path, "t3.ndjson"), NAMES)
    assert rep["axioms"]["outside"] == {} and rep["axioms"]["ok"] is True
    assert "kc_bogus" not in json.dumps(rep["axioms"]["per_claim"])


def test_a_stale_run_reports_no_replay_no_membership_and_no_axioms(tmp_path):
    # the previous run's replays are on disk, accepted; the export is stale now: nothing of them may show as true
    c, t = fresh_good(tmp_path)
    f = good_facts()
    f["freshness"] = {"fresh": False, "reasons": ["KC/Claims.lean changed since the export"]}
    f["sources"] = {"lean/KC/Cx.lean": "a" * 64}
    rep = kcaudit.build_report(f, c, t, NAMES)
    assert rep["status"] == "not established"
    assert any(r.startswith("freshness:") and "KC/Claims.lean" in r for r in rep["reasons"])   # the stale reason itself is named
    assert [(r["result"], r["cause"]) for r in rep["replays"]] == [("no result", "stale export; no replay ran")] * 2
    assert all(r["exit_code"] is None for r in rep["replays"])
    assert rep["axioms"]["ok"] is False and rep["axioms"]["per_claim"] == {}
    assert all(c["in_export"] is False and c["type_matches"] is False and c["axioms"] == [] for c in rep["claims"])
    assert all(c["route"] == "a" for c in rep["claims"])
    assert u4_problems(rep) == []


def test_a_replay_that_did_not_run_in_this_invocation_is_no_result(tmp_path):
    c, t = fresh_good(tmp_path)
    f = good_facts()
    del f["replays"]["leanchecker"]
    rep = kcaudit.build_report(f, c, t, NAMES)
    assert rep["replays"][0]["result"] == "no result" and "did not run" in rep["replays"][0]["cause"]
    assert rep["status"] == "not established"


@pytest.mark.parametrize("axiom", ["sorryAx", "Lean.ofReduceBool", "Lean.trustCompiler"])
def test_sorry_and_native_decide_axioms_are_outside_the_list(tmp_path, axiom):
    b = Builder()
    P = b.const("P")
    b.definition("P", b.const("Prop"), b.const("True"))
    b.axiom(axiom, P)
    b.thm("KC.Claims.c1", P, b.const(axiom))
    b.thm("KC.Claims.c2", P, b.const(axiom))
    e = load(b, tmp_path, "c.ndjson")
    assert kcaudit.axioms_outside(kcaudit.axiom_inventory(e, NAMES)["KC.Claims.c1"]) == [axiom]
    rep = kcaudit.build_report(good_facts(), e, load(trusted_builder(), tmp_path, "t.ndjson"), NAMES)
    assert rep["status"] == "not established" and rep["axioms"]["ok"] is False
    assert [c["result"] for c in rep["claims"]] == ["rejected", "rejected"]
    assert axiom not in kcaudit.ALLOWED_AXIOMS


@pytest.mark.parametrize("rc", [2, 3, 5, 100])
def test_a_nonzero_exit_other_than_the_named_ones_is_rejected_not_accepted(rc):
    # leanchecker documents no code beyond 0 (accepted) and 1 (kernel rejection or malformed export). Any other small non-zero exit is
    # an unexplained refusal and fails closed: rejected, with the code in the cause. 124 is the time limit, 125 to 127 cannot start,
    # 128 and above is a signal.
    res, cause = kcaudit.classify_replay({"rc": rc, "report_text": "Lean default kernel accepts the solution\n", "hash_ok": True})
    assert res == "rejected" and str(rc) in cause


def test_symlinks_under_kc_are_found_and_make_the_report_not_established(tmp_path):
    import os
    tree = make_tree(tmp_path / "lean")
    assert kcaudit.symlinks_under(tree) == []
    os.symlink(str(tree / "KC" / "Basic.lean"), str(tree / "KC" / "Alias.lean"))
    os.symlink(str(tree / "KC" / "Data"), str(tree / "KC" / "DataLink"))
    assert kcaudit.symlinks_under(tree) == ["KC/Alias.lean", "KC/DataLink"]
    c, t = fresh_good(tmp_path)
    f = good_facts()
    f["symlinks"] = kcaudit.symlinks_under(tree)
    rep = kcaudit.build_report(f, c, t, NAMES)
    assert rep["status"] == "not established" and any("symlink" in r and "KC/Alias.lean" in r for r in rep["reasons"])


def test_does_not_certify_names_the_unpinned_data_modules():
    assert "data modules" in kcaudit.DOES_NOT and "forge both" in kcaudit.DOES_NOT


def test_a_repeated_claim_name_is_not_established(tmp_path):
    c, t = fresh_good(tmp_path)
    rep = kcaudit.build_report(good_facts(), c, t, NAMES + ["KC.Claims.c1"])
    assert rep["status"] == "not established" and any("repeated" in r for r in rep["reasons"])
    rep = kcaudit.build_report(good_facts(), c, t, NAMES)
    bad = json.loads(json.dumps(rep))
    bad["claims"].append(dict(bad["claims"][0]))
    assert any("repeated" in p for p in kcaudit.check_report_shape(bad))


def test_an_accepted_replay_has_exit_code_zero(tmp_path):
    c, t = fresh_good(tmp_path)
    rep = kcaudit.build_report(good_facts(), c, t, NAMES)
    assert all(r["exit_code"] == 0 for r in rep["replays"] if r["result"] == "accepted")
    bad = json.loads(json.dumps(rep))
    bad["replays"][0]["exit_code"] = 1
    assert any("exit_code" in p for p in kcaudit.check_report_shape(bad))


def test_sources_are_exactly_the_kc_lean_files(tmp_path):
    tree = make_tree(tmp_path / "lean")
    (tree / "KC" / "notes.txt").write_text("not lean")
    s = kcaudit.current_inputs(tree, [tree / "extra.sh"], {}, {})["sources"]
    assert sorted(s) == ["KC/Basic.lean", "KC/Claims.lean", "KC/Data/Clean.lean"]      # no extras, no non-Lean file, no subset


def test_a_host_hash_that_differs_from_the_container_record_is_not_established(tmp_path):
    c, t = fresh_good(tmp_path)
    f = good_facts()
    f["export"].update(sha256="a" * 64, host_sha256="b" * 64)
    rep = kcaudit.build_report(f, c, t, NAMES)
    assert rep["status"] == "not established" and any("hash differs" in r for r in rep["reasons"])
    f["export"].update(sha256="a" * 64, host_sha256="a" * 64)
    assert kcaudit.build_report(f, c, t, NAMES)["status"] == "established"


def test_shared_declarations_are_counted(tmp_path):
    c, t = fresh_good(tmp_path)
    assert kcaudit.build_report(good_facts(), c, t, NAMES)["shared_declarations"]["checked"] >= 1   # P and Q are in both


def test_read_stages_parses_the_steps_rows(tmp_path):
    p = tmp_path / "stages.tsv"
    p.write_text("build KC/Cx\t0\t1\t-\t-\t-\tlake env lean\nexport\t0\t2\taa\taa\t10\tleanexport X\ntrusted_export\t1\t3\tbb\tcc\t11\tleanexport Y\n")
    s = kcaudit.read_stages(str(p))
    assert [r["stage"] for r in s["stages"]] == ["build KC/Cx", "export", "trusted_export"]
    assert s["export"]["sha256"] == "aa" and s["export"]["bytes"] == 10
    assert s["trusted_export"]["exit_code"] == 1 and s["trusted_export"]["host_sha256"] == "cc"
    assert kcaudit.read_stages(str(tmp_path / "none.tsv"))["export"] == {}


def test_an_export_line_the_reader_cannot_parse_is_not_established(tmp_path):
    c, t = fresh_good(tmp_path)
    (tmp_path / "bad.ndjson").write_text(open(c.path).read() + "not json\n")
    bad = kcaudit.Export(tmp_path / "bad.ndjson")
    assert kcaudit.build_report(good_facts(), bad, t, NAMES)["status"] == "not established"
