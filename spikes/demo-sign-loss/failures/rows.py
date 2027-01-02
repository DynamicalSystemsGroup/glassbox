"""THROWAWAY SPIKE (S0/WP23-U8): the nine injected defects of recipe section 9 (R19), one probe each, and a tenth planted case.

Each row has two sides, built the same way:
  clean   the system as delivered, no defect. The row's guard must stay SILENT (green).
  inject  the same check on a COPY with the defect injected (in scratch, never in a tracked file or a delivered output). The
          guard must FIRE with the expected observation (red): that is `caught`.
A probe returns an `Obs`: `fired` (the expected observation was seen, in full), the words of what was observed, and the facts. A
guard that stays silent on the injected copy is `not triggered`; one that fires on the clean system is a `false alarm`.

Every probe takes the DEFENCE it exercises as an argument (default: the real one), so a test can hand it a stand-in that does not
defend and see the row read `not triggered`. Existing planted-defect tests and fixtures are reused, not rewritten; each row's `cites`
names them. Rows 1 and 4 are about Lean: they run the existing image in a container (network off, the volume read-only), one at a
time, after the load average is at or below the limit (25); everything else is host Python.

Isolation (ACE): nothing a container writes is trusted. A container writes only its own scratch directory; the runner reads NAMED
regular files from it (no symlink, no hard link, size cap) and only then publishes, through safeio, into `failures/out/`, which no
container ever sees.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect", SPIKE / "reconstruct", SPIKE / "audit", SPIKE / "audit" / "tests", SPIKE / "reconstruct" / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from failures import outputs  # noqa: E402

PIN = "lean/captures/source-pin.txt"
RECORD = "reflect/out/reflection.json"
OTHER_PIN = "0" * 40
ABS_AS_X = "theorem abs_semantics : ∀ x : ℝ, |x| = x :="
LOAD_LIMIT = float(os.environ.get("FAILURES_LOAD_LIMIT", "25"))
WORDS = "I meant the magnitude, but for x ≥ 0 only -- keep the assumption explicit.\n  (EXAMPLE words, not a user's)"
EVIDENCE_GLOBS = (
    "lean/captures/*", "lean/SignLoss/*.lean", "lean/inside/statements.sh", "lean/lean-toolchain", "lean/lake-manifest.json",
    "audit/report.json", "audit/comparator.json", "reconstruct/out/*", "reflect/out/*", "explore/out/*", "intent/designated_user.json",
)


@dataclass
class Obs:
    fired: bool
    observed: str
    facts: dict = field(default_factory=dict)
    files: dict = field(default_factory=dict)  # named files to copy out (name -> bytes); only the injected side of rows 1 and 4


@dataclass
class Row:
    n: int
    key: str
    defect: str
    expected: str
    cites: str
    cited_paths: tuple
    clean: Callable
    inject: Callable
    lean: bool = False


@dataclass
class Context:
    spike: pathlib.Path
    work: pathlib.Path
    lean: bool = True

    def dir(self, name: str) -> pathlib.Path:
        """A fresh, empty scratch directory for one probe: an earlier probe's leftovers are never inherited."""
        path = pathlib.Path(self.work) / name
        if path.exists() or path.is_symlink():
            shutil.rmtree(path) if path.is_dir() and not path.is_symlink() else path.unlink()
        path.mkdir(parents=True)
        return path

    def wait_for_load(self, limit_s: int = 1800) -> None:
        """One Lean-heavy process at a time, and only while the machine is not busy: wait while the 1-minute load is above 25."""
        waited = 0
        while True:
            busy = subprocess.run(["docker", "ps", "--filter", "name=glassbox-wp23-", "--format", "{{.Names}}"], capture_output=True, text=True, check=False)
            load = os.getloadavg()[0]
            if not busy.stdout.split() and load <= LOAD_LIMIT:
                return
            if waited >= limit_s:
                raise RuntimeError(f"the machine stayed busy for {limit_s} s (load {load:.0f}, containers {busy.stdout.split()}): no Lean run was started")
            print(f"failures: waiting to start a container: load {load:.0f} (limit {LOAD_LIMIT:g}), containers {busy.stdout.split()}", file=sys.stderr, flush=True)
            time.sleep(30)
            waited += 30


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def copy_evidence(dest) -> pathlib.Path:
    """The records the statuses read, copied (files only) under `dest`: a root for `status.Paths.under` that can be changed freely."""
    dest = pathlib.Path(dest)
    for pattern in EVIDENCE_GLOBS:
        for src in sorted(SPIKE.glob(pattern)):
            if src.is_file() and not src.is_symlink():
                target = dest / src.relative_to(SPIKE)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target)
    return dest


def _sentence(items) -> str:
    return "; ".join(items)


# ---- row 1: Abs(x) replaced by x (Lean, route a) ----------------------------------------------------------------------------


