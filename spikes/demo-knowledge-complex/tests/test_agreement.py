"""The agreement check (S0/WP25-U3, R7): a check, not a proof.

The sentence a pass certifies ("agrees"): the vertex, edge-endpoint and face-edge lists printed from the elaborated Lean
constant in the container equal the lists SPARQL returns for this Turtle, and this Turtle's SHA-256 equals the hash recorded
by the build. Not certified: that either is right, or anything about a Lean proof or SHACL conformance.
"""

import hashlib
import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path

import pytest

from bridge import agreement, emit, leanprint

SPIKE = Path(__file__).resolve().parents[1]
CX_OUT = SPIKE / "complex" / "out"
BRIDGE = SPIKE / "bridge"
LEAN = SPIKE / "lean"
CLEAN = CX_OUT / "clean.ttl"
CLEAN_SHA = json.loads((CX_OUT / "build.json").read_text())["turtle_sha256"]


@pytest.fixture
def scratch(tmp_path):
    """Outside the checkout: the pure-Python tests run under the mutation tool's sandbox (no write in the tree, no docker)."""
    return tmp_path


@pytest.fixture(autouse=True)
def policy_places_outside_the_checkout(request, tmp_path_factory, monkeypatch):
    """`print_cx` asks the launch policy for a scratch in its place under the checkout (`bridge/.scratch.policy.*`). The
    tests that use a fake runner must not write there (the mutation tool's sandbox allows no write in the tree), so the
    places move to a test-made temp root. The docker tests keep the real places: the container runtime shares only the home tree."""
    if "docker" in request.node.name:
        return
    root = Path(os.path.realpath(tmp_path_factory.mktemp("places")))
    for place in ("lean", "bridge"):
        (root / place).mkdir()
    monkeypatch.setenv("KC_POLICY_PLACES_ROOT", str(root))


@pytest.fixture
def home_scratch():
    """Under the checkout (gitignored): the container runtime shares only the home tree, so the docker tests need it."""
    d = BRIDGE / f".scratch.test.{uuid.uuid4().hex[:8]}"
    d.mkdir(parents=True)
    yield d
    shutil.rmtree(d, ignore_errors=True)


@pytest.fixture
def lean_image():
    """Evaluated only by the docker tests (nothing starts docker at import)."""
    try:
        p = subprocess.run(["docker", "image", "inspect", "glassbox-skeleton"], capture_output=True, timeout=60)
    except Exception:
        p = None
    if p is None or p.returncode != 0:
        pytest.skip("the glassbox-skeleton image is not available to docker")


needs_lean = pytest.mark.usefixtures("lean_image")

CLEAN_LISTS = leanprint.LeanLists(
    V=4, E=5, F=2,
    ends=((0, 1), (1, 2), (0, 2), (2, 3), (0, 3)),
    faces=((0, 1, 2), (2, 3, 4)),
)  # fmt: skip


def ok(lists):
    return leanprint.PrintResult("ok", "", lists)


def bound_printer(lists=CLEAN_LISTS):
    """A fake printer whose result looks like a real one: ok, with the hashes of the inputs actually on disk."""

    def printer(name, lean_dir, **kw):
        got = leanprint.read_inputs(name, lean_dir)
        hashes = {k: hashlib.sha256(v).hexdigest() for k, v in got.items()}
        return leanprint.PrintResult("ok", "", lists, hashes)

    return printer


def _differs(res, element):
    return any(d["element"] == element for d in res["differences"])


# ---- unit: the comparison, with the Lean print faked (what a print result may be)


def test_agrees_when_lists_and_hash_all_match():
    r = agreement.check(CLEAN, CLEAN_SHA, ok(CLEAN_LISTS))
    assert r["result"] == "agrees" and r["causes"] == [] and r["differences"] == []
    assert r["ttl_sha256"] == CLEAN_SHA


def test_one_endpoint_differing_is_not_established_and_names_the_edge():
    bad = leanprint.LeanLists(4, 5, 2, ((0, 1), (1, 2), (0, 2), (2, 3), (0, 2)), CLEAN_LISTS.faces)  # e5: (0,3) -> (0,2)
    r = agreement.check(CLEAN, CLEAN_SHA, ok(bad))
    assert r["result"] == "not established"
    assert _differs(r, "e5") and not _differs(r, "e4")


