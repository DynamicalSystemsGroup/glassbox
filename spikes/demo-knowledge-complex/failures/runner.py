"""THROWAWAY SPIKE (S0/WP25-U7, R12): the failure runner behind `run.sh failures`.

Nine domain failure tests in one runner. Each row is the same observation taken twice, on a scratch copy of the committed
evidence: GREEN (no defect) and RED (the defect injected into that copy, never into the committed tree). A row is `caught` only
if the red observation shows what the row expects, the green one shows the clean result, and the two differ. If a row's
defect was not injected (a runner built to ignore it) the two are the same, and the row is `missed`. A tenth planted case is
never injected and shows `not triggered`. A row that could not run (no docker, a Lean print that did not complete) is
`could not run`, never `caught`.

It orchestrates the steps' own code and does not re-implement it: `complex/make_defects` (the defect files), `semweb`
(SHACL, OWL RL), `bridge` (the emitter, the agreement check, the Lean print), `status` (the verdict record and the trust table),
`audit/kcaudit` (the route (b) report). Where Lean is needed and a full rerun is not (rows 1 and 4), it reads the capture of the
last `run.sh lean`, bound to the module by hash: the module emitted from the scratch defect must have the SHA-256 the capture
recorded for that module, or the result is not used. Row 6 runs a real Lean print in a container (the runner waits while any
`glassbox-kc-` container runs, and runs one print at a time). Row 9's audit half uses U5's own small-export builder
(`audit/tests/exportlib.py`), not a container: its source says so.

Exit 0 only if rows 1 to 9 are `caught` and the tenth is `not triggered`. Standard library plus the spike's own packages.
"""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
if str(SPIKE) not in sys.path:
    sys.path.insert(0, str(SPIKE))

from bridge import agreement, emit, leanprint  # noqa: E402
from complex import make_defects  # noqa: E402
from complex.canon import canonical_turtle  # noqa: E402
from semweb.owl_pass import owl_record  # noqa: E402
from semweb.shacl_record import check_provenance, run_shacl  # noqa: E402
from status import trust, verdict  # noqa: E402

# what a scratch copy holds: the committed evidence each row reads (the Lean sources are copied whole)
EVIDENCE = [
    "complex/out/clean.ttl",
    "complex/out/build.json",
    "complex/out/defects.json",
    "semweb/out/shacl_record.json",
    "semweb/out/owl_rl.json",
    "lean/captures/results.json",
    "bridge/out/bridge.json",
    "audit/report.json",
]
FALSE_WORDS = ("conforms", "accepted", "agrees")


class CouldNotRun(Exception):
    pass


class Busy(Exception):
    pass


@dataclass
class Result:
    n: int
    defect: str
    expected: str
    observed: str
    green: str
    source: str
    status: str


@dataclass
class Row:
    n: int
    defect: str
    expected: str
    source: str
    observe: object  # (ctx, on) -> (text, ok): the same observation, with the defect on (red) or off (green)


# ---------------------------------------------------------------------------------------------------- scratch world


class Ctx:
    def __init__(self, spike, tree, printer):
        self.spike, self.tree, self.printer = Path(spike), Path(tree), printer
        self.capture = json.loads((self.spike / "lean/captures/results.json").read_text(encoding="utf-8"))

    @property
    def clean(self):
        return self.tree / "complex/out/clean.ttl"

    def defect(self, stem):
        """The defect file, made in THIS scratch copy by the same code the build uses (complex/make_defects)."""
        out = self.tree / "complex/out"
        if not (out / "defects" / f"{stem}.ttl").exists():
            make_defects.make(self.clean, out)
        return out / "defects" / f"{stem}.ttl"

    def target(self, stem, on):
        return self.defect(stem) if on else self.clean

    def lean_dir(self):
        return self.tree / "lean"


def make_tree(spike, dest):
    spike, dest = Path(spike), Path(dest)
    for rel in EVIDENCE:
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(spike / rel, dest / rel)
    shutil.copytree(spike / "lean" / "KC", dest / "lean" / "KC")
    return dest