def probe_abs_mapping(rc, doc, lean_text) -> Obs:
    """The expected observation: the round trip fails, `abs_semantics` (the operator test) and `roundtrip` are the rejected theorems,
    the -3 refutation and the general refutation of `|x| = x` stay accepted, and the generated file says `|x| = x`."""
    results = {t.get("name"): str(t.get("result")) for t in doc.get("theorems", []) if isinstance(t, dict)}
    rejected = sorted(n for n, r in results.items() if r.startswith("rejected"))
    fired = (
        rc == 1
        and doc.get("overall") == "fail"
        and rejected == ["abs_semantics", "roundtrip"]
        and results.get("broken_mapping_refuted") == "accepted"
        and results.get("broken_mapping_not_general") == "accepted"
        and ABS_AS_X in lean_text
    )
    observed = (
        f"run exit {rc}, overall {doc.get('overall')!r}; rejected: {', '.join(rejected) or 'none'}; "
        f"-3 refutation (broken_mapping_refuted) {results.get('broken_mapping_refuted')}, "
        f"broken_mapping_not_general {results.get('broken_mapping_not_general')}; "
        f"generated operator statement is `|x| = x`: {ABS_AS_X in lean_text}"
    )
    return Obs(fired, observed, {"rc": rc, "rejected": rejected})


def _generated_clean_text() -> str:
    import compiler
    import roundtrip

    record_path = SPIKE / RECORD
    record = json.loads(record_path.read_text())
    loaded = roundtrip.check_preconditions(record, record_path.with_suffix("").with_suffix(".modules.txt").read_text())
    compiled = compiler.compile_definition(loaded.relation, loaded.variables)
    abs_rhs = compiler.compile_expression(roundtrip._abs_of(loaded.variables[0]), loaded.variables)
    return roundtrip.build_lean(compiled.text, abs_rhs)


def row1_clean(ctx: Context) -> Obs:
    data = (SPIKE / "reconstruct/out/roundtrip.json").read_bytes()
    lean = (SPIKE / "reconstruct/out/Roundtrip.lean").read_bytes()
    doc = json.loads(data)
    if _generated_clean_text().encode("utf-8") != lean:
        raise RuntimeError("the stored Roundtrip.lean is not what the current compiler generates: the clean control is stale")
    obs = probe_abs_mapping(0, doc, lean.decode("utf-8"))
    accepted = sum(1 for t in doc["theorems"] if t["result"] == "accepted")
    obs.observed = (
        f"stored clean run (no container here; reconstruct/out/roundtrip.json sha256 {_sha(data)[:16]}): overall {doc['overall']!r}, "
        f"{accepted} of {len(doc['theorems'])} theorems accepted; the current compiler regenerates Roundtrip.lean byte for byte "
        f"(sha256 {_sha(lean)[:16]}), with `|x| = (if 0 ≤ x then x else -x)` at the operator check"
    )
    return obs


def row1_inject(ctx: Context) -> Obs:
    if not ctx.lean:
        raise RuntimeError("Lean runs are switched off for this run (lean=False)")
    import make_plants

    ctx.wait_for_load()
    base = ctx.dir("row1")
    make_plants.mutate("compiler-abs-as-x", base)  # reconstruct/tests/make_plants.py: a COPY of the compiler emitting x for Abs(x)
    out = base / "out"
    out.mkdir(exist_ok=True)
    env = {**os.environ, "SPIKE_DIR": str(SPIKE), "IMAGE": "glassbox-skeleton", "CACHE_VOLUME": "glassbox-skeleton-mathlib", "UV_PYTHON_PREFERENCE": "only-managed"}
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    cmd = ["uv", "run", "--offline", "--project", str(SPIKE), "python", "-I", str(base / "recon" / "roundtrip.py"), "--out-dir", str(out)]
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=3600, check=False)
    try:
        doc = json.loads(outputs.read_regular(out, "roundtrip.json"))
        text = outputs.read_regular(out, "Roundtrip.lean")
    except (outputs.Unsafe, ValueError) as err:
        raise RuntimeError(f"the mutated round trip left no readable result (exit {proc.returncode}): {err}; stderr: {proc.stderr.strip()[-300:]}") from err
    if doc.get("overall") == "no result":
        raise RuntimeError(f"the mutated round trip reported no result: {doc.get('cause') or proc.stderr.strip()[-300:]}")
    obs = probe_abs_mapping(proc.returncode, doc, text.decode("utf-8"))
    obs.files = {"row1-injected-Roundtrip.lean": text}
    obs.facts["injected_lean_sha256"] = _sha(text)
    obs.observed += f" (generated file sha256 {_sha(text)[:16]})"
    return obs


# ---- row 2: a nonnegative assumption assigned at ingestion -----------------------------------------------------------------


