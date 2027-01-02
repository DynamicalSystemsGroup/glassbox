"""R8 (S0/WP25-U4): four statuses from one verdict record, each from its own evidence, none standing in for another.

Every test works on copies under tmp_path (never the committed evidence) and needs no docker and no uv. The evidence is the
committed run's own files (shape record, Lean capture, bridge record, the Turtle, the Lean sources, the packaged shapes),
copied, so a test that edits one edits a copy.
"""

import copy
import json
import re
import shutil
import sys
from pathlib import Path

import pytest
from status import verdict

SPIKE = Path(__file__).resolve().parents[1]
COPIED = [
    "semweb/out/shacl_record.json",
    "semweb/out/owl_rl.json",
    "lean/captures/results.json",
    "bridge/out/bridge.json",
    "complex/out/clean.ttl",
]
KEYS = ("formal", "replay", "shape", "same")
FORBIDDEN = re.compile(r"\b(valid|verified|confirmed|proved)\b", re.IGNORECASE)


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "spike"
    for rel in COPIED:
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SPIKE / rel, r / rel)
    shutil.copytree(SPIKE / "lean" / "KC", r / "lean" / "KC")
    (r / "shapes").mkdir()
    from semweb.shapes_pkg import SHAPES_NAME, packaged

    (r / "shapes" / SHAPES_NAME).write_text(packaged()["shapes_text"], encoding="utf-8")
    # the capture U5 is adding carries a `sources` map; the committed one does not yet (a test below uses that)
    edit_json(
        r / "lean/captures/results.json", lambda d: d.update(sources=lean_sources(r))
    )
    return r


def lean_sources(r):
    return {
        p.relative_to(r).as_posix(): verdict.sha256_hex(p.read_bytes())
        for p in sorted((r / "lean" / "KC").rglob("*.lean"))
    }


def paths_for(r):
    return verdict.Paths(root=r, shapes="shapes/kc_core_shapes.ttl")


def run(r, checkers=None):
    rec = verdict.collect(paths_for(r), checkers=checkers)
    return rec, verdict.statuses_from(rec, paths_for(r))


def edit_json(path, fn):
    doc = json.loads(path.read_text())
    fn(doc)
    path.write_text(json.dumps(doc, indent=1))


def set_clean_shacl(doc, **kw):
    for rec in doc["records"]:
        if rec["label"] == "clean":
            rec.update(kw)


def good_audit(r):
    srcs = {
        str(p.relative_to(r)): verdict.sha256_hex(p.read_bytes())
        for p in sorted((r / "lean" / "KC").rglob("*.lean"))
    }
    names = ["KC.Claims.clean_wellFormed", "KC.Claims.clean_counts"]
    return {
        "route": "b",
        "sources": srcs,
        "export": {"sha256": "0" * 64},
        "freshness": {"export_matches_source": True},
        "replays": [
            {"mode": "default", "result": "accepted", "exit_code": 0, "cause": None},
            {"mode": "paranoid", "result": "accepted", "exit_code": 0, "cause": None},
        ],
        "claims": [
            {
                "name": n,
                "in_export": True,
                "type_matches": True,
                "axioms": ["propext", "Classical.choice"],
            }
            for n in names
        ],
    }


def write_audit(r, doc):
    p = r / "audit" / "report.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(doc))


def test_the_committed_evidence_gives_four_separate_statuses(root):
    _, st = run(root)
    assert set(st) == set(KEYS)
    assert (st["formal"]["word"], st["formal"]["route"]) == ("accepted", "a")
    assert "P2" in st["formal"]["caveat"]
    assert st["shape"]["word"] == "conforms"
    assert st["same"]["word"] == "agrees"
    assert st["replay"]["word"] == "not established"
    assert st["replay"]["cause"] == "route (b) evidence missing"


def test_flipping_the_shacl_record_leaves_the_other_three_unchanged(root):
    _, before = run(root)
    edit_json(
        root / "semweb/out/shacl_record.json",
        lambda d: set_clean_shacl(d, conforms=False, status="does not conform"),
    )
    _, after = run(root)
    assert after["shape"]["word"] == "does not conform" != before["shape"]["word"]
    for k in ("formal", "replay", "same"):
        assert after[k] == before[k]


