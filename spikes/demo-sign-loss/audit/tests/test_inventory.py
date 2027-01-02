"""THROWAWAY SPIKE (S0/WP23-U7): pytest for audit/inventory.py. Written before inventory.py.

The exports here are SYNTHETIC lean4export-3.1.0-shaped NDJSON built in memory (no Lean, no Docker): names, expressions and
declaration lines, enough to exercise membership, the dependency walk, the axiom inventory, the structural comparison, the
replay classification and the verdict logic. The same plants run through real Lean exports in audit/test_audit.sh.
Each plant is a standing row: a true statement under the same name, an extra axiom, sorry, a missing declaration, a tampered
export, a failing or timed-out replay, a stale export, and a comparator result that must never become a formal status.
"""
import hashlib
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import inventory  # noqa: E402

ALLOWED = {"propext", "Classical.choice", "Quot.sound"}


def dumps(o):
    """Compact separators, as lean4export writes them (the comparer and the reader match `"ie":` and `{"in":` literally)."""
    return json.dumps(o, separators=(",", ":"))


class Builder:
    """Builds an export in memory: name, expression and declaration lines in dependency order."""

    def __init__(self):
        self.lines = [dumps({"meta": {"exporter": {"name": "lean4export", "version": "3.1.0"}}})]
        self.names = {}  # string -> id
        self.parts = {}  # (prefix id, component) -> id
        self.nid = 0
        self.nexpr = 0
        self.consts = {}

    def name(self, s):
        if s in self.names:
            return self.names[s]
        pre = 0
        comp = s
        if "." in s:
            head, comp = s.rsplit(".", 1)
            pre = self.name(head)
        self.nid += 1
        i = self.nid
        self.names[s] = i
        self.lines.append(dumps({"in": i, "str": {"pre": pre, "str": comp}}))
        return i

    def name_parts(self, parts):
        """A name built from its COMPONENTS: ("X", "b") is X.b; ("X.b",) is the single component «X.b»."""
        pre = 0
        for p in parts:
            key = (pre, p)
            if key not in self.parts:
                self.nid += 1
                self.parts[key] = self.nid
                self.lines.append(dumps({"in": self.nid, "str": {"pre": pre, "str": p}}))
            pre = self.parts[key]
        return pre

    def _e(self, body):
        k = self.nexpr
        self.nexpr += 1
        body = dict(body)
        body["ie"] = k
        self.lines.append(dumps(body))
        return k

    def sort0(self):
        return self._e({"sort": 0})

    def const(self, s):
        return self._e({"const": {"name": self.name(s), "us": []}})

    def app(self, f, a):
        return self._e({"app": {"fn": f, "arg": a}})

    def pi(self, ty, body, binder="x", info="default"):
        return self._e({"forallE": {"binderInfo": info, "body": body, "name": self.name(binder), "type": ty}})

    def nat(self, n):
        return self._e({"natVal": n})

    def axiom(self, s, ty):
        self.lines.append(dumps({"axiom": {"isUnsafe": False, "levelParams": [], "name": self.name(s), "type": ty}}))

    def thm(self, s, ty, val):
        n = self.name(s)
        self.lines.append(dumps({"thm": {"all": [n], "levelParams": [], "name": n, "type": ty, "value": val}}))

    def defn(self, s, ty, val):
        n = self.name(s)
        self.lines.append(dumps({"def": {"all": [n], "hints": "abbrev", "levelParams": [], "name": n, "safety": "safe", "type": ty, "value": val}}))

    def inductive(self, s, ctor, ty, cty):
        n, c = self.name(s), self.name(ctor)
        r = self.name(s + ".rec")
        self.lines.append(dumps({"inductive": {
            "ctors": [{"cidx": 0, "induct": n, "isUnsafe": False, "levelParams": [], "name": c, "numFields": 0, "numParams": 0, "type": cty}],
            "recs": [{"all": [n], "isUnsafe": False, "k": True, "levelParams": [], "name": r, "numIndices": 0, "numMinors": 1, "numMotives": 1,
                      "numParams": 0, "rules": [{"ctor": c, "nfields": 0, "rhs": cty}], "type": ty}],
            "types": [{"all": [n], "ctors": [c], "isRec": False, "isReflexive": False, "isUnsafe": False, "levelParams": [], "name": n,
                       "numIndices": 0, "numNested": 0, "numParams": 0, "type": ty}]}}))

    def write(self, path, text=None):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text if text is not None else "\n".join(self.lines) + "\n")
        return path