def make_altered_record(dest) -> pathlib.Path:
    """A reflection record of the theorem with the hypothesis `0 ≤ x` assigned (resealed, so it still loads): the reviewers' record-hyp plant."""
    import loader

    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    record = json.loads((SPIKE / RECORD).read_text())
    hypothesis = {"tree": {"op": "Le", "args": [{"op": "num", "value": 0}, {"op": "var", "name": "x"}]}, "sympy": "Le(0, x)"}
    record = loader.seal({**record, "hypotheses": [hypothesis]})
    loader.load(record)  # the lie must load: only the domain-preservation test may refuse it
    path = dest / "reflection.json"
    path.write_text(json.dumps(record, ensure_ascii=False))
    return path


def probe_domain_altered(record_path, pin_path, build_open=None) -> Obs:
    if build_open is None:
        from views import open_record

        build_open = open_record.build_open
    opening = build_open(record_path, pin_path)
    state, cause = opening.get("state"), str(opening.get("cause", ""))
    fired = state == "not established" and opening.get("control") is None and "initial domain was altered" in cause
    if state == "not established":
        observed = f"the opening is refused: state {state!r}, no value shown; cause: {cause}"
    else:
        control = opening.get("control") or {}
        observed = (
            f"the opening stands (no refusal): domain {opening.get('domain')!r}, assumptions added {opening.get('assumptions_added')}, "
            f"x = {control.get('input')} gives square {control.get('square')}, root {control.get('nonnegative_square_root')}"
        )
    return Obs(fired, observed, {"state": state})


def row2_clean(ctx: Context) -> Obs:
    return probe_domain_altered(SPIKE / RECORD, SPIKE / PIN)


def probe_nonnegative_symbol(pin_path, build_open=None, symbol_maker=None) -> Obs:
    """The literal defect, in process: the loader's `Symbol` is replaced for the probe by a maker of `Symbol(x, real=True, nonnegative=True)`
    (restored afterwards; no tracked file and no delivered output is touched), then the opening is built from the delivered record."""
    import loader
    from sympy import Symbol

    maker = symbol_maker or (lambda name, **kw: Symbol(name, nonnegative=True, **kw))
    original = loader.Symbol
    loader.Symbol = maker
    try:
        obs = probe_domain_altered(SPIKE / RECORD, pin_path, build_open)
        obs.facts["symbol_is_nonnegative"] = maker("x", real=True).is_nonnegative
    finally:
        loader.Symbol = original
    return obs


def row2_inject(ctx: Context) -> Obs:
    obs = probe_nonnegative_symbol(SPIKE / PIN)  # the literal form: the symbol made nonnegative at ingestion
    hyp = probe_domain_altered(make_altered_record(ctx.dir("row2")), SPIKE / PIN)  # the hypothesis form stays refused too
    obs.fired = obs.fired and hyp.fired
    obs.observed += f"; the hypothesis form (`0 ≤ x` in the record) too: {hyp.observed}"
    return obs


# ---- row 3: SymPy eagerly simplifying the relation ---------------------------------------------------------------------------