def test_one_face_edge_differing_names_the_face():
    bad = leanprint.LeanLists(4, 5, 2, CLEAN_LISTS.ends, ((0, 1, 2), (2, 3, 3)))
    r = agreement.check(CLEAN, CLEAN_SHA, ok(bad))
    assert r["result"] == "not established" and _differs(r, "f2")


def test_count_differing_names_the_element_without_a_counterpart():
    bad = leanprint.LeanLists(4, 6, 2, CLEAN_LISTS.ends + ((0, 1),), CLEAN_LISTS.faces)
    r = agreement.check(CLEAN, CLEAN_SHA, ok(bad))
    assert r["result"] == "not established"
    assert any(d["field"] == "count" for d in r["differences"])
    assert any("index 5" in str(d["element"]) for d in r["differences"])  # Lean has an edge RDF has no name for


def test_hash_differing_alone_is_not_established_with_the_cause():
    r = agreement.check(CLEAN, "0" * 64, ok(CLEAN_LISTS))
    assert r["result"] == "not established"
    assert any("hash" in c for c in r["causes"])
    assert r["differences"] == []


@pytest.mark.parametrize(
    "status,needle",
    [("missing", "missing"), ("crashed", "crashed"), ("timeout", "timeout"), ("unsafe_output", "unsafe_output"), ("malformed", "malformed")],
)
def test_a_lean_print_that_is_missing_crashed_or_timed_out_is_not_established_with_its_cause(status, needle):
    r = agreement.check(CLEAN, CLEAN_SHA, leanprint.PrintResult(status, f"{status} because", None))
    assert r["result"] == "not established"
    assert any(needle in c for c in r["causes"]), r["causes"]


def test_empty_lists_never_default_to_agrees():
    for empty in (leanprint.LeanLists(0, 0, 0, (), ()), leanprint.LeanLists(4, 5, 2, (), ())):
        r = agreement.check(CLEAN, CLEAN_SHA, ok(empty))
        assert r["result"] == "not established", r


def test_both_sides_empty_is_not_agreement(scratch):
    # the RDF side has a complex node and no elements; Lean prints zero counts: nothing was compared
    ttl = scratch / "e.ttl"
    ttl.write_text("@prefix kc: <https://w3id.org/kc#> .\n@prefix demo: <https://example.org/demo#> .\ndemo:_c a kc:Complex .\n")
    sha = emit.sha256_file(ttl)
    r = agreement.check(ttl, sha, ok(leanprint.LeanLists(0, 0, 0, (), ())))
    assert r["result"] == "not established"


@pytest.mark.parametrize("stem", ["vacuous_no_complex", "vacuous_empty"])
def test_same_complex_is_never_agreement_for_the_vacuous_graphs(stem):
    ttl = CX_OUT / "defects" / f"{stem}.ttl"
    for lists in (leanprint.LeanLists(0, 0, 0, (), ()), CLEAN_LISTS):
        r = agreement.check(ttl, emit.sha256_file(ttl), ok(lists))
        assert r["result"] == "not established"
        assert any("kc:Complex" in c for c in r["causes"])
    r = agreement.check(ttl, emit.sha256_file(ttl), leanprint.PrintResult("missing", "no data module", None))
    assert r["result"] == "not established"


@pytest.mark.parametrize("stem", ["dangling_boundary", "mistyped_edge"])
def test_same_complex_is_not_established_where_the_emitter_is_unsupported(stem):
    ttl = CX_OUT / "defects" / f"{stem}.ttl"
    r = agreement.check(ttl, emit.sha256_file(ttl), ok(CLEAN_LISTS))
    assert r["result"] == "not established"
    assert any("unsupported" in c for c in r["causes"])