def base():
    """P : Prop; the std axioms; theorem `magnitude : P := propext`-shaped uses are built per test."""
    b = Builder()
    prop = b.sort0()
    b.inductive("P", "P.intro", prop, b.const("P"))  # P : Prop, an inductive: no axiom of its own
    for a in ("propext", "Classical.choice", "Quot.sound", "cheat", "sorryAx"):
        b.axiom(a, prop)
    return b


def thm_using(b, name, used):
    """A theorem `name : P` whose value mentions the constant `used`."""
    ty = b.const("P")
    val = b.const(used)
    b.thm(name, ty, val)


def test_member_and_allowed_axioms(tmp_path):
    b = base()
    thm_using(b, "magnitude", "propext")
    inv = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["magnitude"])
    r = inv["names"]["magnitude"]
    assert r["member"] is True and r["kind"] == "thm"
    assert r["axioms"] == ["propext"]
    assert inventory.axioms_allowed(r["axioms"]) is True


def test_extra_axiom_is_listed_and_not_allowed(tmp_path):
    b = base()
    thm_using(b, "magnitude", "cheat")
    r = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["magnitude"])["names"]["magnitude"]
    assert r["axioms"] == ["cheat"]
    assert inventory.axioms_allowed(r["axioms"]) is False


def test_sorry_is_listed_and_not_allowed(tmp_path):
    b = base()
    thm_using(b, "magnitude", "sorryAx")
    r = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["magnitude"])["names"]["magnitude"]
    assert "sorryAx" in r["axioms"]
    assert inventory.axioms_allowed(r["axioms"]) is False


def test_axioms_are_found_through_dependencies(tmp_path):
    b = base()
    prop = b.const("P")
    b.thm("lemma1", prop, b.const("cheat"))
    b.defn("helper", prop, b.const("lemma1"))
    thm_using(b, "magnitude", "helper")
    r = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["magnitude"])["names"]["magnitude"]
    assert r["axioms"] == ["cheat"]
    assert r["closure_size"] >= 3


def test_axioms_are_found_through_applications_and_binders(tmp_path):
    b = base()
    prop = b.const("P")
    bound = b.pi(prop, b.app(b.const("P"), b.const("cheat")))
    b.thm("magnitude", prop, bound)
    r = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["magnitude"])["names"]["magnitude"]
    assert r["axioms"] == ["cheat"]


def test_missing_declaration_is_not_a_member(tmp_path):
    b = base()
    thm_using(b, "magnitude", "propext")
    inv = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["magnitude", "cancellation"])
    assert inv["names"]["cancellation"]["member"] is False
    assert inv["names"]["cancellation"]["axioms"] == []
    assert inv["names"]["magnitude"]["member"] is True


def test_inductive_block_members_and_kind(tmp_path):
    b = base()
    prop = b.const("P")
    b.inductive("Mk", "Mk.mk", prop, prop)
    inv = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["Mk", "Mk.mk", "Mk.rec"])
    for n in ("Mk", "Mk.mk", "Mk.rec"):
        assert inv["names"][n]["member"] is True
    assert inv["names"]["Mk.mk"]["kind"] == "inductive"


def test_unresolved_constant_is_reported(tmp_path):
    b = base()
    prop = b.const("P")
    b.thm("magnitude", prop, b.const("neverDeclared"))
    r = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["magnitude"])["names"]["magnitude"]
    assert r["unresolved"] == ["neverDeclared"]


