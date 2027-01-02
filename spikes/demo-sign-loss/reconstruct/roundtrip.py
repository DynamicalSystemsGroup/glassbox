"""THROWAWAY SPIKE (S0/WP23-U3): the reconstruction driver and the Lean round trip (R11, R12, R4).

Flow: load the reflection record through U2's loader (hash and guards apply) -> preconditions -> compile the loaded SymPy object
with the restricted compiler -> write `Roundtrip.lean` (fixed template + the compiler's output; NO string of the record) ->
process 1 (container, route (a)): `lake env lean --json -o build/Roundtrip.olean` compiles it to a module, its messages say which
theorems have an error in their range -> process 2 (a NEW container): a driver-generated `Axioms.lean` that imports the compiled
module and elaborates no generated or record text runs `#axioms_json` for the theorem names; the axioms come ONLY from its
messages, picked by their structured position (line and column of the driver's own command lines), never by text order.

A theorem is accepted only if process 1 shows no error in its range AND process 2 gives its axioms inside the allowlist; both
processes must exit 0 with complete `--json` output. When process 1 has errors no module is written, so the driver compiles the
file again with the rejected theorems removed (a "salvage" stage) to inventory the others; that stage is a full check of what it
keeps. This module decides nothing about mathematics: every status is Lean's; a verdict is never read from prose. A crash, a
timeout, an early exit or a container that did not start is "no result (cause)", never accepted and never rejected.

Exit codes: 0 every theorem accepted and the imported-side check holds; 1 something rejected; 2 usage; 3 refused by a
precondition (named); 4 unsupported node (named; no Lean text produced); 5 at least one theorem has no result;
6 a planted file (--lean-file) in which every theorem reads accepted: a planted file is never a verdict, so never exit 0.

Trust (labelled): route (a) is evidence about an honest file only. The compiled `.olean` can still have been forged by
elaborator code in process 1 (P2); only U7's replay of an export closes that.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass

HERE = pathlib.Path(__file__).resolve().parent
SPIKE = pathlib.Path(os.environ.get("SPIKE_DIR") or HERE.parent).resolve()
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SPIKE / "reflect"))

import compiler
import loader

ALLOWED_AXIOMS = ("propext", "Classical.choice", "Quot.sound")
DECLARATION = "Real.sqrt_sq_eq_abs"
THEOREMS = (
    "imported_resolves",
    "roundtrip",
    "abs_semantics",
    "broken_mapping_refuted",
    "broken_mapping_not_general",
)
IMPORTED_TEMPLATE = "def imported (x : ℝ) : Prop := type_of% (Real.sqrt_sq_eq_abs x)"
RETYPED_LITERALS = (
    "Real.sqrt (x ^ 2) = |x|",
    "√(x ^ 2) = |x|",
    "√(x^2) = |x|",
    "Real.sqrt (x^2) = |x|",
)
LOCK_PATH = SPIKE / "reconstruct" / ".build" / "lock"
GRACE_S = int(
    os.environ.get("ROUNDTRIP_GRACE", "300")
)  # the host's wait beyond Lean's own timeout before it kills the container
NOT_GONE = "the container could not be confirmed gone, so its scratch was not read"
READ_CAP = (
    64 * 1024 * 1024
)  # a file a container wrote that is larger than this is refused, not read into memory
FORGED = "forged or duplicate axioms output"

CAVEAT = (
    "This shows that Lean's kernel, in route (a) (lake env lean on the generated file in a process that imports only Mathlib and "
    "that file, no claim file), accepted three things for this one generated instance: (i) the pointwise equivalence of the "
    "reconstructed statement with the type of the constant Real.sqrt_sq_eq_abs, taken by reference (type_of%) and not retyped; "
    "(ii) |x| = if 0 <= x then x else -x, with the right-hand side produced by the compiler's own translation of Abs; (iii) the "
    "refutation of the broken mapping Abs(x) -> x at -3. No record string enters the generated Lean file unvalidated; a resealed "
    "record with a valid self-hash cannot change the Lean source except through the compiled relation. It does not show that the "
    "compiler is correct in general, that SymPy or the plots are, or that the reflection is a proof: the reflector is elaborator "
    "code run in-process (P2) and the generated file is itself code checked by the same process that runs it (P2 hole 1). "
    "Limits of route (a), each a P2 hole: the round trip's own Lean process can write `/work/out` (P2); the axiom inventory runs "
    "in a separate process that imports the compiled module and elaborates no generated or record text, but the compiled module "
    "can still have been forged by elaborator code in the first process (P2), and only U7's replay closes that; the operator "
    "check is the compiler's Abs rule at Abs(x), so it checks that one instance and not the Abs rule on other arguments. Route "
    "(a) is evidence about an honest file only. Route (b), independent kernel replay of an export, is U7's and is not claimed here."
)

HEADER = """/-
  THROWAWAY SPIKE (S0/WP23-U3). GENERATED by reconstruct/roundtrip.py from the loaded reflection record; do not edit.
  Compiler: {version}. No field of the input record appears in this file; they are in roundtrip.json only.

  What it is. `reconstructed` is generated from the loaded SymPy object by a restricted compiler, with `Abs` translated on its
  Python-side meaning (a conditional), not as Lean's absolute value. It is a CHECK on the reflection, never an input to a
  proof, and nothing imports this file (except the driver's second process, which reads axioms from the compiled module).

  The imported side is by reference, not retyped. Choice: `type_of%`, not a metaprogram. `imported x` is defined as
  `type_of% (Real.sqrt_sq_eq_abs x)`: Lean elaborates the constant applied to `x` and takes its type, which is the constant's
  own forall body instantiated with `x`. `imported_resolves` then checks by `rfl` that `forall x, imported x` IS
  `type_of% Real.sqrt_sq_eq_abs`, so a retyped statement fails to elaborate as that type. `type_of%` is core Lean syntax and
  reads nothing else, which is why no custom metaprogram stands between the constant and the statement.

  Trust. Route (a): this file compiled by `lake env lean` in the image. This file has no custom code at all: the axiom
  inventory is a separate driver-generated file, run in a separate process (Axioms.lean). Route (b) replay is U7's.
-/
import Mathlib.Analysis.Real.Sqrt

"""

BODY = """
{imported}

theorem imported_resolves : (∀ x : ℝ, imported x) = (type_of% Real.sqrt_sq_eq_abs) := rfl

theorem roundtrip : ∀ x : ℝ, reconstructed x ↔ imported x := by
  intro x
  unfold reconstructed imported
  by_cases hx : 0 ≤ x
  · simp [hx, abs_of_nonneg hx]
  · simp [hx, abs_of_neg (lt_of_not_ge hx)]

-- The right-hand side is the compiler's own translation of Abs(x), so a wrong Abs mapping fails here.
theorem abs_semantics : ∀ x : ℝ, |x| = {abs_rhs} := by
  intro x
  by_cases hx : 0 ≤ x
  · simp [hx, abs_of_nonneg hx]
  · simp [hx, abs_of_neg (lt_of_not_ge hx)]

-- The broken mapping Abs(x) -> x, refuted at -3 (fixed text: independent of the compiler).
theorem broken_mapping_refuted : ¬ (Real.sqrt ((-3 : ℝ) ^ 2) = (-3 : ℝ)) := by
  rw [Real.sqrt_sq_eq_abs]
  norm_num

theorem broken_mapping_not_general : ¬ ∀ x : ℝ, |x| = x := by
  intro h
  have h3 := h (-3)
  norm_num at h3
"""

AXIOMS_HEAD = """/-
  THROWAWAY SPIKE (S0/WP23-U3). GENERATED by reconstruct/roundtrip.py; contains no text of the input record. Second process:
  it imports the compiled Roundtrip module and prints the axioms of each theorem as {"decl":..., "axioms":[...]}.
  P2 flag: the command below is elaborator code run in-process (read-only: Lean.collectAxioms, logs JSON). The driver reads
  these messages by their structured position only (line and column of the command lines below).
-/
import Roundtrip

open Lean Elab Command in
elab "#axioms_json " id:ident : command => do
  let n ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo id
  let axs ← collectAxioms n
  let names := (axs.map toString).qsort (· < ·)
  logInfo (Json.mkObj [("decl", Json.str (toString n)), ("axioms", Json.arr (names.map Json.str))]).compress

"""


class Refused(Exception):
    """A precondition failed: nothing was compiled. `name` is the reason's stable name."""

    def __init__(self, name: str, detail: str):
        self.name = name
        self.detail = detail
        super().__init__(f"{name}: {detail}")


@dataclass
class LeanOutcome:
    rc: int
    stdout: str
    cause: str | None = (
        None  # set when there is no usable run: timeout, container failed, crash, early exit
    )
    seconds: float = 0.0
    command: str = ""


# ---- preconditions ---------------------------------------------------------------------------------------------------


def check_preconditions(record: dict, sidecar_text: str):
    """Load the record and check the ACE's list; returns the LoadedReflection or raises Refused."""
    sha = record.get("record_sha256") if isinstance(record, dict) else None
    if not (isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha)):
        raise Refused(
            "record-sha256-malformed", "record_sha256 is not 64 lowercase hex digits"
        )
    try:
        loaded = loader.load(record)
    except loader.ReflectionError as err:
        raise Refused("record-not-loadable", f"{type(err).__name__}: {err}") from err
    if record.get("declaration") != DECLARATION:
        raise Refused(
            "declaration-not-sqrt-sq-eq-abs",
            f"the round trip checks against {DECLARATION} only; the record is for {record.get('declaration')!r}",
        )
    if record.get("hypotheses") != []:
        raise Refused(
            "hypotheses-not-empty",
            "the imported statement is compared without hypotheses",
        )
    if record.get("origin") != "pinned Mathlib":
        raise Refused(
            "origin-not-pinned-mathlib", f"origin is {record.get('origin')!r}"
        )
    if record.get("loaded_modules_outside_core_mathlib") != ["Reflect"]:
        raise Refused(
            "outside-modules-not-reflect",
            f"outside core and Mathlib: {record.get('loaded_modules_outside_core_mathlib')!r}",
        )
    lines = sidecar_text.splitlines()
    if len(lines) != record.get("loaded_modules_count"):
        raise Refused(
            "sidecar-count-mismatch",
            f"sidecar has {len(lines)} lines, the record says {record.get('loaded_modules_count')!r}",
        )
    digest = hashlib.sha256("\n".join(sorted(lines)).encode("utf-8")).hexdigest()
    if digest != record.get("loaded_modules_sha256"):
        raise Refused(
            "sidecar-hash-mismatch",
            f"sidecar SHA-256 is {digest}, the record says {record.get('loaded_modules_sha256')!r}",
        )
    if len(loaded.variables) != 1:
        raise Refused(
            "not-a-single-variable-claim",
            f"{len(loaded.variables)} variables: the imported side is instantiated at one",
        )
    if loaded.variables[0].name != "x":
        raise Refused(
            "variable-not-x", "the fixed Lean template binds the variable as x"
        )
    return loaded