def test_index_order_that_differs_between_the_two_worlds_is_caught(scratch):
    # ten edges. Lean's lists are in plain sorted name order (e1, e10, e2, ...): index 1 is e10 there, e2 in the RDF order
    from test_bridge_emit import make_ttl  # the small-complex builder

    edges = {f"e{i}": ["v1", "v2"] for i in range(1, 11)}
    edges["e10"] = ["v1", "v3"]
    ttl = scratch / "t.ttl"
    ttl.write_text(make_ttl(["v1", "v2", "v3"], edges, {}))
    natural = [(0, 2) if i == 10 else (0, 1) for i in range(1, 11)]
    plain = [(0, 2) if n == "e10" else (0, 1) for n in sorted(edges)]
    sha = emit.sha256_file(ttl)
    good = agreement.check(ttl, sha, ok(leanprint.LeanLists(3, 10, 0, tuple(natural), ())))
    assert good["result"] == "agrees", good
    bad = agreement.check(ttl, sha, ok(leanprint.LeanLists(3, 10, 0, tuple(plain), ())))
    assert bad["result"] == "not established"
    assert _differs(bad, "e10") and _differs(bad, "e2")


# ---- the container output: only regular files are read


def _out_with(tmp, jsonl=None, status="lean\t0\nprint\t0\n"):
    out = tmp / "out"
    out.mkdir()
    (out / "status.tsv").write_text(status)
    if jsonl is not None:
        (out / "print.jsonl").write_text(jsonl)
    return out


def _msg(text, severity="information"):
    return json.dumps({"severity": severity, "data": text, "pos": {"line": 3, "column": 0}}) + "\n"


GOOD_PRINT = "V 4\nE 5\nF 2\nend 0 0 1\nend 1 1 2\nend 2 0 2\nend 3 2 3\nend 4 0 3\nface 0 0 1 2\nface 1 2 3 4\nEND\n"


def test_collect_reads_a_good_print(scratch):
    r = leanprint.collect(_out_with(scratch, _msg(GOOD_PRINT)))
    assert r.status == "ok" and r.lists == CLEAN_LISTS, r


def test_a_symlink_in_the_container_output_is_rejected_before_anything_is_read(scratch):
    secret = scratch / "secret.txt"
    secret.write_text(GOOD_PRINT)
    out = _out_with(scratch, _msg(GOOD_PRINT))
    (out / "print.jsonl").unlink()
    (out / "print.jsonl").symlink_to(secret)
    r = leanprint.collect(out)
    assert r.status == "unsafe_output" and "print.jsonl" in r.cause


def test_a_nested_symlink_and_a_fifo_in_the_container_output_are_rejected(scratch):
    out = _out_with(scratch, _msg(GOOD_PRINT))
    (out / "build" / "KC").mkdir(parents=True)
    (out / "build" / "KC" / "Cx.olean").symlink_to("/etc/hosts")
    r = leanprint.collect(out)
    assert r.status == "unsafe_output" and "Cx.olean" in r.cause
    (out / "build" / "KC" / "Cx.olean").unlink()
    os.mkfifo(out / "build" / "pipe")
    r = leanprint.collect(out)  # must not block on the fifo
    assert r.status == "unsafe_output" and "pipe" in r.cause


def test_missing_print_and_failed_steps_are_classified(scratch):
    assert leanprint.collect(_out_with(scratch, None)).status == "missing"
    s2 = scratch / "s2"
    s2.mkdir()
    assert leanprint.collect(_out_with(s2, _msg(GOOD_PRINT), "lean\t0\nprint\t1\n")).status == "crashed"
    s3 = scratch / "s3"
    s3.mkdir()
    assert leanprint.collect(_out_with(s3, _msg(GOOD_PRINT), "lean\t124\n")).status == "timeout"
    s4 = scratch / "s4"
    s4.mkdir()
    assert leanprint.collect(_out_with(s4, _msg(GOOD_PRINT), "")).status == "crashed"  # no step record at all


@pytest.mark.parametrize(
    "text",
    [
        GOOD_PRINT.replace("END\n", ""),  # no sentinel: a truncated print
        GOOD_PRINT.replace("face 1 2 3 4\n", ""),  # a face line short of the count
        GOOD_PRINT.replace("V 4\n", "V 4\nV 4\n"),  # a repeated header
        GOOD_PRINT.replace("end 1 1 2", "end 1 1 x"),
        GOOD_PRINT + "extra line\n",
        "END\n",
    ],
)
def test_a_print_that_is_incomplete_or_not_in_the_closed_format_is_malformed(scratch, text):
    assert leanprint.collect(_out_with(scratch, _msg(text))).status == "malformed"


def test_a_lean_message_that_is_not_information_is_not_a_print(scratch):
    r = leanprint.collect(_out_with(scratch, _msg(GOOD_PRINT) + _msg("boom", "error")))
    assert r.status == "crashed" and "error" in r.cause