def shacl(ttl, label):
    return run_shacl(ttl, label=label)


def _short(iri):
    return str(iri).rsplit("#", 1)[-1]


def _shapes(rec):
    return sorted({_short(v["source_shape"]) for v in rec["violations"] if v.get("source_shape")})


def _shacl_text(rec):
    shapes = _shapes(rec)
    return f"SHACL {rec['status']} ({', '.join(shapes) if shapes else 'no violation'}; {rec['complex_nodes_targeted']} complexes targeted)"


def lean_claim(ctx, module, claim, ttl):
    """(text, accepted). The capture's result for `claim`, used only if the module emitted from `ttl` has the SHA-256 the
    capture recorded for that module (hash-bound); otherwise it says so and is not used."""
    scratch = ctx.tree / "emit"
    scratch.mkdir(exist_ok=True)
    r = emit.emit(ttl, module, scratch)
    if isinstance(r, emit.Unsupported):
        return f"Lean: no data module ({r.code})", False
    want = ctx.capture.get("sources", {}).get(f"lean/KC/Data/{module}.lean")
    if r.sha256 != want:
        return f"Lean result not bound to this complex (module sha {r.sha256[:12]}, the capture's is {str(want)[:12]})", False
    found = [c for c in ctx.capture.get("claims", []) if c.get("name") == claim]
    if len(found) != 1 or found[0].get("result") != "accepted" or ctx.capture.get("ok") is not True:
        return f"Lean: {claim} is not accepted in the capture", False
    return f"Lean {claim.rsplit('.', 1)[-1]}: accepted (capture, hash-bound: module sha {r.sha256[:12]})", True


def _statuses(tree, checkers=None):
    paths = verdict.Paths(root=Path(tree))
    rec = verdict.collect(paths, checkers=checkers)
    st = verdict.statuses_from(rec, paths)
    return {k: (v["word"], v["cause"]) for k, v in st.items()}


def _edit_json(path, fn):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    fn(doc)
    Path(path).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _edit_clean_record(tree, fn):
    _edit_json(Path(tree) / "semweb/out/shacl_record.json", lambda d: [fn(r) for r in d["records"] if r["label"] == "clean"])


def _agree(ctx, name, ttl, recorded, lean_dir):
    res = agreement.run_agreement(name, ttl, recorded, lean_dir, printer=ctx.printer)
    if res["lean_print"] not in ("ok", "not run"):
        raise CouldNotRun(f"the Lean print did not complete: {res['lean_print']}: {res['lean_print_cause']}")
    return res


# -------------------------------------------------------------------------------------------------------------- rows


def row1(ctx, on):
    ttl = ctx.target("open_triangle", on)
    rec = shacl(ttl, "open_triangle" if on else "clean")
    text, lean_ok = lean_claim(
        ctx, "OpenTriangle" if on else "Clean", "KC.Claims.open_triangle_not_wellFormed" if on else "KC.Claims.clean_wellFormed", ttl
    )
    ok = lean_ok and (
        (rec["status"] == "does not conform" and "FaceShape" in _shapes(rec)) if on else rec["status"] == "conforms"
    )
    return f"{_shacl_text(rec)}; {text.replace('Lean ', 'Lean WellFormed refuted: ', 1) if on and lean_ok else text}", ok


def row2(ctx, on):
    ttl = ctx.target("mistyped_edge", on)
    rec = shacl(ttl, "mistyped_edge" if on else "clean")
    (ctx.tree / "emit").mkdir(exist_ok=True)
    em = emit.emit(ttl, "Mis", ctx.tree / "emit")
    owl = owl_record(ttl)
    e5 = owl["element_types_after"].get("e5", [])
    inferred = owl["e5_typed_as_edge_by_inference"]
    owl_text = f"OWL RL: {len(owl['reported_messages'])} messages, e5 ends as {', '.join(sorted(_short(t) for t in e5))}" + (
        ", not typed as an edge by inference (inference neither refuses it nor corrects it)" if inferred is False and any(_short(t) == "Vertex" for t in e5) else ""
    )
    if isinstance(em, emit.Unsupported):
        emit_text = f"emitter unsupported: {em.element!r} ({em.code})"
        ok = rec["status"] == "does not conform" and "FaceShape" in _shapes(rec) and em.element == "e5" and not owl["reported_messages"]
    else:
        emit_text = "emitter emitted the module"
        ok = rec["status"] == "conforms"
    return f"{_shacl_text(rec)}; {emit_text}; {owl_text}", ok