# ---- the generated files ---------------------------------------------------------------------------------------------


def build_lean(compiled_def: str, abs_rhs: str) -> str:
    """The round trip's Lean text: fixed template + the compiler's two outputs. No string of the record is an argument: the
    header names only the compiler's own version constant, and the compiler's output is built from validated structure (class,
    args, plain names)."""
    header = HEADER.format(version=compiler.COMPILER_VERSION)
    return (
        header
        + compiled_def
        + "\n"
        + BODY.format(imported=IMPORTED_TEMPLATE, abs_rhs=abs_rhs)
    )


def build_axioms_file(names) -> tuple[str, dict]:
    """The second process's file and {line: name} of its `#axioms_json` commands (1-based): the driver knows them."""
    text = AXIOMS_HEAD
    cmd_lines = {}
    line = text.count("\n") + 1
    for name in names:
        text += f"#axioms_json {name}\n"
        cmd_lines[line] = name
        line += 1
    return text, cmd_lines


def imported_side_check(lean_text: str) -> dict:
    """A TEXT check that the imported side is the reference and not a retyped statement. A text scan is never the guarantee
    (P3): Lean's `imported_resolves` is. This catches the retyped-but-correct statement Lean would also accept."""
    flat = re.sub(r"\s+", " ", lean_text)
    code = re.sub(r"/-.*?-/", "", flat)
    retyped = [lit for lit in RETYPED_LITERALS if lit in code]
    lines = [ln.strip() for ln in lean_text.splitlines()]
    imports_defs = [ln for ln in lines if ln.startswith("def imported")]
    present = imports_defs == [IMPORTED_TEMPLATE]
    return {
        "ok": present and not retyped,
        "template_line_present_exactly_once": present,
        "retyped_literals_found": retyped,
        "note": "text scan, not the guarantee; the guarantee is Lean's `imported_resolves` (rfl against type_of% of the constant)",
    }