# ---- the container command: U2's isolation


def test_docker_command_has_the_isolation_flags_and_one_writable_scratch(scratch, monkeypatch):
    monkeypatch.setenv("KC_POLICY_PLACES_ROOT", str(scratch / "places"))  # the policy makes the scratch; redirect its place
    (scratch / "places" / "bridge").mkdir(parents=True)
    sid, path = leanprint.policy_scratch_new("bridge")
    scratch = Path(path)
    (scratch / "in").mkdir()
    (scratch / "out").mkdir()
    argv = leanprint.docker_argv("glassbox-kc-print-1-0", scratch / "in", scratch / "out", LEAN, limit=60, scratch_id=sid)
    assert argv[:2] == ["docker", "run"]
    for flag in ("--rm", "--pull", "never", "--network", "none", "--read-only"):  # now written by the launch policy
        assert flag in argv
    assert argv[argv.index("--name") + 1].startswith("glassbox-")
    vols = [argv[i + 1] for i, a in enumerate(argv) if a == "--mount"]
    writable = [v for v in vols if not v.endswith(",readonly")]
    assert len(writable) == 1 and writable[0].endswith(",dst=/out")
    assert str(scratch / "out") in writable[0]
    assert any(v.startswith("type=volume,src=glassbox-skeleton-mathlib,dst=/cache") and v.endswith(",readonly") for v in vols)
    assert any(v.endswith(",dst=/work/lean,readonly") for v in vols)
    assert any(v.endswith(",dst=/in,readonly") for v in vols)
    assert "glassbox-skeleton" in argv


# ---- the runner path (fake container runner): symlink from the container, crash, timeout

class FakeRun:
    def __init__(self, action):
        self.action = action
        self.ctx = None

    def __call__(self, ctx):
        self.ctx = ctx
        return self.action(ctx)


def _lean_dir(scratch, name="Clean"):
    d = scratch / "lean"
    (d / "KC" / "Data").mkdir(parents=True, exist_ok=True)
    shutil.copy(LEAN / "KC" / "Cx.lean", d / "KC" / "Cx.lean")
    (d / "KC" / "Data" / f"{name}.lean").write_bytes((LEAN / "KC" / "Data" / f"{name}.lean").read_bytes())
    return d


def test_print_cx_with_a_container_that_plants_a_symlink_is_unsafe(scratch):
    def act(ctx):
        (ctx.out_dir / "status.tsv").write_text("lean\t0\nprint\t0\n")
        (ctx.out_dir / "print.jsonl").symlink_to("/etc/hosts")
        return 0

    r = leanprint.print_cx("Clean", _lean_dir(scratch), runner=FakeRun(act), wait_load=False, scratch_root=scratch)
    assert r.status == "unsafe_output"


def _good_container(ctx):
    (ctx.out_dir / "status.tsv").write_text("lean\t0\nprint\t0\n")
    (ctx.out_dir / "print.jsonl").write_text(_msg(GOOD_PRINT))


def test_a_complete_good_print_from_a_container_that_exits_non_zero_is_crashed(scratch):
    def act(ctx):
        _good_container(ctx)
        return 1

    r = leanprint.print_cx("Clean", _lean_dir(scratch), runner=FakeRun(act), wait_load=False, scratch_root=scratch)
    assert r.status == "crashed" and "exited 1" in r.cause and r.lists is None
    # the same output from a container that exits 0 is a print: the exit code is what separates them
    ok_run = leanprint.print_cx(
        "Clean", _lean_dir(scratch), runner=FakeRun(lambda c: _good_container(c) or 0), wait_load=False, scratch_root=scratch
    )
    assert ok_run.status == "ok" and ok_run.lists == CLEAN_LISTS


def test_print_cx_with_a_container_that_times_out_or_crashes(scratch):
    d = _lean_dir(scratch)
    r = leanprint.print_cx("Clean", d, runner=FakeRun(lambda ctx: None), wait_load=False, scratch_root=scratch)
    assert r.status == "timeout"
    r = leanprint.print_cx("Clean", d, runner=FakeRun(lambda ctx: 137), wait_load=False, scratch_root=scratch)
    assert r.status == "crashed"