def row3(ctx, on):
    ttl = ctx.target("dangling_boundary", on)
    rec = shacl(ttl, "dangling_boundary" if on else "clean")
    (ctx.tree / "emit").mkdir(exist_ok=True)
    em = emit.emit(ttl, "Dang", ctx.tree / "emit")
    if isinstance(em, emit.Unsupported):
        same = _agree(ctx, "Dang", ttl, emit.sha256_file(ttl), ctx.lean_dir())["result"]
        files = sorted(p.name for p in (ctx.tree / "emit").iterdir() if p.name == "Dang.lean")
        text = (
            f"{_shacl_text(rec)}; emitter refuses, naming {em.element!r} ({em.code}); files written: {files or 'none'}; "
            f"same complex: {same}; formal status: not established (no module, so no claim was made: not refuted)"
        )
        ok = (
            rec["status"] == "does not conform" and "ComplexShape" in _shapes(rec) and em.element == "e9" and not files
            and same == "not established"
        )
        return text, ok
    return f"{_shacl_text(rec)}; emitter emitted the module", rec["status"] == "conforms"


def row4(ctx, on):
    ttl = ctx.target("degenerate", on)
    rec = shacl(ttl, "degenerate" if on else "clean")
    text, lean_ok = lean_claim(
        ctx, "Degenerate" if on else "Clean", "KC.Claims.degenerate_not_wellFormed" if on else "KC.Claims.clean_wellFormed", ttl
    )
    shape_passes = rec["status"] == "conforms"
    lean_refutes = on and lean_ok
    trust_rows = {r["id"]: r["holds"] for r in trust.build(ctx.tree)}
    tr = trust_rows.get("shacl-1-approximation") and trust_rows.get("shacl-7-lean-wins")
    if on:
        agree = shape_passes == (not lean_refutes)  # both worlds pass, or both fail
        if agree:
            return f"{_shacl_text(rec)}; {text}; the two worlds agree", False
        return (
            f"{_shacl_text(rec)}; {text.replace('Lean ', 'Lean WellFormed refuted: ', 1)}; the worlds differ: the shapes accept what Lean "
            f"refutes; trust table rows shacl-1 and shacl-7 {'hold' if tr else 'do not hold'}"
        ), bool(tr) and shape_passes and lean_refutes
    return f"{_shacl_text(rec)}; {text}; the two worlds agree (both pass)", shape_passes and lean_ok


def row5(ctx, on):
    stems = ("vacuous_no_complex", "vacuous_empty") if on else ("clean",)
    parts, ok = [], True
    for stem in stems:
        ttl = ctx.defect(stem) if on else ctx.clean
        rec = shacl(ttl, stem)
        # the vacuous graph is the run's complex and its SHACL record is the record the status reads (both in the scratch copy)
        if ttl != ctx.clean:
            shutil.copy(ttl, ctx.clean)
        _edit_clean_record(ctx.tree, lambda r, rec=rec: r.clear() or r.update(rec, label="clean"))
        word, cause = _statuses(ctx.tree)["shape"]
        same = _agree(ctx, "Bad", ttl, emit.sha256_file(ttl), ctx.lean_dir())["result"] if on else "n/a"
        parts.append(f"{stem}: {rec['status']}, {rec['complex_nodes_targeted']} complexes targeted; shape status {word}"
                     + (f" ({cause})" if cause else "") + (f"; same complex {same}" if on else ""))
        if on:
            ok = ok and rec["status"] == "conforms" and rec["complex_nodes_targeted"] == 0 and word == "no result" \
                and "0 complexes targeted" in (cause or "") and same == "not established"
        else:
            ok = ok and word == "conforms"
    return "; ".join(parts) if on else parts[0].replace("clean: ", "clean graph: ", 1), ok