def test_flipping_the_lean_capture_leaves_the_other_three_unchanged(root):
    _, before = run(root)
    edit_json(
        root / "lean/captures/results.json",
        lambda d: d.update(ok=False, pin_overridden=True),
    )
    _, after = run(root)
    assert after["formal"]["word"] == "not established"
    for k in ("shape", "replay", "same"):
        assert after[k] == before[k]


def test_adding_the_audit_leaves_the_other_three_unchanged(root):
    _, before = run(root)
    write_audit(root, good_audit(root))
    _, after = run(root)
    assert (after["replay"]["word"], after["replay"]["route"]) == ("accepted", "b")
    for k in ("formal", "shape", "same"):
        assert after[k] == before[k]


EVIDENCE = {
    "formal": ("lean/captures/results.json", "not established"),
    "shape": ("semweb/out/shacl_record.json", "no result"),
    "same": ("bridge/out/bridge.json", "not established"),
}


@pytest.mark.parametrize("key", sorted(EVIDENCE))
def test_removing_an_evidence_file_gives_not_established_with_the_cause(root, key):
    rel, word = EVIDENCE[key]
    (root / rel).unlink()
    _, st = run(root)
    assert st[key]["word"] == word
    assert "missing" in st[key]["cause"] and rel in st[key]["cause"]
    assert st[key]["evidence"][0]["sha256"] is None


def test_a_removed_audit_report_is_the_named_cause(root):
    write_audit(root, good_audit(root))
    (root / "audit" / "report.json").unlink()
    _, st = run(root)
    assert (st["replay"]["word"], st["replay"]["cause"]) == (
        "not established",
        "route (b) evidence missing",
    )


def test_an_unreadable_evidence_file_is_no_result(root):
    (root / "semweb/out/shacl_record.json").write_text("{ not json")
    _, st = run(root)
    assert st["shape"]["word"] == "no result"
    assert "unreadable" in st["shape"]["cause"]


CRASH = [sys.executable, "-c", "raise SystemExit(3)"]
HANG = [sys.executable, "-c", "import time; time.sleep(60)"]


@pytest.mark.parametrize("key", ["shape", "formal", "same"])
def test_a_crashing_checker_is_no_result_even_with_old_evidence_on_disk(root, key):
    _, before = run(root)
    _, st = run(root, checkers={key: {"argv": CRASH, "timeout": 20}})
    assert st[key]["word"] == "no result"
    assert "crash" in st[key]["cause"] and "3" in st[key]["cause"]
    for other in set(KEYS) - {key}:
        assert st[other] == before[other]


@pytest.mark.parametrize("key", ["shape", "formal"])
def test_a_checker_that_times_out_is_no_result_with_the_cause(root, key):
    _, st = run(root, checkers={key: {"argv": HANG, "timeout": 1}})
    assert st[key]["word"] == "no result"
    assert "timeout" in st[key]["cause"]


def test_a_missing_checker_program_is_a_crash_not_a_success(root):
    _, st = run(
        root,
        checkers={"shape": {"argv": [str(root / "no-such-program")], "timeout": 5}},
    )
    assert st["shape"]["word"] == "no result" and "crash" in st["shape"]["cause"]


def test_a_checker_that_succeeds_leaves_the_evidence_to_decide(root):
    ok = [sys.executable, "-c", "pass"]
    _, st = run(root, checkers={"shape": {"argv": ok, "timeout": 20}})
    assert st["shape"]["word"] == "conforms"


def test_two_computations_from_the_same_record_are_identical(root):
    rec, first = run(root)
    second = verdict.statuses_from(rec, paths_for(root))
    third = verdict.statuses_from(copy.deepcopy(rec), paths_for(root))
    assert first == second == third
    rec2 = verdict.collect(paths_for(root))
    assert json.dumps(rec, sort_keys=True) == json.dumps(rec2, sort_keys=True)


def test_the_record_holds_each_statuss_evidence_and_the_input_hashes(root):
    rec, _ = run(root)
    ttl = verdict.sha256_hex((root / "complex/out/clean.ttl").read_bytes())
    assert rec["inputs"]["complex_ttl"]["sha256"] == ttl
    assert rec["inputs"]["shapes"]["sha256"] == verdict.sha256_hex(
        (root / "shapes/kc_core_shapes.ttl").read_bytes()
    )
    assert "lean/KC/Cx.lean" in rec["inputs"]["lean_sources"]
    for k, rel in {
        "shape": "semweb/out/shacl_record.json",
        "formal": "lean/captures/results.json",
    }.items():
        ev = rec["entries"][k]["evidence"]
        assert ev == [
            {
                "path": rel,
                "state": "ok",
                "sha256": verdict.sha256_hex((root / rel).read_bytes()),
                "cause": None,
            }
        ]
    assert rec["entries"]["replay"]["evidence"][0]["state"] == "missing"