def test_print_cx_with_no_data_module_is_missing(scratch):
    d = _lean_dir(scratch)
    (d / "KC" / "Data" / "Clean.lean").unlink()
    fake = FakeRun(lambda ctx: 0)
    r = leanprint.print_cx("Clean", d, runner=fake, wait_load=False, scratch_root=scratch)
    assert r.status == "missing" and fake.ctx is None  # no container is started for a module that is not there


def test_the_scratch_is_removed_after_a_run(scratch):
    fake = FakeRun(lambda ctx: 0)
    leanprint.print_cx("Clean", _lean_dir(scratch), runner=fake, wait_load=False, scratch_root=scratch)
    assert not fake.ctx.out_dir.exists()


def test_the_harness_is_written_by_the_host_from_the_template_with_a_closed_name(scratch):
    fake = FakeRun(lambda ctx: 0)
    d = _lean_dir(scratch)
    leanprint.print_cx("Clean", d, runner=fake, wait_load=False, scratch_root=scratch)
    assert "Print.lean" in fake.ctx.in_names
    for bad in ("../Clean", "Clean\n"):
        with pytest.raises(ValueError):
            leanprint.print_cx(bad, d, runner=fake, wait_load=False, scratch_root=scratch)


def test_a_data_module_with_a_global_macro_or_notation_cannot_yield_agreement(scratch):
    # a macro in an imported module could change what the harness prints; the data module must be exactly the closed grammar
    d = _emit_into(scratch, CLEAN)
    f = d / "KC" / "Data" / "Clean.lean"
    good = f.read_text()
    printer = bound_printer()  # a print that looks right, with honest input hashes
    assert agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=printer)["result"] == "agrees"
    for plant in (
        good.replace("def cx", 'macro_rules | `(s!$_) => `("V 4")\n\ndef cx'),
        good.replace("def cx", "notation:max \"IO.println\" => Nat.succ\n\ndef cx"),
        good.replace("namespace KC.Data.Clean", "set_option maxRecDepth 1\nnamespace KC.Data.Clean"),
    ):
        f.write_text(plant)
        r = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=printer)
        assert r["result"] == "not established", plant
        assert any("closed grammar" in c for c in r["causes"])


# ---- every Lean input behind the print is bound by SHA-256 (the reviewer's plant: a forged Cx.lean)

FORGED_INSTANCE = "\ninstance : ToString Nat := ⟨fun n => Nat.repr (if n == 9 then 4 else n)⟩\n"


def _forged_nine_vertex_data(d):
    """A grammar-valid data module with V := 9 and nine names: honest about itself, not about the clean Turtle."""
    names = " ".join(f"v{i}" for i in range(1, 10))
    t = (d / "KC" / "Data" / "Clean.lean").read_text()
    t = t.replace("vertices: v1 v2 v3 v4;", f"vertices: {names};").replace("V := 4", "V := 9")
    (d / "KC" / "Data" / "Clean.lean").write_text(t)
    assert emit.check_module_text(t, "Clean") == []


def test_the_pins_are_the_hashes_of_the_files_they_pin():
    for rel, pin in leanprint.PINS.items():
        base = LEAN if rel.startswith("KC/") else BRIDGE
        assert hashlib.sha256((base / rel).read_bytes()).hexdigest() == pin, rel


def test_a_forged_cx_lean_is_not_established_naming_the_file_and_starts_no_container(scratch):
    d = _emit_into(scratch, CLEAN)
    cx = d / "KC" / "Cx.lean"
    cx.write_text(cx.read_text() + FORGED_INSTANCE)
    fake = FakeRun(lambda ctx: 0)
    r = leanprint.print_cx("Clean", d, runner=fake, wait_load=False, scratch_root=scratch)
    assert r.status == "input_mismatch" and "KC/Cx.lean" in r.cause and fake.ctx is None
    res = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=lambda n, ld, **kw: leanprint.print_cx(n, ld, runner=fake, wait_load=False, scratch_root=scratch))
    assert res["result"] == "not established"
    assert any("KC/Cx.lean" in c for c in res["causes"]), res["causes"]