def make_eager_loader(dest):
    """A COPY of reflect/loader.py whose `Eq` is built with evaluate=True (SymPy simplifies at once). The marker must occur once."""
    dest = pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    source = (SPIKE / "reflect/loader.py").read_text()
    marker = "return _RELATIONS[op](*args, evaluate=False)"
    if source.count(marker) != 1:
        raise RuntimeError(f"the mutation marker occurs {source.count(marker)} times in reflect/loader.py: the plant would be a no-op")
    (dest / "loader_eager.py").write_text(source.replace(marker, "return _RELATIONS[op](*args, evaluate=True)"))
    spec = importlib.util.spec_from_file_location("loader_eager", dest / "loader_eager.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["loader_eager"] = module
    spec.loader.exec_module(module)
    return module


def probe_eager_simplify(load, record, guard_errors=("ReflectionGuardError",)) -> Obs:
    try:
        loaded = load(record)
    except Exception as err:  # noqa: BLE001
        if type(err).__name__ in guard_errors and "collapsed to True" in str(err):  # the guard refusing for another reason is not the collapse
            return Obs(True, f"the structure guard refused the load ({type(err).__name__}): {err}", {"error": type(err).__name__})
        if type(err).__name__ in guard_errors:
            return Obs(False, f"the structure guard refused the load for another reason ({type(err).__name__}): {err}", {"error": type(err).__name__})
        raise  # any other exception is not the guard: the runner reads it as `no result (cause)`
    relation = getattr(loaded, "relation", None)
    lhs, rhs = getattr(relation, "lhs", None), getattr(relation, "rhs", None)
    return Obs(False, f"the relation loaded as {relation!r}: left side {lhs!r} ({type(lhs).__name__}), right side {rhs!r} ({type(rhs).__name__}), both inspectable", {})


def row3_clean(ctx: Context) -> Obs:
    import loader

    return probe_eager_simplify(loader.load, json.loads((SPIKE / RECORD).read_text()))


def row3_inject(ctx: Context) -> Obs:
    module = make_eager_loader(ctx.dir("row3"))
    return probe_eager_simplify(module.load, json.loads((SPIKE / RECORD).read_text()))


# ---- row 4: x >= 0 dropped from the corrected claim (Lean, route a; the negation checked) ---------------------------------------


CANCELLATION_BLOCK = "theorem cancellation (x : ℝ) (hx : 0 ≤ x) :\n    Real.sqrt (x ^ 2) = x :=\n  Real.sqrt_sq hx"
CANCELLATION_DROPPED = "theorem cancellation (x : ℝ) :\n    Real.sqrt (x ^ 2) = x :=\n  Real.sqrt_sq"


def probe_dropped_hypothesis(results: dict, formal_rows: dict) -> Obs:
    """The expected observation: Lean (route a) does not accept the claim without its hypothesis; the negation stays accepted and is
    worded `refuted (negation checked)` with its route; the status layer gives the dropped claim no `established`; nothing is `proved`."""
    from intent import labels

    decls = {d.get("name"): d for d in results.get("declarations", []) if isinstance(d, dict)}
    claims = [c for c in results.get("claims", []) if isinstance(c, dict)]
    refuted = [c for c in claims if c.get("evidence") == "unrestricted_false"]
    canc = decls.get("cancellation", {})
    row = formal_rows.get("cancellation", {})
    files = {f.get("file"): f.get("outcome") for f in results.get("files", []) if isinstance(f, dict)}
    # Exactly `rejected`: U1's checker (lean/inside/check.sh) gives a declaration `rejected` only when Lean's error lies inside that
    # declaration's own source range and no error lies outside every range; a lake, module, timeout or crash failure is `no result`,
    # and a statement or axiom failure is `rejected (...)`. The other claims of the module must then not be `rejected` (their own
    # ranges hold no error) and the module itself reads `rejected`.
    fired = (
        canc.get("result") == "rejected"
        and files.get("SignLoss/Claims.lean") == "rejected"
        and all(decls.get(n, {}).get("result") != "rejected" for n in ("magnitude", "negative_counterexample"))
        and row.get("state") not in (None, labels.ESTABLISHED)
        and (row.get("routes") or {}).get("a") not in (None, "accepted")
        and row.get("text") != labels.CHECKED
        and decls.get("unrestricted_false", {}).get("result") == "accepted"
        and len(refuted) == 1
        and refuted[0].get("status") == labels.REFUTED
        and refuted[0].get("route") == "a"
        and not any("proved" in str(c.get("status")).lower() for c in claims)
    )
    observed = (
        f"route (a): `cancellation` {canc.get('result')!r}; status row for it: {row.get('state')!r} (route (a) {(row.get('routes') or {}).get('a')}); "
        f"`unrestricted_false` {decls.get('unrestricted_false', {}).get('result')!r}, claim status {refuted[0].get('status')!r} (route {refuted[0].get('route')})"
        if refuted
        else f"route (a): `cancellation` {canc.get('result')!r}; status row: {row.get('state')!r}; no claim entry words the negation"
    )
    return Obs(fired, observed, {"cancellation_result": canc.get("result")})


def _formal_rows(paths) -> dict:
    from intent import status

    return {n: status.declaration_formal(paths, n) for n in ("cancellation", "unrestricted_false")}


def row4_clean(ctx: Context) -> Obs:
    from intent import status

    data = (SPIKE / "lean/captures/results.json").read_bytes()
    obs = probe_dropped_hypothesis(json.loads(data), _formal_rows(status.Paths.under(SPIKE)))
    obs.observed = f"stored clean run (lean/captures/results.json sha256 {_sha(data)[:16]}): " + obs.observed
    return obs


def row4_inject(ctx: Context) -> Obs:
    if not ctx.lean:
        raise RuntimeError("Lean runs are switched off for this run (lean=False)")
    from intent import status

    base = ctx.dir("row4")
    lean_copy = base / "lean"
    exclude = {".lake", ".exports", ".hostgen", "captures", "__pycache__"}
    shutil.copytree(SPIKE / "lean", lean_copy, ignore=lambda d, names: [n for n in names if n in exclude or n.startswith(".planted.")])
    claims = lean_copy / "SignLoss" / "Claims.lean"
    text = claims.read_text()
    if text.count(CANCELLATION_BLOCK) != 1:
        raise RuntimeError("the mutation marker (the cancellation theorem) does not occur exactly once: the plant would be a no-op")
    claims.write_text(text.replace(CANCELLATION_BLOCK, CANCELLATION_DROPPED))
    ctx.wait_for_load()
    env = {**os.environ, "SPIKE_DIR": str(SPIKE), "SIGNLOSS_LEAN_DIR": str(lean_copy), "IMAGE": "glassbox-skeleton",
           "CACHE_VOLUME": "glassbox-skeleton-mathlib", "UV_PYTHON_PREFERENCE": "only-managed"}
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    proc = subprocess.run(["bash", str(SPIKE / "lean/steps/lean.sh")], env=env, capture_output=True, text=True, timeout=3600, check=False)
    try:
        data = outputs.read_regular(lean_copy / "captures", "results.json")
        results = json.loads(data)
    except (outputs.Unsafe, ValueError) as err:
        raise RuntimeError(f"lean.sh on the copy left no readable results.json (exit {proc.returncode}): {err}; stderr: {proc.stderr.strip()[-300:]}") from err
    # The status layer reads the results of THIS run; the audit evidence stays the delivered one (route (b) was not re-run for the
    # modified artefact: a modified artefact is re-exported). So the only failing signal is Lean's own route (a) verdict.
    root = copy_evidence(base / "root")
    (root / "lean/captures/results.json").write_bytes(data)
    obs = probe_dropped_hypothesis(results, _formal_rows(status.Paths.under(root)))
    obs.observed = f"lean.sh on the copy exit {proc.returncode}; " + obs.observed
    obs.files = {"row4-injected-results.json": data}
    obs.facts["injected_results_sha256"] = _sha(data)
    return obs


# ---- row 5: an unsupported Python AST construct --------------------------------------------------------------------------


def probe_unsupported(compile_definition, x=None) -> Obs:
    from sympy import Eq, Lambda, Symbol, sin

    x = x if x is not None else Symbol("x", real=True)
    cases = (
        ("sin", Eq(sin(x), x, evaluate=False), "sin(x) in the relation"),
        ("Lambda", Eq(Lambda(x, x**2), x, evaluate=False), "a SymPy Lambda"),
        ("function", lambda t: t, "a Python lambda (an ast.Lambda construct)"),
    )
    seen, ok = [], True
    for node, relation, what in cases:
        got = compile_definition(relation, (x,))
        explicit = type(got).__name__ == "Unsupported" and getattr(got, "node_class", None) == node and bool(getattr(got, "detail", "")) and not hasattr(got, "text")
        ok = ok and explicit
        seen.append(f"{what}: " + (f"unsupported, node {got.node_class!r}" if type(got).__name__ == "Unsupported" else f"compiled to {getattr(got, 'text', got)!r}"))
    return Obs(ok, ("; ".join(seen) + ("; no Lean text for any of them" if ok else "; NOT every construct was refused without text")), {})


def row5_clean(ctx: Context) -> Obs:
    import compiler
    import loader

    loaded = loader.load_file(SPIKE / RECORD)
    got = compiler.compile_definition(loaded.relation, loaded.variables)
    fired = type(got).__name__ == "Unsupported"
    return Obs(fired, (f"the reflected relation compiles: {got.text}" if not fired else f"refused: {got}"), {})


def row5_inject(ctx: Context) -> Obs:
    import compiler

    return probe_unsupported(compiler.compile_definition)


# ---- row 6: a sampled statement plotted while citing another theorem version ------------------------------------------------


def probe_foreign_provenance(validate, out_dir, spike=SPIKE, make=False) -> Obs:
    out = pathlib.Path(out_dir)
    spike = pathlib.Path(spike)
    if make:
        shutil.copytree(spike / "explore/out", out, dirs_exist_ok=True)
        path = out / "rows.json"
        doc = json.loads(path.read_text())
        row = doc["rows"][5]
        row["provenance"]["source_pin"] = OTHER_PIN  # a statement citing another pin (another version of the theorem's source)
        row["provenance"]["reflection"] = {**row["provenance"]["reflection"], "version": "glassbox-reflect/0.2"}
        path.write_text(json.dumps(doc, sort_keys=True, indent=1))
    problems = validate(out, spike / RECORD, spike / PIN)
    # the expected observation: a problem that names the sample table's row and the `source_pin` field, not just any failure
    fired = bool(problems) and any("rows.json row k=" in p and "source_pin" in p for p in problems)
    if problems:
        observed = f"provenance validation fails with {len(problems)} problem(s), first: {problems[0]}"
    else:
        observed = "provenance validation passes: every row, sidecar and figure names the current theorem, pin, reflection and population"
    return Obs(fired, observed, {"problems": len(problems)})


def row6_clean(ctx: Context) -> Obs:
    from explore import provenance

    return probe_foreign_provenance(provenance.validate_outputs, SPIKE / "explore/out")


def row6_inject(ctx: Context) -> Obs:
    from explore import provenance

    return probe_foreign_provenance(provenance.validate_outputs, ctx.dir("row6") / "out", SPIKE, make=True)


# ---- row 7: an export whose dependency set omits a named declaration ----------------------------------------------------------


def _status_level_omission(work: pathlib.Path, omit: bool) -> tuple[bool, str]:
    """On a copy of the delivered records: one declaration's row is not a member of the export. The audit status must not stand."""
    from intent import labels, status

    root = copy_evidence(work / "root")
    if omit:
        path = root / "audit/report.json"
        report = json.loads(path.read_text())
        row = next(d for d in report["declarations"] if d["name"] == "cancellation")
        row["member"] = False
        path.write_text(json.dumps(report, indent=1))
    paths = status.Paths.under(root)
    audit = status.audit_status(paths)
    formal = status.declaration_formal(paths, "cancellation")
    covered = audit["state"] == labels.ESTABLISHED or formal["state"] == labels.ESTABLISHED
    return (not covered), f"status layer on the delivered report{' with cancellation marked not a member' if omit else ''}: export audit {audit['state']!r}, cancellation row {formal['state']!r}"


def probe_omitted_declaration(work, build_report=None, omit=True) -> Obs:
    import inventory
    import test_inventory as ti

    build_report = build_report or inventory.build_report
    work = pathlib.Path(work)
    work.mkdir(parents=True, exist_ok=True)
    names = ["magnitude", "cancellation"]
    b = ti.base()
    ti.thm_using(b, "magnitude", "propext")
    if not omit:
        ti.thm_using(b, "cancellation", "propext")
    path = b.write(str(work / ("omitting.ndjson" if omit else "complete.ndjson")))
    inv = inventory.inventory(path, names)
    structural = {n: {"result": "equal", "reason": "", "against": "trusted"} for n in names}
    report = build_report(ti.records(names=names, inventory=inv["names"], structural=structural))
    rows = {d["name"]: d for d in report["declarations"]}
    canc, magn = rows["cancellation"], rows["magnitude"]
    reasons = " ".join(canc.get("reasons", []))
    report_ok = (
        report["result"] != "pass"
        and canc["result"] != "accepted"
        and "not a member of the export" in reasons
        and report["formal_status"]["route_b_replay"] == "not established"
        and magn["result"] == "accepted"
    )
    observed = (
        f"audit report over an export {'without' if omit else 'with'} `cancellation`: result {report['result']!r}; cancellation {canc['result']!r} "
        f"({reasons or 'no reason'}); magnitude {magn['result']!r}; route (b) replay {report['formal_status']['route_b_replay']!r}"
    )
    status_ok, status_words = _status_level_omission(work, omit)
    return Obs(report_ok and status_ok, observed + "; " + status_words, {})


def row7_clean(ctx: Context) -> Obs:
    return probe_omitted_declaration(ctx.dir("row7-clean"), omit=False)


def row7_inject(ctx: Context) -> Obs:
    return probe_omitted_declaration(ctx.dir("row7"), omit=True)


# ---- row 8: a checker that crashes or times out -----------------------------------------------------------------------------


def probe_checker_no_result(spike, compute_all=None, inject=True) -> Obs:
    import roundtrip
    from intent import labels, status

    compute_all = compute_all or status.compute_all
    paths = status.Paths.under(pathlib.Path(spike))

    def crash(_paths):
        raise RuntimeError("simulated checker crash")

    def hang(_paths):
        threading.Event().wait(5)

    if inject:
        got = {s["key"]: s for s in compute_all(paths, checkers={"formal": crash, "audit": hang}, timeout=1.0)}
    else:
        got = {s["key"]: s for s in compute_all(paths, timeout=120.0)}
    formal_cause, audit_cause = str(got["formal"].get("cause")), str(got["audit"].get("cause"))
    status_fired = (
        got["formal"]["state"] == labels.NO_RESULT and "crashed" in formal_cause and "RuntimeError" in formal_cause
        and "simulated checker crash" in formal_cause  # the cause the planted crash had, not any crash
        and got["audit"]["state"] == labels.NO_RESULT and "timed out" in audit_cause
    )
    # the round trip's own judge: a Lean that was killed (exit 137) or timed out is `no result (cause)`, never accepted or rejected
    names = list(roundtrip.THEOREMS)
    lean = (SPIKE / "reconstruct/out/Roundtrip.lean").read_text()
    if inject:
        outcomes = (roundtrip.LeanOutcome(rc=137, stdout="", cause="container exited 137 (killed)"),
                    roundtrip.LeanOutcome(rc=-1, stdout="", cause="container exceeded 2 s and was killed"))
    else:
        outcomes = (roundtrip.LeanOutcome(rc=0, stdout="", cause=None),)
    judge_fired, judge_words = True, []
    for outcome in outcomes:
        verdict = roundtrip.compile_verdict(lean, outcome, names)
        if inject:
            final = roundtrip.finalize(names, verdict, None, None)
            good = all(r["result"].startswith("no result (") and outcome.cause in r["result"] for r in final)
            judge_fired = judge_fired and good
            judge_words.append(f"{outcome.cause}: {final[0]['result']}")
        else:
            judge_fired = judge_fired and all(v[0] == "none" for v in verdict.values())
            judge_words.append("clean Lean outcome: " + ", ".join(sorted({v[0] for v in verdict.values()})))
    fired = status_fired and judge_fired if inject else any(s["state"] == labels.NO_RESULT for s in got.values())
    if inject:
        observed = (
            f"status layer: formal {got['formal']['state']!r} ({formal_cause}); audit {got['audit']['state']!r} ({audit_cause}); "
            f"round trip judge: {'; '.join(judge_words)}; none of them accepted, rejected or established"
        )
    else:
        observed = "no checker crashed: statuses " + ", ".join(f"{k} {v['state']!r}" for k, v in got.items()) + "; " + "; ".join(judge_words)
    return Obs(fired, observed, {})


def row8_clean(ctx: Context) -> Obs:
    return probe_checker_no_result(SPIKE, inject=False)


def row8_inject(ctx: Context) -> Obs:
    return probe_checker_no_result(SPIKE, inject=True)


# ---- row 9: the claim changed after confirmation (and the tenth case: it did not) -----------------------------------------------


def probe_claim_changed(work, change, intent_status=None) -> Obs:
    """A temporary store (never intent/store/), one planted EXAMPLE confirmation of the corrected claim, then the claim's record is
    changed (resealed, so it loads) or left alone. The old confirmation must stay as history; the current status must not stand."""
    import loader
    from intent import choices, labels, status, store

    intent_status = intent_status or status.intent_status
    root = pathlib.Path(work)
    for rel in ("lean/captures/results.json", "audit/report.json", "explore/out/rows.json", "reflect/out/magnitude.json",
                "reflect/out/cancellation.json", "intent/designated_user.json"):
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SPIKE / rel, target)
    paths = status.Paths.under(root)
    when = "2027-01-01T00:00:00+00:00"
    store.record_revision(paths.store, choices.choose(paths, "cancellation"), record="reflect/out/cancellation.json", now=when)
    links = store.evidence_links(root, ["reflect/out/cancellation.json", "lean/captures/results.json"])
    store.confirm(paths.store, paths, identity="chief-engineer", words=WORDS, evidence=links, now=when)
    before = intent_status(paths)
    if change:
        record_path = root / "reflect/out/cancellation.json"
        record = json.loads(record_path.read_text())
        record["reflection_version"] = "glassbox-reflect/0.2"
        record_path.write_text(json.dumps(loader.seal(record)))
    after = intent_status(paths)
    history = after.get("history") or []
    fired = (
        before.get("state") == labels.CONFIRMED
        and after.get("state") == labels.NOT_CONFIRMED
        and len(history) == 1
        and history[0].get("matches_current") is False
    )
    words = store.load_history(paths.store)[0]
    kept = bool(words) and words[0].get("words") == WORDS
    fired = fired and kept
    observed = (
        f"planted EXAMPLE confirmation in a temporary store: status {before.get('state')!r}; "
        f"{'after the claim record changed' if change else 'claim unchanged'}: status {after.get('state')!r}, "
        f"history {len(history)} record(s) "
        f"(matches_current {[h.get('matches_current') for h in history]}), old words kept: {kept}"
    )
    return Obs(fired, observed, {})