# ---- judging: from lean --json messages by position, never from prose -------------------------------------------------


def _theorem_spans(lean_text: str, names) -> dict:
    """name -> (first line, last line) of the theorem (1-based); None when it is not in the file."""
    lines = lean_text.splitlines()
    starts = []
    for i, ln in enumerate(lines, start=1):
        m = re.match(r"theorem\s+([A-Za-z_][A-Za-z0-9_.']*)", ln)
        if m:
            starts.append((i, m.group(1)))
    spans = {}
    for k, (line, name) in enumerate(starts):
        end = starts[k + 1][0] - 1 if k + 1 < len(starts) else len(lines) + 1
        spans[name] = (line, end)
    return {n: spans.get(n) for n in names}


def strip_theorems(lean_text: str, rejected, names) -> str:
    """The file without the lines of the named theorems (their whole range): the input of the salvage stage."""
    spans = _theorem_spans(lean_text, names)
    drop = set()
    for n in rejected:
        if spans.get(n):
            drop |= set(range(spans[n][0], spans[n][1] + 1))
    lines = lean_text.splitlines()
    return "\n".join(ln for i, ln in enumerate(lines, start=1) if i not in drop) + "\n"


def _parse(stdout: str):
    """(messages, number of lines that are not a JSON message object)."""
    msgs, bad = [], 0
    for raw in stdout.splitlines():
        if not raw.strip():
            continue
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        if isinstance(obj, dict) and "severity" in obj:
            msgs.append(obj)
        else:
            bad += 1
    return msgs, bad


def _line(m: dict):
    return (m.get("pos") or {}).get("line", 0)