def test_declaration_count(tmp_path):
    b = base()
    thm_using(b, "magnitude", "propext")
    inv = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["magnitude"])
    assert inv["declarations"] == 7  # six axioms and one theorem


def test_quot_lines_count_as_one_declaration(tmp_path):
    """Observed against lean4lean 3.1.0: an export with four `quot` lines (Quot, Quot.mk, Quot.lift, Quot.ind) is reported as one
    declaration for the whole quotient package (10931 declaration lines, `checked 10928 declarations`)."""
    b = base()
    prop = b.const("P")
    for i, kind in enumerate(("type", "ctor", "lift", "ind")):
        n = b.name("Quot" if i == 0 else "Quot." + kind)
        b.lines.append(dumps({"quot": {"kind": kind, "levelParams": [], "name": n, "type": prop}}))
    thm_using(b, "magnitude", "propext")
    inv = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["magnitude", "Quot.lift"])
    assert inv["declarations"] == 8  # the inductive, five axioms, one theorem, and one quotient package
    assert inv["names"]["Quot.lift"]["member"] is True and inv["names"]["Quot.lift"]["kind"] == "quot"


def test_structural_equal_ignores_binder_names(tmp_path):
    a, c = base(), base()
    ta = a.pi(a.const("P"), a.const("P"), binder="x")
    tc = c.pi(c.const("P"), c.const("P"), binder="y", info="implicit")
    a.thm("magnitude", ta, a.const("propext"))
    c.thm("magnitude", tc, c.const("propext"))
    pa, pc = a.write(str(tmp_path / "a.ndjson")), c.write(str(tmp_path / "c.ndjson"))
    assert inventory.structural(pa, "magnitude", pc, "magnitude")[0] == "equal"


def test_true_statement_under_the_same_name_is_different(tmp_path):
    """The plant: a different but true declaration exported as `magnitude`."""
    a, c = base(), base()
    a.thm("magnitude", a.const("P"), a.const("propext"))
    c.axiom("Q", c.sort0())
    c.thm("magnitude", c.const("Q"), c.const("propext"))
    pa, pc = a.write(str(tmp_path / "a.ndjson")), c.write(str(tmp_path / "c.ndjson"))
    res, _ = inventory.structural(pa, "magnitude", pc, "magnitude")
    assert res == "different"


def test_structural_no_result_when_a_side_is_missing(tmp_path):
    a = base()
    a.thm("magnitude", a.const("P"), a.const("propext"))
    pa = a.write(str(tmp_path / "a.ndjson"))
    assert inventory.structural(pa, "magnitude", pa, "absent")[0] == "no result"
    garbage = tmp_path / "g.ndjson"
    garbage.write_text("not json at all\n")
    assert inventory.structural(pa, "magnitude", str(garbage), "magnitude")[0] == "no result"


def test_structural_against_an_axiom_statement(tmp_path):
    """The recipe statement is the TYPE of an axiom `stmt_<name>` in the trusted export."""
    t, c = base(), base()
    t.axiom("stmt_magnitude", t.const("P"))
    c.thm("magnitude", c.const("P"), c.const("propext"))
    pt, pc = t.write(str(tmp_path / "t.ndjson")), c.write(str(tmp_path / "c.ndjson"))
    assert inventory.structural(pt, "stmt_magnitude", pc, "magnitude")[0] == "equal"


def test_garbage_export_has_no_members(tmp_path):
    p = tmp_path / "g.ndjson"
    p.write_text("not json at all\n")
    inv = inventory.inventory(str(p), ["magnitude"])
    assert inv["names"]["magnitude"]["member"] is False
    assert inv["declarations"] == 0


# ---- replay classification: exit codes and the tool's own report, never prose matching

def tool(**kw):
    t = {"tool": "leanchecker", "ran": True, "hash_verified": True, "exit_code": 0, "report_bytes": 41, "reported_declarations": None}
    t.update(kw)
    return t


def test_classify_accepted():
    assert inventory.classify_tool(tool(), 10)[0] == "accepted"