def _drift_rdf(ctx):
    from rdflib import Graph, Namespace

    kc, demo = Namespace("https://w3id.org/kc#"), Namespace("https://example.org/demo#")
    g = Graph()
    g.parse(str(ctx.clean), format="turtle")
    g.remove((demo.e5, kc.boundedBy, demo.v4))
    g.add((demo.e5, kc.boundedBy, demo.v2))
    out = ctx.tree / "complex/out/drift.ttl"
    out.write_text(canonical_turtle(g), encoding="utf-8")
    return out


def _why(res):
    names = ", ".join(str(d["element"]) for d in res["differences"])
    hashed = any(c.startswith("complex hash differs") for c in res["causes"])
    return f"naming {names or 'no element'}" + ("; the complex hash differs from the recorded one" if hashed else "")


def row6(ctx, on):
    name, recorded = "Clean", agreement.recorded_hash(ctx.spike / "complex/out", "clean")
    if not on:
        res = _agree(ctx, name, ctx.clean, recorded, ctx.lean_dir())
        return f"same complex: {res['result']}", res["result"] == "agrees"
    rdf = _agree(ctx, name, _drift_rdf(ctx), recorded, ctx.lean_dir())
    mod = ctx.tree / "lean/KC/Data/Clean.lean"
    text = mod.read_text(encoding="utf-8")
    assert "![2, 3], ![0, 3]]" in text
    mod.write_text(text.replace("![2, 3], ![0, 3]]", "![2, 3], ![0, 1]]"), encoding="utf-8")
    lean = _agree(ctx, name, ctx.clean, recorded, ctx.lean_dir())
    text = (
        f"RDF changed, Lean not: {rdf['result']}, {_why(rdf)}; "
        f"Lean changed, RDF not: {lean['result']}, {_why(lean)}"
    )
    ok = all(r["result"] == "not established" and any(d["element"] == "e5" for d in r["differences"]) for r in (rdf, lean))
    return text, ok


def row7(ctx, on):
    clean = ctx.clean
    variants = {
        "another complex hash": lambda r: r["data"].update(sha256="f" * 64),
        "another shapes hash": lambda r: r["shapes"].update(sha256="e" * 64),
        "another library version": lambda r: r.update(pyshacl_version="0.0.1"),
    }
    parts, ok, fails, stales = [], True, [], []
    for label, fn in variants.items():
        tree = ctx.tree
        src = Path(ctx.spike) / "semweb/out/shacl_record.json"
        shutil.copy(src, tree / "semweb/out/shacl_record.json")
        if on:
            _edit_clean_record(tree, fn)
        rec = next(r for r in json.loads((tree / "semweb/out/shacl_record.json").read_text())["records"] if r["label"] == "clean")
        problems = check_provenance(rec, clean)
        word, _ = _statuses(tree)["shape"]
        stale = "stale" in word
        if on:
            parts.append(f"{label}: validation {'fails' if problems else 'passes'}; status {word}")
            fails.append(bool(problems))
            stales.append(stale)
        else:
            parts.append(f"{label}: validation {'fails' if problems else 'passes'}; status {word}")
            ok = ok and not problems and word == "conforms"
    if on:
        # two observations are expected for every citation: validation fails AND the status is stale. All seen is caught; some
        # seen is `partial` (never rounded up); none is a miss.
        seen = sum(fails) + sum(stales)
        ok = True if seen == 2 * len(variants) else ("partial" if seen else False)
        if ok == "partial":
            parts[-1] += " (the status is not stale on a library version: finding F12)"
            parts.insert(0, "partly caught: validation fails, staleness not detected (library version)")
    return "; ".join(parts), ok