def test_editing_the_shapes_file_after_its_record_makes_that_status_stale(root):
    rec, before = run(root)
    shapes = root / "shapes/kc_core_shapes.ttl"
    shapes.write_text(shapes.read_text() + "\n# edited\n")
    after = verdict.statuses_from(rec, paths_for(root))
    assert after["shape"]["word"] == "stale, not established"
    assert "shapes" in after["shape"]["cause"]
    for k in ("formal", "replay", "same"):
        assert after[k] == before[k]


def test_editing_the_complex_after_its_record_makes_the_statuses_that_cite_it_stale(
    root,
):
    rec, before = run(root)
    ttl = root / "complex/out/clean.ttl"
    ttl.write_text(ttl.read_text() + "\n# edited\n")
    after = verdict.statuses_from(rec, paths_for(root))
    assert after["shape"]["word"] == after["same"]["word"] == "stale, not established"
    assert after["formal"] == before["formal"]


def test_editing_a_lean_source_after_its_record_makes_the_lean_statuses_stale(root):
    write_audit(root, good_audit(root))
    rec, before = run(root)
    cx = root / "lean/KC/Cx.lean"
    cx.write_text(cx.read_text() + "\n-- edited\n")
    after = verdict.statuses_from(rec, paths_for(root))
    for k in ("formal", "replay", "same"):
        assert after[k]["word"] == "stale, not established", k
        assert "lean" in after[k]["cause"].lower()
    assert after["shape"] == before["shape"]


def test_a_new_lean_file_after_the_record_makes_the_formal_status_stale(root):
    rec, _ = run(root)
    (root / "lean/KC/Extra.lean").write_text("-- new\n")
    assert (
        verdict.statuses_from(rec, paths_for(root))["formal"]["word"]
        == "stale, not established"
    )


def test_evidence_that_cites_another_complex_is_stale_at_collection(root):
    ttl = root / "complex/out/clean.ttl"
    ttl.write_text(ttl.read_text() + "\n# edited before the record\n")
    _, st = run(root)
    assert (
        st["shape"]["word"] == "stale, not established"
        and "complex" in st["shape"]["cause"]
    )
    assert st["same"]["word"] == "stale, not established"


def test_evidence_that_cites_other_shapes_is_stale_at_collection(root):
    shapes = root / "shapes/kc_core_shapes.ttl"
    shapes.write_text(shapes.read_text() + "\n# weakened\n")
    _, st = run(root)
    assert st["shape"]["word"] == "stale, not established"


def test_an_evidence_file_changed_after_the_record_is_stale(root):
    rec, _ = run(root)
    edit_json(
        root / "semweb/out/shacl_record.json", lambda d: set_clean_shacl(d, cause="x")
    )
    assert (
        verdict.statuses_from(rec, paths_for(root))["shape"]["word"]
        == "stale, not established"
    )


@pytest.mark.parametrize("mutation", ["true", "missing", "string"])
def test_an_overridden_or_unknown_pin_is_not_established_whatever_ok_says(
    root, mutation
):
    def fn(d):
        assert d["ok"] is True
        if mutation == "true":
            d["pin_overridden"] = True
        elif mutation == "missing":
            del d["pin_overridden"]
        else:
            d["pin_overridden"] = "false"

    edit_json(root / "lean/captures/results.json", fn)
    _, st = run(root)
    assert st["formal"]["word"] == "not established"
    assert "pin_overridden" in st["formal"]["cause"]


def test_a_claim_that_is_not_accepted_is_not_accepted(root):
    def fn(d):
        d["claims"][1]["result"] = "rejected"

    edit_json(root / "lean/captures/results.json", fn)
    assert run(root)[1]["formal"]["word"] == "rejected"