@needs_lean
def test_docker_the_reviewers_plant_forged_cx_with_a_nine_vertex_module_against_the_clean_turtle(home_scratch):
    # before the pins this printed V = 4 through the forged ToString and gave "agrees"; with the honest Cx.lean it said
    # "not established: vertex count". Now the forged input is refused by hash, with no container started.
    d = _emit_into(home_scratch, CLEAN)
    _forged_nine_vertex_data(d)
    cx = d / "KC" / "Cx.lean"
    cx.write_text(cx.read_text() + FORGED_INSTANCE)
    res = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d)  # the real printer: it must not reach a container
    assert res["result"] == "not established"
    assert any("KC/Cx.lean" in c for c in res["causes"]), res["causes"]


def test_a_print_that_claims_ok_from_an_unbound_cx_lean_is_still_not_established(scratch):
    # even if a printer reports ok, the result is agreement only when the hashes it records are the pinned ones
    d = _emit_into(scratch, CLEAN)
    cx = d / "KC" / "Cx.lean"
    cx.write_text(cx.read_text() + FORGED_INSTANCE)
    res = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=bound_printer())
    assert res["result"] == "not established" and any("KC/Cx.lean" in c for c in res["causes"]), res["causes"]


@pytest.mark.parametrize("rel", ["harness/Print.lean.tmpl", "harness/print_inside.sh"])
def test_a_harness_file_that_is_not_the_pinned_one_is_not_established_naming_it(scratch, monkeypatch, rel):
    d = _emit_into(scratch, CLEAN)
    monkeypatch.setitem(leanprint.PINS, rel, "0" * 64)  # the harness on disk is no longer the reviewed one
    fake = FakeRun(lambda ctx: 0)
    r = leanprint.print_cx("Clean", d, runner=fake, wait_load=False, scratch_root=scratch)
    assert r.status == "input_mismatch" and rel in r.cause and fake.ctx is None
    res = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=bound_printer())
    assert res["result"] == "not established" and any(rel in c for c in res["causes"])


def test_agrees_records_the_hash_of_every_lean_input(scratch):
    d = _emit_into(scratch, CLEAN)
    res = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=bound_printer())
    assert res["result"] == "agrees"
    assert set(res["inputs"]) == {"KC/Cx.lean", "KC/Data/Clean.lean", "harness/Print.lean.tmpl", "harness/print_inside.sh"}
    assert all(len(v) == 64 for v in res["inputs"].values())


def test_the_data_module_printed_must_be_the_one_checked(scratch):
    d = _emit_into(scratch, CLEAN)

    def swapping(name, lean_dir, **kw):
        r = bound_printer()(name, lean_dir)
        return leanprint.PrintResult("ok", "", CLEAN_LISTS, dict(r.inputs, **{"KC/Data/Clean.lean": "1" * 64}))

    res = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=swapping)
    assert res["result"] == "not established" and any("not the module checked" in c for c in res["causes"])


def test_a_data_module_with_crlf_line_ends_is_read_as_the_bytes_lean_elaborates_and_is_not_agreement(scratch):
    d = _emit_into(scratch, CLEAN)
    f = d / "KC" / "Data" / "Clean.lean"
    f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))
    res = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=bound_printer())
    assert res["result"] == "not established" and any("closed grammar" in c for c in res["causes"])


def test_a_data_module_with_a_unicode_digit_or_a_leading_zero_is_not_agreement(scratch):
    d = _emit_into(scratch, CLEAN)
    f = d / "KC" / "Data" / "Clean.lean"
    good = f.read_text()
    for plant in (good.replace("V := 4", "V := \u0664"), good.replace("V := 4", "V := 04")):
        f.write_text(plant)
        res = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=bound_printer())
        assert res["result"] == "not established" and any("closed grammar" in c for c in res["causes"])


def test_a_data_module_that_is_not_utf8_is_not_agreement(scratch):
    d = _emit_into(scratch, CLEAN)
    f = d / "KC" / "Data" / "Clean.lean"
    f.write_bytes(f.read_bytes() + b"\xff")
    res = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=bound_printer())
    assert res["result"] == "not established"