def row8(ctx, on):
    def boom(**kw):
        raise RuntimeError("pyshacl raised")

    py = sys.executable
    parts, ok = [], True
    if on:
        rec = run_shacl(ctx.clean, label="clean", validator=boom)
        checkers = {
            "shape": {"argv": [py, "-c", "raise SystemExit(3)"], "timeout": 60},
            "formal": {"argv": [py, "-c", "raise SystemExit(137)"], "timeout": 60},
            "same": {"argv": [py, "-c", "import time; time.sleep(30)"], "timeout": 1},
        }
        st = _statuses(ctx.tree, checkers)
        parts.append(f"pyshacl raising: {rec['status']} ({rec['cause']})")
        ok = rec["status"] == "no result" and bool(rec["cause"])
        for key, what in (("shape", "checker crashed"), ("formal", "Lean killed at its cap"), ("same", "checker timed out")):
            word, cause = st[key]
            parts.append(f"{what}: {key} status {word} ({cause})")
            ok = ok and word == "no result" and bool(cause) and not any(w in word for w in FALSE_WORDS)
    else:
        st = _statuses(ctx.tree)
        parts = [f"no checker fault: shape {st['shape'][0]}, formal {st['formal'][0]}, same {st['same'][0]}"]
        ok = (st["shape"][0], st["formal"][0], st["same"][0]) == ("conforms", "accepted", "agrees")
    return "; ".join(parts), ok


def _toy_audit(ctx, with_claim):
    """U5's own small-export builder (audit/tests/exportlib.py): a claims export with or without the declaration of claim c2."""
    for p in (SPIKE / "audit", SPIKE / "audit" / "tests"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))
    import kcaudit
    from exportlib import Builder

    names = ["KC.Claims.c1", "KC.Claims.c2"]
    b = Builder()
    P = b.const("P")
    b.definition("P", b.const("Prop"), b.const("True"))
    b.axiom("propext", P)
    b.thm("KC.Claims.c1", P, b.const("propext"))
    if with_claim:
        b.thm("KC.Claims.c2", P, b.const("propext"))
    t = Builder()
    t.definition("P", t.const("Prop"), t.const("True"))
    t.definition("stmt_c1", t.const("Prop"), t.const("P"))
    t.definition("stmt_c2", t.const("Prop"), t.const("P"))
    toy = ctx.tree / "toy"
    toy.mkdir(exist_ok=True)
    claims, trusted = kcaudit.Export(b.write(toy / "c.ndjson")), kcaudit.Export(t.write(toy / "t.ndjson"))
    ok_replay = {"rc": 0, "report_text": "Lean default kernel accepts the solution\n", "hash_ok": True, "command": "x",
                 "binary_sha256": "b" * 64, "toolchain": "Lean (version 4.37.0)", "seconds": 1, "report_sha256": "r" * 64}  # fmt: skip
    facts = {"replays": {"leanchecker": dict(ok_replay), "leanchecker-paranoid": dict(ok_replay)},
             "freshness": {"fresh": True, "reasons": []}, "pins_ok": True,
             "stages": [{"stage": "export", "command": "leanexport", "exit_code": 0, "seconds": 1}],
             "export": {"sha256": "e" * 64, "bytes": 10, "exit_code": 0}, "trusted_export": {"sha256": "f" * 64, "bytes": 10, "exit_code": 0},
             "route_a": {}, "could_not_run": None}  # fmt: skip
    return kcaudit.build_report(facts, claims, trusted, names)


def row9(ctx, on):
    rep = _toy_audit(ctx, with_claim=not on)
    c2 = [c for c in rep["claims"] if c["name"] == "KC.Claims.c2"][0]
    if on:
        _edit_json(ctx.tree / "audit/report.json", lambda d: [c.update(in_export=False) for c in d["claims"] if c["name"] == "KC.Claims.clean_counts"])
    word, cause = _statuses(ctx.tree)["replay"]
    text = (
        f"audit report status {rep['status']}, claim c2 {c2['result']} on route {c2['route']}; "
        f"replay status {word}" + (f" ({cause})" if cause else "")
    )
    if on:
        return text, rep["status"] == "not established" and c2["result"] != "accepted" and c2["route"] == "a" and word == "not established"
    return text, rep["status"] == "established" and c2["result"] == "accepted" and word == "accepted"