@pytest.mark.parametrize(
    "what", ["sorry", "extra-axiom", "no-claim", "no-ok", "route-b", "bad-result"]
)
def test_a_lean_capture_that_does_not_earn_accepted_is_not_accepted(root, what):
    def fn(d):
        c = {x["name"]: x for x in d["claims"]}
        if what == "sorry":
            c["KC.Claims.clean_wellFormed"]["axioms"].append("sorryAx")
        elif what == "extra-axiom":
            c["KC.Claims.clean_counts"]["axioms"].append("MyAxiom")
        elif what == "no-claim":
            d["claims"] = [
                x for x in d["claims"] if x["name"] != "KC.Claims.clean_wellFormed"
            ]
        elif what == "no-ok":
            d["ok"] = False
        elif what == "route-b":
            d["route"] = "b"
        else:
            c["KC.Claims.clean_counts"]["result"] = "checked"

    edit_json(root / "lean/captures/results.json", fn)
    word = run(root)[1]["formal"]["word"]
    assert word != "accepted"


@pytest.mark.parametrize(
    "mutation",
    [
        lambda d: d["replays"].pop(),
        lambda d: d["replays"][1].update(result="rejected"),
        lambda d: d["replays"][0].update(result="could not run"),
        lambda d: d["replays"][0].update(mode="other"),
        lambda d: d["claims"].pop(),
        lambda d: d["claims"][0].update(in_export=False),
        lambda d: d["claims"][0].update(type_matches=False),
        lambda d: d["claims"][0]["axioms"].append("sorryAx"),
        lambda d: d["freshness"].update(export_matches_source=False),
        lambda d: d["freshness"].clear(),
        lambda d: d.update(route="a"),
        lambda d: d["sources"].update({"lean/KC/Cx.lean": "f" * 64}),
    ],
)
def test_route_b_is_all_or_nothing(root, mutation):
    doc = good_audit(root)
    mutation(doc)
    write_audit(root, doc)
    assert run(root)[1]["replay"]["word"] not in ("accepted",)


def test_route_b_accepts_only_a_complete_report(root):
    write_audit(root, good_audit(root))
    st = run(root)[1]["replay"]
    assert (st["word"], st["route"], st["cause"]) == ("accepted", "b", None)


def test_a_rejected_replay_is_rejected_and_a_could_not_run_is_kept(root):
    doc = good_audit(root)
    doc["replays"][0]["result"] = "rejected"
    write_audit(root, doc)
    assert run(root)[1]["replay"]["word"] == "rejected"
    doc["replays"][0]["result"] = "could not run"
    doc["replays"][0]["cause"] = "no export tool"
    write_audit(root, doc)
    st = run(root)[1]["replay"]
    assert st["word"] == "could not run" and "no export tool" in st["cause"]


@pytest.mark.parametrize(
    "mutation, word",
    [
        (lambda r: r.update(status="valid"), "no result"),
        (lambda r: r.update(conforms=False), "no result"),
        (lambda r: r.update(status="does not conform", conforms=True), "no result"),
        (
            lambda r: r.update(
                status="no result", conforms=None, cause="pyshacl raised"
            ),
            "no result",
        ),
        (
            lambda r: r.update(status="does not conform", conforms=False),
            "does not conform",
        ),
    ],
)
def test_the_shape_word_is_one_of_r3s_three_and_agrees_with_the_record(
    root, mutation, word
):
    def fn(d):
        for rec in d["records"]:
            if rec["label"] == "clean":
                mutation(rec)

    edit_json(root / "semweb/out/shacl_record.json", fn)
    st = run(root)[1]["shape"]
    assert st["word"] == word
    if word == "no result":
        assert st["cause"]


def test_a_record_that_names_no_clean_complex_is_no_result(root):
    def fn(d):
        d["records"] = [r for r in d["records"] if r["label"] != "clean"]

    edit_json(root / "semweb/out/shacl_record.json", fn)
    assert run(root)[1]["shape"]["word"] == "no result"


def test_a_vacuous_conformance_is_no_result_and_says_why(root):
    edit_json(
        root / "semweb/out/shacl_record.json",
        lambda d: set_clean_shacl(d, complex_nodes_targeted=0),
    )
    st = run(root)[1]["shape"]
    assert st["word"] == "no result" and "0 complexes targeted" in st["cause"]


@pytest.mark.parametrize("bad", ["missing", None, "1", True, -1, 1.0])
def test_conforms_needs_a_positive_integer_count_of_targeted_complexes(root, bad):
    def fn(d):
        for rec in d["records"]:
            if rec["label"] == "clean":
                if bad == "missing":
                    del rec["complex_nodes_targeted"]
                else:
                    rec["complex_nodes_targeted"] = bad

    edit_json(root / "semweb/out/shacl_record.json", fn)
    st = run(root)[1]["shape"]
    assert st["word"] == "no result" and "targeted" in st["cause"]