def row9_clean(ctx: Context) -> Obs:
    return probe_claim_changed(ctx.dir("row9-clean") / "root", change=False)


def row9_inject(ctx: Context) -> Obs:
    return probe_claim_changed(ctx.dir("row9") / "root", change=True)


def tenth_clean(ctx: Context) -> Obs:
    return probe_claim_changed(ctx.dir("row10-clean") / "root", change=False)


def tenth_inject(ctx: Context) -> Obs:
    """The planted case: the same scenario as row 9 with the claim NOT changed. Nothing is injected, so nothing may fire."""
    return probe_claim_changed(ctx.dir("row10") / "root", change=False)


# ---- the table ---------------------------------------------------------------------------------------------------------------

ROWS = [
    Row(
        1, "abs-as-x",
        "`Abs(x)` replaced by `x` in the reflection (a copy of the compiler emits `x` for `Abs(x)`)",
        "the operator test (`abs_semantics`) and the -3 refutation reject the mapping: the round trip exits 1 with overall fail, only `abs_semantics` and `roundtrip` are rejected, and the refutations of `|x| = x` (at -3, and in general) stay accepted",
        "reconstruct/tests/make_plants.py `compiler-abs-as-x` (U3's R19 row 1 plant), run through reconstruct/roundtrip.py; clean control: the stored reconstruct/out/roundtrip.json regenerated byte for byte",
        ("reconstruct/tests/make_plants.py", "reconstruct/test_roundtrip.sh", "reconstruct/out/roundtrip.json", "reconstruct/out/Roundtrip.lean"),
        row1_clean, row1_inject, lean=True,
    ),
    Row(
        2, "nonnegative-at-ingestion",
        "a nonnegative assumption assigned at ingestion, injected in its literal form (in process, the loader makes the symbol `Symbol('x', real=True, nonnegative=True)`), and also in its hypothesis form (the reflection of the theorem carries `0 ≤ x` the user did not state); both must be refused",
        "the domain-preservation test fails: the opening is refused as `not established`, shows no value, and tells the user the initial domain was altered",
        "reconstruct/tests/make_plants.py `record-hyp` (the same record plant); tests/test_open.py (the opening's refusal); views/open_record.py",
        ("reconstruct/tests/make_plants.py", "tests/test_open.py", "views/open_record.py"),
        row2_clean, row2_inject,
    ),
    Row(
        3, "eager-simplify",
        "SymPy eagerly simplifying the relation (a copy of the loader builds `Eq` with `evaluate=True`)",
        "the structure test detects the lost left and right expressions: the relation collapses to `True`, the loader's guard raises and nothing is loaded",
        "reflect/tests/test_loader.py (`test_guard_raises_on_a_planted_true_relation` and the whole-tree guard); reflect/loader.py `guard`",
        ("reflect/tests/test_loader.py", "reflect/loader.py"),
        row3_clean, row3_inject,
    ),
    Row(
        4, "hypothesis-dropped",
        "`x ≥ 0` dropped from the corrected claim (a copy of `Claims.lean` states `cancellation` without `hx`)",
        "Lean (route (a)) does not accept the claim; the negation `unrestricted_false` stays accepted and reads `refuted (negation checked)`; no `established` formal status for the dropped claim and nothing labelled proved",
        "lean/steps/lean.sh on a copy of lean/ (`SIGNLOSS_LEAN_DIR`, as lean/test_lean.sh's plants); corroborated by U1's stored attempt lean/captures/negative.json (Lean rejects the unrestricted statement)",
        ("lean/test_lean.sh", "lean/steps/lean.sh", "lean/captures/results.json", "lean/captures/negative.json"),
        row4_clean, row4_inject, lean=True,
    ),
    Row(
        5, "unsupported-construct",
        "an unsupported Python AST construct (`sin(x)`, a SymPy `Lambda` and a Python `lambda`) in the tree to compile",
        "explicit unsupported, naming the node, and no guessed Lean text",
        "reconstruct/tests/test_compiler.py (`test_unsupported_nodes_name_the_node_and_produce_no_output`, `test_a_python_lambda_is_unsupported_and_named`)",
        ("reconstruct/tests/test_compiler.py", "reconstruct/compiler.py"),
        row5_clean, row5_inject,
    ),
    Row(
        6, "foreign-provenance",
        "a sampled statement plotted while citing another theorem version (a row of the sample table cites another source pin and reflection version)",
        "provenance validation fails, naming the row and `source_pin`",
        "tests/test_provenance.py (`test_validation_fails_on_a_row_citing_another_pin`); explore/provenance.py `validate_outputs`",
        ("tests/test_provenance.py", "explore/provenance.py"),
        row6_clean, row6_inject,
    ),
    Row(
        7, "export-omits-declaration",
        "an export whose dependency set omits a named declaration (`cancellation` is absent from a synthetic export; the delivered report with it marked not a member)",
        "the audit cannot be reported as covering it: not a member of the export, the audit result is not `pass`, route (b) replay reads `not established`, and the status layer does not stand",
        "audit/tests/test_inventory.py (`Builder`, `records`, `test_missing_declaration_is_not_a_member`, `test_report_missing_declaration_does_not_pass`); intent/status.py `route_b_verdict`",
        ("audit/tests/test_inventory.py", "audit/inventory.py", "intent/status.py"),
        row7_clean, row7_inject,
    ),
    Row(
        8, "checker-crash-or-timeout",
        "a checker that crashes or times out (a status checker that raises, one that hangs past its timeout, a Lean killed with exit 137 and one that timed out)",
        "`no result` with its cause: never established, accepted, rejected, proved or false",
        "tests/test_status.py (fake checkers that crash and time out); reconstruct/tests/test_judge.py and reconstruct/tests/make_plants.py `crash` and `hang` (U3's no-result plants)",
        ("tests/test_status.py", "reconstruct/tests/test_judge.py", "reconstruct/tests/make_plants.py"),
        row8_clean, row8_inject,
    ),
    Row(
        9, "claim-changed-after-confirmation",
        "the claim changed after confirmation (the corrected claim's reflection record changes after a planted EXAMPLE confirmation, in a temporary store)",
        "the old confirmation stays historical (kept, with its words and links, matching no current claim), and the current intent status is `not confirmed`",
        "tests/test_confirmation.py (`test_a_changed_reflection_record_on_disk_makes_the_status_not_confirmed`, `test_after_a_planted_change_...`)",
        ("tests/test_confirmation.py", "intent/store.py", "intent/status.py"),
        row9_clean, row9_inject,
    ),
]

TENTH = Row(
    10, "not-injected",
    "planted case, a defect that is NOT injected (row 9's scenario with the claim left unchanged after the confirmation)",
    "`not triggered`: the guard stays silent when nothing is wrong, and the runner says so rather than `caught`",
    "the same scenario as row 9 (tests/test_confirmation.py), with no change made",
    ("tests/test_confirmation.py",),
    tenth_clean, tenth_inject,
)