def compile_verdict(lean_text: str, outcome: LeanOutcome, names) -> dict:
    """Process 1: name -> ("ok" | "rejected" | "none", detail). Axioms play no part here."""
    names = list(names)

    def everyone(state, detail):
        return {n: (state, detail) for n in names}

    if outcome.cause:
        return everyone("none", outcome.cause)
    msgs, bad = _parse(outcome.stdout)
    if bad:
        return everyone("none", "Lean's output was not complete JSON")
    errors = [m for m in msgs if m.get("severity") == "error"]
    if outcome.rc not in (0, 1):
        return everyone("none", f"Lean exited {outcome.rc}")
    if outcome.rc != 0 and not errors:
        return everyone("none", f"Lean exited {outcome.rc} with no error message")
    if outcome.rc == 0 and errors:
        return everyone("none", "Lean exited 0 but reported an error message")
    spans = _theorem_spans(lean_text, names)
    first = min((s[0] for s in spans.values() if s), default=10**9)
    file_level = [m for m in errors if _line(m) < first]
    verdict = {}
    for n in names:
        span = spans[n]
        mine = [m for m in errors if span and span[0] <= _line(m) <= span[1]]
        if file_level or mine:
            m = (file_level or mine)[0]
            verdict[n] = (
                "rejected",
                f"error at line {_line(m)}: {str(m.get('data', ''))[:300]}",
            )
        elif span is None:
            verdict[n] = ("none", "theorem not found in the file")
        else:
            verdict[n] = ("ok", "")
    return verdict


def axioms_verdict(outcome, cmd_lines: dict, names) -> dict:
    """Process 2: name -> ("axioms", [..]) | ("none", cause). Only a message at the position of one of the driver's own
    `#axioms_json` command lines, naming that command's declaration, exactly once, counts. Anything else is forged."""
    names = list(names)

    def everyone(detail):
        return {n: ("none", detail) for n in names}

    if outcome is None:
        return everyone("no compiled module to inventory axioms from")
    if outcome.cause:
        return everyone(outcome.cause)
    msgs, bad = _parse(outcome.stdout)
    if bad:
        return everyone("the axioms process's output was not complete JSON")
    if outcome.rc != 0:
        return everyone(f"the axioms process exited {outcome.rc}")
    found = {}
    for m in msgs:
        if m.get("severity") != "information":
            continue
        try:
            payload = json.loads(str(m.get("data", "")).strip())
        except ValueError:
            continue
        if not (
            isinstance(payload, dict) and ("decl" in payload or "axioms" in payload)
        ):
            continue
        pos = m.get("pos") or {}
        decl = payload.get("decl")
        if (
            cmd_lines.get(pos.get("line")) != decl
            or pos.get("column") != 0
            or not isinstance(payload.get("axioms"), list)
            or decl in found
        ):
            return everyone(FORGED)
        found[decl] = [str(a) for a in payload["axioms"]]
    return {
        n: ("axioms", found[n])
        if n in found
        else ("none", "no axioms JSON for the declaration")
        for n in names
    }


def finalize(
    names, first: dict, second: dict | None, axioms: dict | None
) -> list[dict]:
    """Accepted only if process 1 is clean for the theorem AND process 2 gives axioms inside the allowlist. `second` is the
    salvage stage's compile verdict (None when there was no salvage)."""
    results = []
    for n in names:
        entry = {"name": n, "axioms": None, "detail": ""}
        state, detail = first[n]
        if state == "ok" and second is not None:
            state, detail = second.get(n, ("none", "not in the salvage stage"))
        if state == "rejected":
            entry["result"], entry["detail"] = "rejected", detail
        elif state == "none":
            entry["result"] = f"no result ({detail})"
        else:
            kind, value = (axioms or {}).get(
                n, ("none", "no compiled module to inventory axioms from")
            )
            if kind == "none":
                entry["result"] = f"no result ({value})"
            else:
                entry["axioms"] = value
                extra = sorted(a for a in value if a not in ALLOWED_AXIOMS)
                entry["result"] = (
                    f"rejected (axiom outside the allowlist: {', '.join(extra)})"
                    if extra
                    else "accepted"
                )
        results.append(entry)
    return results


# ---- the container ---------------------------------------------------------------------------------------------------


@contextlib.contextmanager
def _exclusive(limit_s: int = 1800):
    """flock on reconstruct/.build/lock: two runs cannot overlap (same out dir, same Lean)."""
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(LOCK_PATH, os.O_CREAT | os.O_RDWR)
    try:
        waited = 0
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if waited >= limit_s:
                    raise RuntimeError("another round trip still holds the lock")
                time.sleep(5)
                waited += 5
        yield
    finally:
        os.close(fd)