def test_classify_rejected_on_exit_one():
    assert inventory.classify_tool(tool(exit_code=1), 10)[0] == "rejected"


def test_classify_timeout_is_no_result():
    assert inventory.classify_tool(tool(exit_code=124), 10)[0] == "no result (timeout)"


def test_classify_crash_is_no_result():
    assert inventory.classify_tool(tool(exit_code=137), 10)[0] == "no result (crash)"
    assert inventory.classify_tool(tool(exit_code=139), 10)[0] == "no result (crash)"


def test_classify_hash_mismatch_is_no_result_and_nothing_ran():
    assert inventory.classify_tool(tool(ran=False, hash_verified=False, exit_code=None), 10)[0] == "no result (export hash mismatch)"


def test_classify_empty_report_is_not_accepted():
    assert inventory.classify_tool(tool(report_bytes=0), 10)[0] != "accepted"


def test_classify_count_mismatch_is_no_result():
    """lean4lean prints how many declarations it checked; a count that is not the export's is not a replay of it."""
    assert inventory.classify_tool(tool(tool="lean4lean", reported_declarations=10), 10)[0] == "accepted"
    assert inventory.classify_tool(tool(tool="lean4lean", reported_declarations=3), 10)[0] == "no result (declaration count mismatch)"
    assert inventory.classify_tool(tool(tool="lean4lean", reported_declarations=None), 10)[0] == "no result (no declaration count in the report)"


def test_parse_lean4lean_count_reads_only_the_fixed_line():
    assert inventory.parse_checked_count("checked 284 declarations\n") == 284
    assert inventory.parse_checked_count("note\nchecked 12 declarations\n") == 12
    assert inventory.parse_checked_count("checked many declarations") is None
    assert inventory.parse_checked_count("") is None


# ---- the verdict

def records(**over):
    names = ["magnitude", "Real.sqrt_sq_eq_abs"]
    r = {
        "names": names,
        "freshness": {"fresh": True, "sources": {"Claims.lean": {"current": "a", "recorded": "a"}}},
        "exports": {"audit": {"file": "audit.ndjson", "sha256_recorded": "h", "sha256_host": "h", "exit_code": 0}},
        "export_declarations": 10,
        "tools": [tool(tool=t, command="c", version="v", report_sha256="r", seconds=1) for t in ("leanchecker", "leanchecker-paranoid")]
        + [tool(tool="lean4lean", command="c", version="v", report_sha256="r", seconds=1, reported_declarations=10, report_bytes=25)],
        "inventory": {n: {"member": True, "kind": "thm", "axioms": ["propext"], "closure_size": 5, "unresolved": []} for n in names},
        "structural": {n: {"result": "equal", "reason": "", "against": "trusted"} for n in names},
    }
    r.update(over)
    return r


def test_report_passes_when_everything_holds():
    rep = inventory.build_report(records())
    assert rep["result"] == "pass"
    assert all(d["route"] == "b" and d["result"] == "accepted" for d in rep["declarations"])
    assert all(t["route"] == "b" and t["result"] == "accepted" for t in rep["tools"])
    assert rep["route"] == "b" and rep["caveat"]
    assert all(d["accepted_by"] == ["leanchecker", "leanchecker-paranoid", "lean4lean"] for d in rep["declarations"])


def test_report_missing_declaration_does_not_pass():
    r = records()
    r["inventory"]["magnitude"] = {"member": False, "kind": None, "axioms": [], "closure_size": 0, "unresolved": []}
    rep = inventory.build_report(r)
    assert rep["result"] != "pass"
    d = {x["name"]: x for x in rep["declarations"]}["magnitude"]
    assert d["result"] == "not accepted" and "not a member" in " ".join(d["reasons"])


def test_report_extra_axiom_does_not_pass():
    r = records()
    r["inventory"]["magnitude"]["axioms"] = ["propext", "cheat"]
    rep = inventory.build_report(r)
    d = {x["name"]: x for x in rep["declarations"]}["magnitude"]
    assert rep["result"] != "pass" and d["result"] == "not accepted"
    assert d["axioms"] == ["propext", "cheat"] and d["axioms_within_allowlist"] is False