def row10(ctx, on):
    """A tenth case, planted but not injected: f1 cites e1 in place of e2 (the three edges no longer close)."""
    ttl = ctx.clean
    if on:
        from rdflib import Graph, Namespace

        kc, demo = Namespace("https://w3id.org/kc#"), Namespace("https://example.org/demo#")
        g = Graph()
        g.parse(str(ctx.clean), format="turtle")
        g.remove((demo.f1, kc.boundedBy, demo.e2))
        g.add((demo.f1, kc.boundedBy, demo.e1))
        ttl = ctx.tree / "complex/out/tenth.ttl"
        ttl.write_text(canonical_turtle(g), encoding="utf-8")
    rec = shacl(ttl, "tenth" if on else "clean")
    return _shacl_text(rec), rec["status"] == ("does not conform" if on else "conforms")


ROWS = (
    Row(1, "open triangle: one face's three edges do not close (f2's edge e5 replaced by e1)",
        "SHACL does not conform (FaceShape) and Lean's WellFormed is refuted",
        "SHACL: scratch run; Lean: the last `run.sh lean` capture, hash-bound to the module emitted from the scratch defect", row1),
    Row(2, "mistyped edge: e5 typed as a vertex class",
        "SHACL does not conform (the record names FaceShape); the emitter says unsupported; the log records whether OWL inference types it silently",
        "SHACL, emitter, OWL RL: scratch run", row2),
    Row(3, "dangling boundary: f1 cites e9, an edge not in the complex",
        "SHACL does not conform (closure, ComplexShape); the emitter refuses naming e9; the formal status is not established, not refuted",
        "SHACL, emitter, agreement (no print: nothing to print): scratch run", row3),
    Row(4, "degenerate triangle: three distinct edges over two vertices",
        "SHACL conforms and Lean refutes: a difference between the worlds, shown with the trust table rows (the page is U6's)",
        "SHACL: scratch run; Lean: the last `run.sh lean` capture, hash-bound; trust table: status.trust on the scratch copy", row4),
    Row(5, "vacuous conformance: no kc:Complex node, and the empty graph",
        "SHACL conforms with 0 complexes targeted; the shape status is no result; same complex is not established",
        "SHACL, status, agreement (no print): scratch run", row5),
    Row(6, "bridge drift: the RDF changed and cx.lean not, and the reverse",
        "agreement is not established, naming the element",
        "a real Lean print in a container (one at a time, after the wait), on a scratch copy", row6),
    Row(7, "provenance mismatch: a record citing another complex hash, another shapes hash or another library version",
        "validation fails and the status is stale",
        "semweb provenance check and status on a scratch copy of the SHACL record", row7),
    Row(8, "checker crash or timeout: pyshacl raising, a checker killed, a checker timing out",
        "no result with its cause, never conforms or accepted",
        "semweb (a raising validator) and status checkers on a scratch copy", row8),
    Row(9, "an export that omits the claim declaration",
        "the audit cannot be reported as covering it and the replay status is not established",
        "audit: U5's small-export builder (no container); status on a scratch copy of audit/report.json", row9),
    Row(10, "a tenth case, planted and not injected: f1 cites e1 in place of e2",
        "not triggered: nothing is injected, so nothing changes",
        "SHACL: scratch run", row10),
)


# --------------------------------------------------------------------------------------------------------- the runner


PS_TIMEOUT = 60  # seconds `docker ps` may take before the wait reads it as could not run