def _wait_for_idle(limit_s: int = 1800) -> None:
    """One Lean process at a time: wait for any glassbox-wp23-* container to end, and for load <= 40."""
    waited = 0
    while True:
        ps = subprocess.run(
            [
                "docker",
                "ps",
                "--filter",
                "name=glassbox-wp23-",
                "--format",
                "{{.Names}}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        busy = ps.stdout.split() if ps.returncode == 0 else []
        load = os.getloadavg()[0]
        if not busy and load <= 40:
            return
        if waited >= limit_s:
            raise RuntimeError(
                f"still busy after {limit_s} s: containers {busy}, load {load:.0f}"
            )
        print(f"waiting: containers {busy}, load {load:.0f}", file=sys.stderr)
        time.sleep(15)
        waited += 15


# ---- the scratch directories: the only thing a container can write, never read back without checks ----------------------


class Unsafe(Exception):
    """A path in a scratch directory is a symlink, not a regular file, or resolves outside the scratch directory."""


def _new_scratch() -> pathlib.Path:
    """A fresh directory for ONE container (mounted as /work/out). The real out/ is never mounted."""
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    d = pathlib.Path(tempfile.mkdtemp(prefix="stage-", dir=LOCK_PATH.parent)).resolve()
    d.chmod(0o755)
    return d


def _safe_path(scratch: pathlib.Path, rel: str):
    """scratch/rel if it is a regular file reached through no symlink and inside scratch; None if absent; Unsafe otherwise."""
    cur = scratch
    st = None
    for part in pathlib.PurePosixPath(rel).parts:
        cur = cur / part
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(st.st_mode):
            raise Unsafe(f"{rel} is a symlink")
    if st is None or not stat.S_ISREG(st.st_mode):
        raise Unsafe(f"{rel} is not a regular file")
    if scratch.resolve() not in cur.resolve().parents:
        raise Unsafe(f"{rel} resolves outside the scratch directory")
    return cur


def _safe_read(scratch: pathlib.Path, rel: str, limit: int = READ_CAP):
    """The bytes of scratch/rel (opened with O_NOFOLLOW), None if absent; Unsafe on a link, a path outside scratch, or a
    file over `limit` bytes (its size is checked before anything is read)."""
    path = _safe_path(scratch, rel)
    if path is None:
        return None
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError as err:
        raise Unsafe(
            f"{rel} could not be opened without following links: {err}"
        ) from err
    with os.fdopen(fd, "rb") as handle:
        size = os.fstat(handle.fileno()).st_size
        if size > limit:
            raise Unsafe(f"{rel} exceeds the {limit} byte read cap ({size} bytes)")
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise Unsafe(f"{rel} exceeds the {limit} byte read cap")
    return data


def _write_file(path: pathlib.Path, data) -> None:
    """Write a regular file: any existing entry (even a symlink) is unlinked first, then created with O_EXCL|O_NOFOLLOW."""
    path.unlink(missing_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data.encode("utf-8") if isinstance(data, str) else data)


def _publish(
    scratch: pathlib.Path, rel: str, dest_dir: pathlib.Path, limit: int = READ_CAP
):
    """Copy one named file from scratch to the real out directory as a regular file, after the checks. Returns None (copied, or
    absent) or the reason it was refused (not copied); the caller records the reasons in roundtrip.json."""
    try:
        data = _safe_read(scratch, rel, limit)
    except Unsafe as err:
        return str(err)
    if data is not None:
        _write_file(dest_dir / pathlib.PurePosixPath(rel).name, data)
    return None


def _clear_dir(path: pathlib.Path) -> None:
    """Remove a directory tree, or a symlink (the link itself, never what it points at), or nothing if absent."""
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def _wait_gone(name: str, limit_s: int = 60) -> bool:
    """After a `docker kill`: True once docker no longer lists the container (running or not), False if it is still there."""
    waited = 0
    while True:
        ps = subprocess.run(
            ["docker", "ps", "-a", "--filter", f"name={name}", "--format", "{{.Names}}"],
            capture_output=True, text=True, check=False,
        )  # fmt: skip
        if ps.returncode == 0 and name not in ps.stdout.split():
            return True
        if waited >= limit_s:
            return False
        time.sleep(2)
        waited += 2


def _container(
    mode: str,
    tag: str,
    scratch: pathlib.Path,
    recon_dir: pathlib.Path,
    timeout_s: int,
) -> LeanOutcome:
    """One container, one Lean process, its own scratch directory mounted as /work/out. mode "compile" or "axioms"."""
    image = os.environ.get("IMAGE", "glassbox-skeleton")
    volume = os.environ.get("CACHE_VOLUME", "glassbox-skeleton-mathlib")
    name = f"glassbox-wp23-roundtrip-{os.getpid()}-{tag}-{mode}"
    n = "1" if mode == "compile" else "2"
    cmd = [
        "docker", "run", "--rm", "--pull", "never", "--name", name, "--network", "none",
        "-e", f"ROUNDTRIP_TIMEOUT={timeout_s}",
        "-v", f"{volume}:/cache:ro", "-v", f"{recon_dir}/inside:/work/reconstruct/inside:ro", "-v", f"{scratch}:/work/out",
        "-w", "/work/out", image, "sh", "/work/reconstruct/inside/roundtrip.sh", mode, "/work/out",
    ]  # fmt: skip
    shown = (
        shlex.join(cmd)
        .replace(str(scratch), "$SCRATCH")
        .replace(str(SPIKE), "$SPIKE_DIR")
    )  # no host paths in the record
    try:
        _wait_for_idle()
        start = time.monotonic()
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s + GRACE_S,
            check=False,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True, check=False)
        gone = _wait_gone(
            name
        )  # nothing in its scratch is read until the container cannot write any more
        return LeanOutcome(
            -1,
            "",
            f"container exceeded {timeout_s + GRACE_S} s and was killed"
            + ("" if gone else f" ({NOT_GONE})"),
            0.0,
            shown,
        )
    except (RuntimeError, OSError) as err:
        return LeanOutcome(-1, "", f"container not run: {err}", 0.0, shown)
    seconds = time.monotonic() - start
    try:
        rc_raw = _safe_read(scratch, f"lean{n}.rc")
        jsonl_raw = _safe_read(scratch, f"lean{n}.jsonl")
    except Unsafe as err:
        return LeanOutcome(
            -1, "", f"unsafe scratch output refused: {err}", seconds, shown
        )
    if proc.returncode != 0 or rc_raw is None:
        why = (proc.stderr or "").strip().splitlines()[-1:] or [""]
        return LeanOutcome(
            proc.returncode,
            "",
            f"container failed (exit {proc.returncode}): {why[0][:200]}",
            seconds,
            shown,
        )
    try:
        rc = int(rc_raw.decode("utf-8", "replace").strip() or "-1")
    except ValueError:
        return LeanOutcome(
            -1, "", "the exit-code file was not a number", seconds, shown
        )
    stdout = jsonl_raw.decode("utf-8", "replace") if jsonl_raw is not None else ""
    cause = None
    if rc == 124:
        cause = f"timeout after {timeout_s} s"
    elif rc not in (0, 1):
        cause = f"Lean exited {rc} (crash or signal)"
    return LeanOutcome(rc, stdout, cause, seconds, shown)  # fmt: skip


def run_stage(out_dir: pathlib.Path, stage: str, text: str, names, timeout_s: int):
    """Process 1 on `text`, then (only if it exited 0 and wrote the module) process 2 on a generated axioms file.
    Each container gets its OWN fresh scratch directory as /work/out; the real `out_dir` is never mounted. Only expected, named
    files are copied from scratch to `out_dir`, as regular files, after the symlink and containment checks.
    Returns (outcome1, outcome2 or None, {line: name} of the axioms commands, versions dict, refused-file reasons)."""
    sdir = out_dir / stage if stage else out_dir
    sdir.mkdir(parents=True, exist_ok=True)
    for stale in STAGE_FILES:
        (sdir / stale).unlink(missing_ok=True)
    shutil.rmtree(sdir / "build", ignore_errors=True)
    _write_file(sdir / "Roundtrip.lean", text)
    tag = stage or "full"
    versions = {"lean": None, "mathlib_rev": None}
    o2, cmd_lines = None, {}
    refused: list[str] = []
    s1 = _new_scratch()
    try:
        _write_file(s1 / "Roundtrip.lean", text)
        o1 = _container("compile", tag, s1, HERE, timeout_s)
        live = NOT_GONE in (
            o1.cause or ""
        )  # a container that may still be writing: nothing is read from its scratch
        for rel in ("lean1.jsonl", "lean1.rc", "lean1.stderr", "versions.txt"):
            why = NOT_GONE if live else _publish(s1, rel, sdir)
            if why:
                refused.append(f"{tag}/{rel}: {why}")
        olean = None
        try:  # an unsafe versions.txt only means "no version text" (a version problem, below); it never hides a rejection
            versions = _parse_versions(None if live else _safe_read(s1, "versions.txt"))
        except Unsafe:
            versions = {"lean": None, "mathlib_rev": None}
        try:
            if o1.cause is None and o1.rc == 0:
                olean = _safe_read(s1, "build/Roundtrip.olean")
        except Unsafe as err:
            o1.cause = f"unsafe scratch output refused: {err}"
        if o1.cause is None and o1.rc == 0:
            if olean is None:
                o1.cause = "Lean exited 0 but wrote no compiled module (early exit?)"
            else:
                axioms_text, cmd_lines = build_axioms_file(names)
                _write_file(sdir / "Axioms.lean", axioms_text)
                s2 = _new_scratch()
                try:
                    (s2 / "build").mkdir()
                    _write_file(s2 / "build" / "Roundtrip.olean", olean)
                    _write_file(s2 / "Axioms.lean", axioms_text)
                    o2 = _container("axioms", tag, s2, HERE, timeout_s)
                    for rel in ("lean2.jsonl", "lean2.rc", "lean2.stderr"):
                        why = _publish(s2, rel, sdir)
                        if why:
                            refused.append(f"{tag}/{rel}: {why}")
                finally:
                    shutil.rmtree(s2, ignore_errors=True)
    finally:
        shutil.rmtree(s1, ignore_errors=True)
    return o1, o2, cmd_lines, versions, refused


STAGE_FILES = (
    "Roundtrip.lean",
    "Axioms.lean",
    "lean1.jsonl",
    "lean1.rc",
    "lean1.stderr",
    "lean2.jsonl",
    "lean2.rc",
    "lean2.stderr",
    "versions.txt",
)


def expected_pins() -> dict:
    """The pinned toolchain version and Mathlib revision, read from the spike's own pin files (lean/lean-toolchain and
    lean/lake-manifest.json); nothing is hard-coded here."""
    toolchain = (SPIKE / "lean" / "lean-toolchain").read_text().strip()
    manifest = json.loads((SPIKE / "lean" / "lake-manifest.json").read_text())
    revs = [p["rev"] for p in manifest["packages"] if p["name"] == "mathlib"]
    if not toolchain.count(":v") == 1 or len(revs) != 1:
        raise RuntimeError(
            "the pin files do not name one toolchain and one mathlib revision"
        )
    return {"lean": toolchain.rsplit(":v", 1)[1], "mathlib_rev": revs[0]}


def _pinned_lean_string() -> str | None:
    """The full `lean --version` text the capture recorded for the pin (lean/captures/source-pin.txt), if it is there."""
    path = SPIKE / "lean" / "captures" / "source-pin.txt"
    if path.is_file():
        for line in path.read_text().splitlines():
            if line.startswith("lean_toolchain: "):
                return line[len("lean_toolchain: ") :].strip()
    return None


def check_versions(versions: dict, pins: dict) -> str | None:
    """None if the version text a container wrote is the pinned one; else a description that does not repeat the text."""
    lean, rev = versions.get("lean"), versions.get("mathlib_rev")
    if not isinstance(lean, str) or not isinstance(rev, str):
        return "no version text was published"
    shape = rf"Lean \(version {re.escape(pins['lean'])}, [A-Za-z0-9_.\\-]+, commit [0-9a-f]{{40}}, Release\)"
    if not re.fullmatch(shape, lean):
        return "the Lean version text is not the pinned toolchain"
    full = _pinned_lean_string()
    if full is not None and lean != full:
        return "the Lean version text differs from the recorded pin"
    if rev != pins["mathlib_rev"]:
        return "the Mathlib revision is not the pinned one"
    return None


def apply_version_problem(results, problem):
    """A version problem turns accepted theorems into no result, but never touches a rejection: what Lean rejected stays rejected."""
    if not problem:
        return results
    out = []
    for r in results:
        if r["result"] == "accepted":
            r = {
                **r,
                "result": f"no result (version mismatch: {problem})",
                "axioms": None,
            }
        out.append(r)
    return out


def _parse_versions(raw) -> dict:
    versions = {"lean": None, "mathlib_rev": None}
    for line in (raw or b"").decode("utf-8", "replace").splitlines():
        if line.startswith("lean: "):
            versions["lean"] = line[6:]
        if line.startswith("mathlib: "):
            versions["mathlib_rev"] = line[9:]
    return versions


# ---- the run ---------------------------------------------------------------------------------------------------------


def _abs_of(symbol):
    from sympy import Abs

    return Abs(symbol, evaluate=False)


def verdict_of(results, side_ok: bool) -> str:
    """pass / fail / no result, from the per-theorem results (rejections come from the first compile) and the reference check."""
    if all(r["result"] == "accepted" for r in results) and side_ok:
        return "pass"
    if any(r["result"].startswith("rejected") for r in results) or not side_ok:
        return "fail"
    return "no result"


def overall_label(verdict: str, planted: bool) -> str:
    """A planted file (--lean-file) is not generated from a record, so it is never a verdict."""
    return "planted (not a verdict)" if planted else verdict


def exit_code(verdict: str, planted: bool) -> int:
    """0 only for a generated file with every theorem accepted; a planted file that would have passed exits 6."""
    if verdict == "pass":
        return 6 if planted else 0
    return 5 if verdict == "no result" else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--record", default=str(SPIKE / "reflect" / "out" / "reflection.json")
    )
    ap.add_argument(
        "--sidecar",
        default=None,
        help="default: the record's path with .json replaced by .modules.txt",
    )
    ap.add_argument("--out-dir", default=str(HERE / "out"))
    ap.add_argument(
        "--lean-file",
        default=None,
        help="judge this existing file instead of generating one (for planted files)",
    )
    ap.add_argument(
        "--timeout", type=int, default=int(os.environ.get("ROUNDTRIP_TIMEOUT", "900"))
    )
    args = ap.parse_args(argv)  # fmt: skip

    record_path = pathlib.Path(args.record)
    sidecar_path = (
        pathlib.Path(args.sidecar)
        if args.sidecar
        else record_path.with_suffix("").with_suffix(".modules.txt")
    )
    out_dir = pathlib.Path(args.out_dir).resolve()
    try:
        record = json.loads(record_path.read_text())
        loaded = check_preconditions(record, sidecar_path.read_text())
    except Refused as err:
        print(f"refused: {err.name}: {err.detail}", file=sys.stderr)
        return 3
    except (OSError, ValueError) as err:
        print(f"refused: record-unreadable: {err}", file=sys.stderr)
        return 3

    if args.lean_file:
        lean_text = pathlib.Path(args.lean_file).read_text()
        statement = "(planted file, not generated)"
    else:
        compiled = compiler.compile_definition(loaded.relation, loaded.variables)
        # the operator check's right-hand side is the compiler's own translation of Abs(x)
        abs_rhs = compiler.compile_expression(
            _abs_of(loaded.variables[0]), loaded.variables
        )
        for piece in (compiled, abs_rhs):
            if isinstance(piece, compiler.Unsupported):
                print(f"unsupported: {piece}", file=sys.stderr)
                return 4
        lean_text = build_lean(compiled.text, abs_rhs)
        statement = compiled.text

    names = list(THEOREMS)
    try:
        lock = _exclusive()
        lock.__enter__()
    except RuntimeError as err:
        print(f"no result: {err}", file=sys.stderr)
        return 5
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        _clear_dir(
            out_dir / "salvage"
        )  # a leftover from an earlier run is never mistaken for this run's
        o1, o2, cmd_lines, versions, refused = run_stage(
            out_dir, "", lean_text, names, args.timeout
        )
        v1 = compile_verdict(lean_text, o1, names)
        stage, used1, used2, second = "full", o1, o2, None
        axv = axioms_verdict(o2, cmd_lines, names) if o2 is not None else None
        rejected = [n for n in names if v1[n][0] == "rejected"]
        clean = [n for n in names if v1[n][0] == "ok"]
        if rejected and clean and o2 is None and o1.rc == 1:
            # no module was written because of the rejected theorems: compile the rest again and inventory that
            salvage = strip_theorems(lean_text, rejected, names)
            so1, so2, scmd, _, srefused = run_stage(
                out_dir, "salvage", salvage, clean, args.timeout
            )
            refused += srefused
            second = compile_verdict(salvage, so1, clean)
            axv = axioms_verdict(so2, scmd, clean) if so2 is not None else None
            stage, used1, used2 = "salvage", so1, so2
            if so2 is None and so1.cause:
                second = {n: ("none", so1.cause) for n in clean}
        results = finalize(names, v1, second, axv)
        try:
            version_problem = check_versions(versions, expected_pins())
        except (OSError, ValueError, KeyError, RuntimeError) as err:
            version_problem = f"the pin files could not be read ({type(err).__name__})"
        results = apply_version_problem(results, version_problem)
        if version_problem:
            versions = {
                "lean": None,
                "mathlib_rev": None,
            }  # the unchecked text is not recorded
    finally:
        lock.__exit__(None, None, None)

    side = imported_side_check(lean_text)
    theorems = [
        {
            "name": r["name"], "route": "a", "result": r["result"], "axioms": r["axioms"], "detail": r["detail"],
            "stage": "full" if v1[r["name"]][0] == "rejected" else stage,
            "exit_code": (o1 if v1[r["name"]][0] == "rejected" else used1).rc,
            "axioms_exit_code": None if used2 is None or v1[r["name"]][0] == "rejected" else used2.rc,
            "command": (o1 if v1[r["name"]][0] == "rejected" else used1).command,
            "axioms_command": None if used2 is None or v1[r["name"]][0] == "rejected" else used2.command,
            "seconds": round((o1 if v1[r["name"]][0] == "rejected" else used1).seconds, 1),
            "axioms_seconds": None if used2 is None or v1[r["name"]][0] == "rejected" else round(used2.seconds, 1),
        }
        for r in results
    ]  # fmt: skip
    planted = bool(args.lean_file)
    verdict = verdict_of(theorems, side["ok"])
    overall = overall_label(verdict, planted)
    doc = {
        "record_type": "glassbox.roundtrip",
        "compiler_version": compiler.COMPILER_VERSION,
        "input": {
            "reflection_id": record["reflection_id"],
            "record_sha256": record["record_sha256"],
            "declaration": record.get("declaration"),
            "loaded_modules_sha256": record.get("loaded_modules_sha256"),
        },
        "generated_statement": statement,
        "generated_file_sha256": hashlib.sha256(lean_text.encode("utf-8")).hexdigest(),
        "lean_version": versions["lean"],
        "mathlib_rev": versions["mathlib_rev"],
        "version_problem": version_problem,
        "refused_files": refused,
        "allowed_axioms": list(ALLOWED_AXIOMS),
        "imported_side_check": side,
        "theorems": theorems,
        "overall": overall,
        "caveat": CAVEAT,
    }  # fmt: skip
    _write_file(
        out_dir / "roundtrip.json",
        json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
    )
    for t in theorems:
        print(f"{t['result']:<40} {t['name']}  axioms={t['axioms']}")
    print(
        f"overall: {overall}  (imported side check: {'ok' if side['ok'] else 'FAILED'})"
    )
    return exit_code(verdict, planted)


if __name__ == "__main__":
    sys.exit(main())