def test_report_sorry_does_not_pass():
    r = records()
    r["inventory"]["magnitude"]["axioms"] = ["sorryAx"]
    assert inventory.build_report(r)["result"] != "pass"


def test_report_different_statement_does_not_pass():
    r = records()
    r["structural"]["magnitude"] = {"result": "different", "reason": "canonical forms differ", "against": "trusted"}
    rep = inventory.build_report(r)
    d = {x["name"]: x for x in rep["declarations"]}["magnitude"]
    assert rep["result"] != "pass" and d["result"] == "not accepted" and d["structural_type"]["result"] == "different"


def test_report_no_structural_result_does_not_pass():
    r = records()
    r["structural"]["magnitude"] = {"result": "no result", "reason": "export hash mismatch", "against": "trusted"}
    assert inventory.build_report(r)["result"] != "pass"


def test_report_failed_replay_does_not_pass():
    r = records()
    r["tools"][2]["exit_code"] = 1
    rep = inventory.build_report(r)
    assert rep["result"] != "pass"
    assert {x["name"]: x for x in rep["declarations"]}["magnitude"]["accepted_by"] == ["leanchecker", "leanchecker-paranoid"]


def test_report_timed_out_replay_does_not_pass():
    r = records()
    r["tools"][1]["exit_code"] = 124
    rep = inventory.build_report(r)
    assert rep["result"] != "pass"
    assert [t["result"] for t in rep["tools"]][1] == "no result (timeout)"


def test_report_tampered_export_gives_no_result():
    r = records()
    r["exports"]["audit"]["sha256_host"] = "different"
    for t in r["tools"]:
        t.update(ran=False, hash_verified=False, exit_code=None)
    rep = inventory.build_report(r)
    assert rep["result"] != "pass"
    assert all(t["result"] == "no result (export hash mismatch)" for t in rep["tools"])
    assert all(d["result"] == "not accepted" for d in rep["declarations"])


def test_report_stale_export_says_so():
    r = records(freshness={"fresh": False, "sources": {"Claims.lean": {"current": "b", "recorded": "a"}}})
    rep = inventory.build_report(r)
    assert rep["result"] == "stale export: re-export required"


def test_report_failed_export_exit_does_not_pass():
    r = records()
    r["exports"]["audit"]["exit_code"] = 1
    assert inventory.build_report(r)["result"] != "pass"


def test_report_unresolved_constant_does_not_pass():
    r = records()
    r["inventory"]["magnitude"]["unresolved"] = ["X"]
    assert inventory.build_report(r)["result"] != "pass"


def test_comparator_result_never_becomes_a_formal_status():
    """Route (c) and the trial are evidence only: a comparator record 'accepted' cannot make a failing report pass, and the report
    states it consulted no comparator."""
    r = records()
    r["inventory"]["magnitude"]["member"] = False
    cmp_ = {"attempts": [{"route": "c", "result": "accepted"}, {"route": "trial (evidence only)", "result": "accepted"}]}
    rep = inventory.build_report(r, comparator=cmp_)
    assert rep["result"] != "pass"
    assert rep["formal_status"]["comparator_consulted"] is False
    assert "comparator" not in dumps({k: v for k, v in rep.items() if k not in ("formal_status", "caveat")}).lower()


def test_comparator_document_is_labelled_evidence_only(tmp_path):
    doc = inventory.comparator_document(
        lake={"command": "lake comparator", "exit_code": 2, "result": "could not run", "stderr_sha256": "x"},
        trial={"command": "con-leche --compare C S", "exit_code": 0, "result": "accepted"},
    )
    assert doc["attempts"][0]["route"] == "c" and doc["attempts"][1]["route"] == "trial (evidence only)"
    assert all(a["result"] in ("accepted", "rejected", "could not run") for a in doc["attempts"])
    assert doc["formal_checked"] is False and doc["evidence_only"] is True
    for a in doc["attempts"]:
        assert a["formal_checked"] is False