def test_the_committed_capture_without_sources_is_not_established(root):
    edit_json(root / "lean/captures/results.json", lambda d: d.pop("sources"))
    st = run(root)[1]["formal"]
    assert st["word"] == "not established"
    assert "capture carries no sources" in st["cause"]


@pytest.mark.parametrize(
    "how", ["subset", "extra", "empty", "not-a-map", "extra-and-missing"]
)
def test_formal_sources_must_equal_exactly_the_current_lean_files(root, how):
    def fn(d):
        s = d["sources"]
        if how == "subset":
            s.pop("lean/KC/Basic.lean")
        elif how == "extra":
            s["lean/KC/Ghost.lean"] = "0" * 64
        elif how == "empty":
            d["sources"] = {}
        elif how == "not-a-map":
            d["sources"] = ["lean/KC/Cx.lean"]
        else:
            s.pop("lean/KC/Basic.lean")
            s["lean/KC/Ghost.lean"] = "0" * 64

    edit_json(root / "lean/captures/results.json", fn)
    st = run(root)[1]["formal"]
    assert st["word"] == "not established"
    if how in ("subset", "extra", "extra-and-missing"):
        assert ("Basic" if how != "extra" else "Ghost") in st["cause"]


def test_an_empty_sources_map_is_not_a_tie_even_when_there_are_no_lean_files(root):
    shutil.rmtree(root / "lean" / "KC")
    edit_json(root / "lean/captures/results.json", lambda d: d.update(sources={}))
    st = run(root)[1]["formal"]
    assert st["word"] == "not established" and "empty" in st["cause"]


def test_a_formal_source_hash_that_is_not_the_current_file_is_stale(root):
    edit_json(
        root / "lean/captures/results.json",
        lambda d: d["sources"].update({"lean/KC/Cx.lean": "f" * 64}),
    )
    st = run(root)[1]["formal"]
    assert st["word"] == "stale, not established" and "Cx.lean" in st["cause"]


def test_a_lean_source_edited_before_the_record_is_stale_for_formal(root):
    cx = root / "lean/KC/Cx.lean"
    cx.write_text(cx.read_text() + "\n-- edited after the capture\n")
    assert run(root)[1]["formal"]["word"] == "stale, not established"


@pytest.mark.parametrize("how", ["partial", "extra", "empty"])
def test_replay_sources_must_equal_exactly_the_current_lean_files(root, how):
    doc = good_audit(root)
    if how == "partial":
        doc["sources"] = {"lean/KC/Cx.lean": doc["sources"]["lean/KC/Cx.lean"]}
    elif how == "extra":
        doc["sources"]["lean/KC/Ghost.lean"] = "0" * 64
    else:
        doc["sources"] = {}
    write_audit(root, doc)
    st = run(root)[1]["replay"]
    assert st["word"] == "not established"
    if how != "empty":
        assert ("Basic" if how == "partial" else "Ghost") in st["cause"]


def test_a_repeated_claim_name_is_not_established_on_formal(root):
    def fn(d):
        i = next(
            i
            for i, c in enumerate(d["claims"])
            if c["name"] == "KC.Claims.clean_counts"
        )
        bad = dict(d["claims"][i], result="rejected")
        d["claims"].insert(i, bad)  # rejected first, the accepted one after it

    edit_json(root / "lean/captures/results.json", fn)
    st = run(root)[1]["formal"]
    assert st["word"] == "not established" and "repeated" in st["cause"]


def test_a_repeated_claim_name_is_not_established_on_replay(root):
    doc = good_audit(root)
    doc["claims"].insert(0, dict(doc["claims"][0], in_export=False))
    write_audit(root, doc)
    st = run(root)[1]["replay"]
    assert st["word"] == "not established" and "repeated" in st["cause"]


@pytest.mark.parametrize("field", ["in_export", "type_matches"])
@pytest.mark.parametrize("value", ["missing", "true", 1, None])
def test_replay_claim_flags_must_be_the_boolean_true(root, field, value):
    doc = good_audit(root)
    if value == "missing":
        del doc["claims"][0][field]
    else:
        doc["claims"][0][field] = value
    write_audit(root, doc)
    assert run(root)[1]["replay"]["word"] == "not established"