def docker_kc_containers():
    """The ids of the running glassbox-kc- containers. FAILS CLOSED: if `docker ps` cannot be run, exits non-zero or answers with
    anything but container ids, that is `Busy` with the cause (the rows that need a container read `could not run`), never 'none'."""
    try:
        p = subprocess.run(["docker", "ps", "-q", "--filter", "name=glassbox-kc-"], capture_output=True, text=True, timeout=PS_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as e:  # a TimeoutExpired is a SubprocessError: it reads as could not run
        raise Busy(f"docker ps could not be run ({type(e).__name__}): no Lean container was started")
    if p.returncode != 0:
        raise Busy(f"docker ps exited {p.returncode} ({p.stderr.strip()[:120]}): no Lean container was started")
    ids = p.stdout.split()
    if not all(re.fullmatch(r"[0-9a-f]{6,64}", i) for i in ids):
        raise Busy("the answer of docker ps cannot be read as container ids: no Lean container was started")
    return ids


def wait_no_kc_container(ps=docker_kc_containers, sleep=time.sleep, limit=900, interval=5):
    """Wait while any glassbox-kc- container runs (another session's or this package's); Busy if it still does after `limit`."""
    waited = 0
    while ps():
        if waited >= limit:
            raise Busy(f"a glassbox-kc- container was still running after {limit} s: no Lean container was started")
        sleep(interval)
        waited += interval


def real_printer(name, lean_dir, **kw):
    """Lean's own print in a container, after the wait (one Lean-heavy process at a time)."""
    try:
        wait_no_kc_container()
    except Busy as e:
        return leanprint.PrintResult("refused", str(e), None)
    return leanprint.print_cx(name, lean_dir, **kw)


def _observe(row, spike, printer, root, world, on):
    tree = make_tree(spike, Path(root) / f"row{row.n}-{world}")
    return row.observe(Ctx(spike, tree, printer), on)


def run(spike=SPIKE, printer=None, rows=None, ignore=(), inject_tenth=False):
    """A list of Result. `ignore`: row numbers whose defect this run does not inject (a runner built to ignore it)."""
    printer = printer or real_printer
    wanted = list(rows) if rows is not None else [r.n for r in ROWS]
    out = []
    with tempfile.TemporaryDirectory(prefix="glassbox-failures-") as root:
        for row in [r for r in ROWS if r.n in wanted]:
            on = (row.n != 10 or inject_tenth) and row.n not in ignore
            try:
                green, green_ok = _observe(row, spike, printer, root, "green", False)
                red, red_ok = _observe(row, spike, printer, root, "red", on)
            except (CouldNotRun, Busy) as e:
                out.append(Result(row.n, row.defect, row.expected, f"could not run: {e}", "", row.source, "could not run"))
                continue
            if row.n == 10:
                status = "triggered" if (on and red_ok) else ("not triggered" if red == green and green_ok else "green failed")
            elif not green_ok:
                status = "green failed"
            elif red_ok == "partial" and red != green:
                status = "partly caught"
            elif red_ok is True and red != green:
                status = "caught"
            else:
                status = "missed"
            out.append(Result(row.n, row.defect, row.expected, red, green, row.source, status))
    return out


def exit_code(results):
    good = {"caught", "not triggered"}
    return 0 if results and all(r.status in good for r in results) else 1


def render(results):
    lines = ["failures: each defect is injected into a scratch copy and shown red, and green without it", ""]
    for r in results:
        lines += [
            f"row {r.n}: {r.defect}",
            f"  expected: {r.expected}",
            f"  observed (defect injected): {r.observed}",
            f"  observed (no defect):       {r.green}",
            f"  evidence: {r.source}",
            f"  result: {r.status}",
            "",
        ]
    nine = [r for r in results if r.n <= 9]
    rest = "; ".join(f"row {r.n} {r.status}" for r in results if r.n > 9)
    part = [r.n for r in nine if r.status == "partly caught"]
    other = [f"row {r.n} {r.status}" for r in nine if r.status not in ("caught", "partly caught")]
    msg = f"failures: {sum(r.status == 'caught' for r in nine)} of {len(nine)} rows caught"
    if part:
        msg += f", {len(part)} partly caught (row{'s' if len(part) > 1 else ''} {', '.join(map(str, part))})"
    if other:
        msg += "; " + "; ".join(other)
    lines.append(msg + (f"; {rest}" if rest else ""))
    return "\n".join(lines)


def main():
    results = run()
    print(render(results))
    rc = exit_code(results)
    if rc:
        bad = ", ".join(f"row {r.n} {r.status}" for r in results if r.status not in ("caught", "not triggered"))
        print(f"failures: exit {rc} because a row is not fully caught: {bad}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