def test_comparator_result_words_are_mapped_from_exit_codes():
    assert inventory.comparator_result("lake", 0) == "accepted"
    assert inventory.comparator_result("lake", 1) == "rejected"
    assert inventory.comparator_result("lake", 2) == "could not run"
    assert inventory.comparator_result("lake", 127) == "could not run"
    assert inventory.comparator_result("con-leche", 0) == "accepted"
    assert inventory.comparator_result("con-leche", 1) == "rejected"
    for rc in (2, 3, 124, 137, None):
        assert inventory.comparator_result("con-leche", rc) == "could not run"


# ---- harvest: the host copies out only named regular files from a directory a container wrote

def _scratch(tmp_path):
    s, d = tmp_path / "scratch", tmp_path / "dest"
    s.mkdir(), d.mkdir()
    return s, d


def test_harvest_copies_a_named_regular_file(tmp_path):
    s, d = _scratch(tmp_path)
    (s / "report.txt").write_text("hello")
    res = inventory.harvest(str(s), str(d), ["report.txt", "absent"], 1000)
    assert res["report.txt"] == "ok" and res["absent"] == "missing"
    assert (d / "report.txt").read_text() == "hello" and not (d / "report.txt").is_symlink()


def test_harvest_refuses_a_symlink_to_a_sentinel_outside(tmp_path):
    """The plant: a container leaves a symlink in its scratch directory pointing at a sentinel outside it."""
    s, d = _scratch(tmp_path)
    sentinel = tmp_path / "sentinel"
    sentinel.write_text("original")
    (s / "report.txt").symlink_to(sentinel)
    res = inventory.harvest(str(s), str(d), ["report.txt"], 1000)
    assert res["report.txt"].startswith("refused")
    assert not (d / "report.txt").exists() and sentinel.read_text() == "original"


def test_harvest_refuses_a_symlinked_directory_and_a_directory(tmp_path):
    s, d = _scratch(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "x").write_text("secret")
    (s / "linkdir").symlink_to(outside)
    (s / "realdir").mkdir()
    res = inventory.harvest(str(s), str(d), ["linkdir", "realdir", "../outside/x", "a/b", ""], 1000)
    assert all(v.startswith("refused") for v in res.values()), res
    assert list(d.iterdir()) == []


def test_harvest_refuses_a_scratch_directory_that_is_a_symlink(tmp_path):
    real, d = tmp_path / "real", tmp_path / "dest"
    real.mkdir(), d.mkdir()
    (real / "f").write_text("x")
    link = tmp_path / "link"
    link.symlink_to(real)
    assert inventory.harvest(str(link), str(d), ["f"], 1000)["f"].startswith("refused")


def test_harvest_never_writes_through_a_symlink_at_the_destination(tmp_path):
    s, d = _scratch(tmp_path)
    sentinel = tmp_path / "sentinel"
    sentinel.write_text("original")
    (d / "f").symlink_to(sentinel)
    (s / "f").write_text("new")
    assert inventory.harvest(str(s), str(d), ["f"], 1000)["f"] == "ok"
    assert sentinel.read_text() == "original" and not (d / "f").is_symlink()


def test_harvest_truncates_at_the_size_limit_and_says_so(tmp_path):
    s, d = _scratch(tmp_path)
    (s / "f").write_text("x" * 50)
    res = inventory.harvest(str(s), str(d), ["f"], 10)
    assert res["f"].startswith("ok (truncated")
    assert len((d / "f").read_text()) == 10


def test_sha256_file(tmp_path):
    p = tmp_path / "f"
    p.write_bytes(b"abc")
    assert inventory.sha256_file(str(p)) == hashlib.sha256(b"abc").hexdigest()


# ---- fix pass: names are keyed by their COMPONENT TUPLE, not by the rendered string