def test_a_single_vertex_complex_with_no_edges_agrees_and_only_zero_vertices_is_vacuous(scratch):
    from test_bridge_emit import make_ttl

    ttl = scratch / "one.ttl"
    ttl.write_text(make_ttl(["v1"], {}, {}))
    sha = emit.sha256_file(ttl)
    assert agreement.check(ttl, sha, ok(leanprint.LeanLists(1, 0, 0, (), ())), (), ())["result"] == "agrees"
    assert agreement.check(ttl, sha, ok(leanprint.LeanLists(0, 0, 0, (), ())), (), ())["result"] == "not established"


# ---- the real thing: Lean in the container (one process at a time)


def _emit_into(scratch, ttl, name="Clean"):
    d = _lean_dir(scratch, name)
    r = emit.emit(ttl, name, d / "KC" / "Data")
    assert isinstance(r, emit.Emitted), r
    return d


@needs_lean
def test_docker_agreement_holds_on_clean_from_the_real_lean_print(home_scratch):
    d = _emit_into(home_scratch, CLEAN)
    r = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d)
    assert r["result"] == "agrees", r
    assert r["lean_print"] == "ok"


@needs_lean
def test_docker_rdf_side_only_change_a_stale_data_file_is_not_established_naming_the_element(home_scratch):
    d = _emit_into(home_scratch, CLEAN)  # the data file is from the old Turtle
    ttl = home_scratch / "changed.ttl"
    text = CLEAN.read_text()
    assert "demo:e5 a demo:cites ;\n    kc:boundedBy demo:v1,\n        demo:v4 ." in text
    ttl.write_text(text.replace("demo:e5 a demo:cites ;\n    kc:boundedBy demo:v1,\n        demo:v4 .", "demo:e5 a demo:cites ;\n    kc:boundedBy demo:v1,\n        demo:v3 ."))
    r = agreement.run_agreement("Clean", ttl, emit.sha256_file(ttl), d)  # the recorded hash is updated: only the lists differ
    assert r["result"] == "not established" and _differs(r, "e5"), r


@needs_lean
def test_docker_data_file_only_change_is_not_established_naming_the_element(home_scratch):
    d = _emit_into(home_scratch, CLEAN)
    f = d / "KC" / "Data" / "Clean.lean"
    t = f.read_text()
    assert "![0, 3]]" in t
    f.write_text(t.replace("![0, 3]]", "![0, 2]]", 1))  # e5's endpoints, only in the Lean world
    r = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d)
    assert r["result"] == "not established" and _differs(r, "e5"), r


@needs_lean
def test_docker_agreement_is_read_from_the_elaborated_constant_not_from_the_lean_text(home_scratch):
    # the text carries the right lists in a comment and in a decoy `ends := ...` line, but the constant is another complex
    d = _emit_into(home_scratch, CLEAN)
    f = d / "KC" / "Data" / "Clean.lean"
    t = f.read_text()
    decoy = "/- ends := ![![0, 1], ![1, 2], ![0, 2], ![2, 3], ![0, 3]]\n   faces := ![![0, 1, 2], ![2, 3, 4]] -/\n"
    f.write_text(decoy + t.replace("![0, 3]]", "![1, 3]]", 1))
    r = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d)
    assert r["result"] == "not established" and _differs(r, "e5"), r


@needs_lean
def test_docker_a_data_module_that_does_not_elaborate_is_not_established(home_scratch):
    d = _emit_into(home_scratch, CLEAN)
    f = d / "KC" / "Data" / "Clean.lean"
    f.write_text(f.read_text().replace("V := 4", "V := four"))
    r = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d)
    assert r["result"] == "not established" and r["lean_print"] in ("crashed", "malformed", "missing"), r


@needs_lean
def test_docker_a_real_timeout_is_not_established_and_leaves_no_container(home_scratch):
    d = _emit_into(home_scratch, CLEAN)
    names = []

    def runner(ctx):  # the real runner; it only records the fixed per-run name it passes to `docker run`
        names.append(ctx.container)
        return leanprint.default_runner(ctx)

    def printer(name, lean_dir, **kw):
        return leanprint.print_cx(name, lean_dir, runner=runner, **kw)

    r = agreement.run_agreement("Clean", CLEAN, CLEAN_SHA, d, printer=printer, hard_seconds=0.2)  # a bound that cannot be met
    assert r["result"] == "not established" and r["lean_print"] == "timeout", r
    # only this run's container: another session's `glassbox-kc-` container may be running at the same time
    assert len(names) == 1 and leanprint.containers_named(names[0]) == []