@pytest.mark.parametrize("code", [1, None, "0", False, "missing"])
def test_an_accepted_replay_needs_exit_code_zero(root, code):
    doc = good_audit(root)
    if code == "missing":
        del doc["replays"][1]["exit_code"]
    else:
        doc["replays"][1]["exit_code"] = code
    write_audit(root, doc)
    st = run(root)[1]["replay"]
    assert st["word"] == "not established" and "exit_code" in st["cause"]


@pytest.mark.parametrize("result", ["rejected", "could not run"])
def test_the_p2_caveat_stays_on_a_formal_rejected_or_could_not_run(root, result):
    edit_json(
        root / "lean/captures/results.json",
        lambda d: d["claims"][1].update(result=result),
    )
    st = run(root)[1]["formal"]
    assert (
        st["word"] == result and st["route"] == "a" and st["caveat"].startswith("P2:")
    )


@pytest.mark.parametrize("how", ["empty", "missing-cx", "extra", "missing-data"])
def test_same_complex_needs_the_cited_lean_source_hashes(root, how):
    def fn(d):
        for a in d["agreement"]:
            if a["complex"] == "Clean":
                if how == "empty":
                    a["inputs"] = {}
                elif how == "missing-cx":
                    del a["inputs"]["KC/Cx.lean"]
                elif how == "missing-data":
                    del a["inputs"]["KC/Data/Clean.lean"]
                else:
                    a["inputs"]["KC/Ghost.lean"] = "0" * 64

    edit_json(root / "bridge/out/bridge.json", fn)
    st = run(root)[1]["same"]
    assert st["word"] == "not established" and "Lean source" in st["cause"]


def test_the_status_target_fails_and_names_a_trust_row_that_does_not_hold(root, capsys):
    from status import run_status

    args = [str(root), "--shapes", "shapes/kc_core_shapes.ttl"]
    assert run_status.main(args) == 0
    assert "trust" not in capsys.readouterr().out.lower()
    (root / "semweb/out/owl_rl.json").unlink()
    assert run_status.main(args) == 1
    out = capsys.readouterr().out
    assert "trust problem: shacl-3-owl" in out


@pytest.mark.parametrize(
    "mutation",
    [
        lambda a: a.update(result="differs"),
        lambda a: a.update(lean_print="missing"),
        lambda a: a.update(differences=["e3"]),
        lambda a: a.update(recorded_sha256="1" * 64),
    ],
)
def test_same_complex_is_not_established_unless_the_clean_entry_agrees(root, mutation):
    def fn(d):
        for a in d["agreement"]:
            if a["complex"] == "Clean":
                mutation(a)

    edit_json(root / "bridge/out/bridge.json", fn)
    st = run(root)[1]["same"]
    assert st["word"] == "not established" and st["cause"]


def test_same_complex_is_not_read_from_the_lean_proof_or_the_shape_record(root):
    edit_json(
        root / "bridge/out/bridge.json",
        lambda d: d["agreement"][0].update(result="differs"),
    )
    st = run(root)[1]
    assert st["same"]["word"] == "not established"
    assert st["formal"]["word"] == "accepted" and st["shape"]["word"] == "conforms"


def test_no_status_is_named_valid_verified_confirmed_or_proved(root):
    write_audit(root, good_audit(root))
    seen = []
    for mutate in (lambda d: None, lambda d: d.update(ok=False)):
        edit_json(root / "lean/captures/results.json", mutate)
        for st in run(root)[1].values():
            seen += [st["word"], st["cause"] or "", st.get("note") or ""]
    assert seen and not any(FORBIDDEN.search(s) for s in seen)


def test_the_p2_caveat_stands_wherever_route_a_stands_alone(root):
    st = run(root)[1]["formal"]
    assert (
        st["route"] == "a"
        and st["caveat"].startswith("P2:")
        and "claim file is code" in st["caveat"]
    )


def test_the_status_target_writes_one_record_and_prints_four_lines(root, capsys):
    from status import run_status

    out = root / "status" / "out" / "verdict.json"
    assert run_status.main([str(root), "--shapes", "shapes/kc_core_shapes.ttl"]) == 0
    first = out.read_bytes()
    assert run_status.main([str(root), "--shapes", "shapes/kc_core_shapes.ttl"]) == 0
    assert out.read_bytes() == first
    lines = [x for x in capsys.readouterr().out.splitlines() if x.strip()]
    assert len(lines) == 8 and lines[:4] == lines[4:]
    assert json.loads(first)["schema"] == verdict.SCHEMA
    assert "statuses" not in json.loads(first)