def _two_names(b, parts_a, parts_b):
    prop = b.sort0()
    for parts in (parts_a, parts_b):
        nid = b.name_parts(parts)
        b.lines.append(dumps({"axiom": {"isUnsafe": False, "levelParams": [], "name": nid, "type": prop}}))


def test_a_dotted_name_matches_only_its_own_component_tuple(tmp_path):
    """`X.b` is the components (X, b); `«X.b»` is the single component "X.b". A request for X.b must not find the latter."""
    b = Builder()
    _two_names(b, ("Y", "c"), ("X.b",))
    inv = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["X.b", "Y.c"])
    assert inv["names"]["Y.c"]["member"] is True
    assert inv["names"]["X.b"]["member"] is False
    assert inv["ambiguous_names"] == []


def test_an_export_holding_both_X_b_and_guillemet_X_b_is_refused(tmp_path):
    """The plant: the same rendered string for two different names. The export is ambiguous and the audit must not pass."""
    b = Builder()
    _two_names(b, ("X", "b"), ("X.b",))
    inv = inventory.inventory(b.write(str(tmp_path / "e.ndjson")), ["X.b"])
    assert inv["ambiguous_names"] == ["X.b"]
    r = records(ambiguous_names=inv["ambiguous_names"])
    rep = inventory.build_report(r)
    assert rep["result"] != "pass"
    assert all("ambiguous" in " ".join(d["reasons"]) for d in rep["declarations"])


def test_structural_refuses_an_ambiguous_export(tmp_path):
    a, c = Builder(), Builder()
    _two_names(a, ("X", "b"), ("X.b",))
    _two_names(c, ("Z",), ("Z2",))
    pa, pc = a.write(str(tmp_path / "a.ndjson")), c.write(str(tmp_path / "c.ndjson"))
    res, why = inventory.structural(pa, "X.b", pc, "Z")
    assert res == "no result" and "ambiguous" in why


# ---- fix pass: freshness covers every input, not only the three sources

def _manifest(**over):
    m = {"sources": {"Claims.lean": "a", "Refutation.lean": "b", "Roundtrip.lean": "c"},
         "names": list(inventory.NAMES),
         "inputs": {"statements.sh": "s", "Audit.lean": "u", "Statements.lean": "t", "image": "sha256:img"}}
    m.update(over)
    return m


def _srcs(tmp_path):
    for n, t in (("Claims.lean", "a"), ("Refutation.lean", "b"), ("Roundtrip.lean", "c")):
        (tmp_path / n).write_text(t)
    return str(tmp_path), str(tmp_path / "Roundtrip.lean")


def _same_sources(tmp_path, monkeypatch):
    claims, rt = _srcs(tmp_path)
    monkeypatch.setattr(inventory, "sha256_file", lambda p: {"Claims.lean": "a", "Refutation.lean": "b", "Roundtrip.lean": "c"}[os.path.basename(p)])
    return claims, rt


def test_freshness_is_fresh_when_every_input_matches(tmp_path, monkeypatch):
    claims, rt = _same_sources(tmp_path, monkeypatch)
    fr = inventory.freshness(_manifest(), claims, rt, inputs=dict(_manifest()["inputs"]))
    assert fr["fresh"] is True and fr["unhashed"] == []


@pytest.mark.parametrize("key", ["statements.sh", "Audit.lean", "Statements.lean", "image"])
def test_freshness_fails_when_any_input_changes(tmp_path, monkeypatch, key):
    claims, rt = _same_sources(tmp_path, monkeypatch)
    cur = dict(_manifest()["inputs"])
    cur[key] = "changed"
    fr = inventory.freshness(_manifest(), claims, rt, inputs=cur)
    assert fr["fresh"] is False and fr["inputs"][key]["current"] == "changed"


def test_freshness_fails_when_the_names_list_differs_from_NAMES(tmp_path, monkeypatch):
    claims, rt = _same_sources(tmp_path, monkeypatch)
    fr = inventory.freshness(_manifest(names=["magnitude"]), claims, rt, inputs=dict(_manifest()["inputs"]))
    assert fr["fresh"] is False and fr["names"]["recorded"] == ["magnitude"]


def test_freshness_says_which_input_could_not_be_hashed(tmp_path, monkeypatch):
    claims, rt = _same_sources(tmp_path, monkeypatch)
    cur = dict(_manifest()["inputs"], image="unavailable")
    fr = inventory.freshness(_manifest(inputs=dict(_manifest()["inputs"], image="unavailable")), claims, rt, inputs=cur)
    assert fr["unhashed"] == ["image"]
    rep = inventory.build_report(records(freshness=fr))
    assert "could not be hashed" in rep["caveat"] and "image" in rep["caveat"]


def test_an_old_manifest_without_inputs_is_not_fresh(tmp_path, monkeypatch):
    claims, rt = _same_sources(tmp_path, monkeypatch)
    m = _manifest()
    del m["inputs"]
    assert inventory.freshness(m, claims, rt, inputs=dict(_manifest()["inputs"]))["fresh"] is False


# ---- fix pass: labels

def test_report_states_that_the_replay_is_all_or_nothing():
    rep = inventory.build_report(records())
    assert "all-or-nothing" in rep["replay_semantics"] and "every" in rep["replay_semantics"]


def test_exit_one_reads_rejected_or_unreadable():
    assert "rejected or unreadable" in inventory.classify_tool(tool(exit_code=1), 10)[1]


def test_leanchecker_acceptance_basis_is_stated():
    rep = inventory.build_report(records())
    basis = {t["tool"]: t["acceptance_basis"] for t in rep["tools"]}
    for n in ("leanchecker", "leanchecker-paranoid"):
        assert "no declaration count" in basis[n] and "exit 0" in basis[n] and "membership" in basis[n]
    assert "declaration count" in basis["lean4lean"] and "no declaration count" not in basis["lean4lean"]


def test_scope_notes_do_not_overclaim():
    rep = inventory.build_report(records(names=["magnitude", "roundtrip", "Real.sqrt_sq_eq_abs"]))
    notes = {d["name"]: d["p2_note"] for d in rep["declarations"]}
    for n, t in notes.items():
        assert "skipKernelTC" in t and "forged-.olean" in t and "#axioms_json" in t, n
        assert "exporter and the replay kernels remain trusted" in t, n
    assert "not that the source is right" in notes["roundtrip"]
    assert "not that the source is right" not in notes["magnitude"]


def test_report_lists_each_reference_export_with_whether_artefact_code_ran():
    rep = inventory.build_report(records())
    refs = {r["label"]: r for r in rep["reference_exports"]}
    assert refs["trusted"]["ran_artefact_code"] is False and refs["mathlib"]["ran_artefact_code"] is False
    assert refs["source"]["ran_artefact_code"] is True
    assert "not that the source is right" in refs["source"]["shows"]
    assert "ran no artefact code" in rep["caveat"]


# ---- fix pass: one run at a time, and the hash is re-checked per replay

def test_a_second_lock_on_the_same_file_is_refused(tmp_path):
    p = str(tmp_path / "lock")
    fd1 = os.open(p, os.O_CREAT | os.O_WRONLY)
    fd2 = os.open(p, os.O_CREAT | os.O_WRONLY)
    try:
        assert inventory.try_lock(fd1) is True
        assert inventory.try_lock(fd2) is False
    finally:
        os.close(fd1)
        os.close(fd2)


def test_a_tool_record_whose_own_hash_recheck_failed_has_no_result(tmp_path):
    d = tmp_path / ".exports" / "replay" / "leanchecker"
    d.mkdir(parents=True)
    (d / "rc").write_text("0")
    (d / "report.txt").write_text("Lean default kernel accepts the solution\n")
    (d / "hash_ok").write_text("0")
    recs = inventory.tool_records(str(tmp_path), {"audit": {"ok": True}})
    t = [x for x in recs if x["tool"] == "leanchecker"][0]
    assert t["hash_verified"] is False
    assert inventory.classify_tool(t, 10)[0] == "no result (export hash mismatch)"
