"""THROWAWAY SPIKE (S0/WP23-U10): binds the corrected claim's record to its declaration by a Lean check, and writes the binding record.

`run.sh corrected` (finding F2): compile `reflect/out/cancellation.json` with the restricted compiler (`corrected_lean.generate`),
have Lean check, in two processes and by route (a), that the generated statement is the type of `cancellation` (`corrected_lean.py`
says how), and write `reconstruct/out/corrected.json`: the record's hashes, its claim id and version, the declaration, the generated
Lean text's hash, Lean's result, the exit codes, the tool version and the image digest. `intent/status.py` reads that record, and
only a fresh, accepted one lets the corrected claim read "established" (`status.corrected_formal`).

Isolation (the ACE's rule): no container that runs artefact code writes or mounts writably anything trusted. Each container gets a
fresh scratch directory as its only writable mount (under reconstruct/.build, inside the home directory so Docker under Colima sees it;
removed in `finally`). The host reads only named regular files from it (no symlink, no hard link, no path outside it, size capped) and
writes every trusted output through `explore.safeio`, which refuses a symlink, a hard link, a directory or a symlinked output
directory at an output name and leaves what it points at untouched. The binding record is written by the host alone, last.

Exit codes: 0 accepted; 1 rejected; 3 refused by a precondition (named); 4 unsupported node (no Lean text); 5 no result (cause);
7 a trusted output name was refused as unsafe (nothing was written through it).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shlex
import shutil
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
SPIKE = pathlib.Path(os.environ.get("SPIKE_DIR") or HERE.parent).resolve()
for _p in (HERE, SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import corrected_lean as cl  # noqa: E402
import roundtrip as rt  # noqa: E402
from explore import safeio  # noqa: E402
from intent import choices, status as status_mod  # noqa: E402  (the claim id and version the page shows come from the same code)

GRACE_S = rt.GRACE_S
LOAD_LIMIT = float(os.environ.get("CORRECTED_LOAD_LIMIT", "25"))
OUT_FILES = ("Corrected.lean", "Corrected.Axioms.lean", "corrected.lean1.jsonl", "corrected.lean2.jsonl", "corrected.json")
IMAGE_UNKNOWN = "unknown"


class Unsafe(Exception):
    """A trusted output name was refused (safeio); carries the reason."""


# ---- waiting, the image -------------------------------------------------------------------------------------------------


def _wait_for_idle(limit_s: int = 1800) -> None:
    """One Lean-heavy process at a time: wait while any glassbox-wp23-* container runs, and while the 1-minute load is above the limit."""
    waited = 0
    while True:
        ps = subprocess.run(
            ["docker", "ps", "--filter", "name=glassbox-wp23-", "--format", "{{.Names}}"], capture_output=True, text=True, check=False
        )  # fmt: skip
        busy = ps.stdout.split() if ps.returncode == 0 else []
        load = os.getloadavg()[0]
        if not busy and load <= LOAD_LIMIT:
            return
        if waited >= limit_s:
            raise RuntimeError(f"still busy after {limit_s} s: containers {busy}, load {load:.0f}")
        print(f"waiting: containers {busy}, load {load:.0f}", file=sys.stderr)
        time.sleep(15)
        waited += 15


def image_digest() -> str:
    image = os.environ.get("IMAGE", "glassbox-skeleton")
    ps = subprocess.run(["docker", "image", "inspect", "-f", "{{.Id}}", image], capture_output=True, text=True, check=False)
    out = ps.stdout.strip()
    return out if ps.returncode == 0 and out.startswith("sha256:") else IMAGE_UNKNOWN


# ---- the container ------------------------------------------------------------------------------------------------------


def _container(mode: str, scratch: pathlib.Path, timeout_s: int) -> rt.LeanOutcome:
    """One container, one Lean process, its own scratch mounted as /work/out. mode `compile` or `axioms`."""
    image = os.environ.get("IMAGE", "glassbox-skeleton")
    volume = os.environ.get("CACHE_VOLUME", "glassbox-skeleton-mathlib")
    name = f"glassbox-wp23-corrected-{os.getpid()}-{mode}"
    n = "1" if mode == "compile" else "2"
    cmd = [
        "docker", "run", "--rm", "--pull", "never", "--name", name, "--network", "none",
        "-e", f"CORRECTED_TIMEOUT={timeout_s}",
        "-v", f"{volume}:/cache:ro", "-v", f"{HERE}/inside:/work/reconstruct/inside:ro", "-v", f"{scratch}:/work/out",
        "-w", "/work/out", image, "sh", "/work/reconstruct/inside/corrected.sh", mode, "/work/out",
    ]  # fmt: skip
    shown = shlex.join(cmd).replace(str(scratch), "$SCRATCH").replace(str(HERE), "$SPIKE_DIR/reconstruct").replace(str(SPIKE), "$SPIKE_DIR")
    try:
        _wait_for_idle()
        start = time.monotonic()
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s + GRACE_S, check=False)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True, check=False)
        gone = rt._wait_gone(name)
        return rt.LeanOutcome(-1, "", f"container exceeded {timeout_s + GRACE_S} s and was killed" + ("" if gone else f" ({rt.NOT_GONE})"), 0.0, shown)
    except (RuntimeError, OSError) as err:
        return rt.LeanOutcome(-1, "", f"container not run: {err}", 0.0, shown)
    seconds = time.monotonic() - start
    try:
        if mode == "compile":
            claims_rc = rt._safe_read(scratch, "claims.rc")
            if proc.returncode != 0 or claims_rc is None:
                raise _Failed(f"container failed (exit {proc.returncode})", proc.returncode)
            try:
                crc = int(claims_rc.decode("utf-8", "replace").strip() or "-1")
            except ValueError:
                return rt.LeanOutcome(-1, "", "the claims exit-code file was not a number", seconds, shown)
            if crc != 0:
                return rt.LeanOutcome(crc, "", f"the claim file lean/SignLoss/Claims.lean did not compile (Lean exited {crc})", seconds, shown)
        rc_raw = rt._safe_read(scratch, f"lean{n}.rc")
        jsonl_raw = rt._safe_read(scratch, f"lean{n}.jsonl")
    except rt.Unsafe as err:
        return rt.LeanOutcome(-1, "", f"unsafe scratch output refused: {err}", seconds, shown)
    except _Failed as err:
        why = (proc.stderr or "").strip().splitlines()[-1:] or [""]
        return rt.LeanOutcome(err.code, "", f"{err} : {why[0][:200]}", seconds, shown)
    if proc.returncode != 0 or rc_raw is None:
        why = (proc.stderr or "").strip().splitlines()[-1:] or [""]
        return rt.LeanOutcome(proc.returncode, "", f"container failed (exit {proc.returncode}): {why[0][:200]}", seconds, shown)
    try:
        rc = int(rc_raw.decode("utf-8", "replace").strip() or "-1")
    except ValueError:
        return rt.LeanOutcome(-1, "", "the exit-code file was not a number", seconds, shown)
    stdout = jsonl_raw.decode("utf-8", "replace") if jsonl_raw is not None else ""
    cause = None
    if rc == 124:
        cause = f"timeout after {timeout_s} s"
    elif rc not in (0, 1):
        cause = f"Lean exited {rc} (crash or signal)"
    return rt.LeanOutcome(rc, stdout, cause, seconds, shown)


class _Failed(Exception):
    def __init__(self, text, code):
        super().__init__(text)
        self.code = code


def run_check(lean_text: str, claims_bytes: bytes, names, timeout_s: int):
    """Process 1 on the generated file (with the claim file compiled first), then, only if it exited 0 and wrote both modules, process 2.
    Returns (outcome1, outcome2 or None, {line: name}, axioms text, versions dict, refused reasons)."""
    versions = {"lean": None, "mathlib_rev": None}
    o2, cmd_lines, axioms_text = None, {}, ""
    refused: list[str] = []
    s1 = rt._new_scratch()
    try:
        (s1 / "SignLoss").mkdir()
        rt._write_file(s1 / "SignLoss" / "Claims.lean", claims_bytes)
        rt._write_file(s1 / "Corrected.lean", lean_text)
        o1 = _container("compile", s1, timeout_s)
        live = rt.NOT_GONE in (o1.cause or "")
        try:
            versions = rt._parse_versions(None if live else rt._safe_read(s1, "versions.txt"))
        except rt.Unsafe:
            versions = {"lean": None, "mathlib_rev": None}
        claims_olean = corrected_olean = None
        try:
            if o1.cause is None and o1.rc == 0:
                claims_olean = rt._safe_read(s1, "build/SignLoss/Claims.olean")
                corrected_olean = rt._safe_read(s1, "build/Corrected.olean")
        except rt.Unsafe as err:
            o1.cause = f"unsafe scratch output refused: {err}"
        if o1.cause is None and o1.rc == 0:
            if claims_olean is None or corrected_olean is None:
                o1.cause = "Lean exited 0 but wrote no compiled module (early exit?)"
            else:
                axioms_text, cmd_lines = cl.build_axioms_file(names)
                s2 = rt._new_scratch()
                try:
                    (s2 / "build" / "SignLoss").mkdir(parents=True)
                    rt._write_file(s2 / "build" / "SignLoss" / "Claims.olean", claims_olean)
                    rt._write_file(s2 / "build" / "Corrected.olean", corrected_olean)
                    rt._write_file(s2 / "Axioms.lean", axioms_text)
                    o2 = _container("axioms", s2, timeout_s)
                finally:
                    shutil.rmtree(s2, ignore_errors=True)
    finally:
        shutil.rmtree(s1, ignore_errors=True)
    return o1, o2, cmd_lines, axioms_text, versions, refused


# ---- the judgement and the record ---------------------------------------------------------------------------------------


def judge(lean_text: str, o1, o2, cmd_lines, names, versions, pins_problem) -> list[dict]:
    """Per-theorem results, with the round trip's own rules (rt.compile_verdict / axioms_verdict / finalize): accepted only if process 1
    is clean for the theorem AND process 2 gives axioms inside the allowlist; a version problem turns accepted into no result."""
    v1 = rt.compile_verdict(lean_text, o1, names)
    axv = rt.axioms_verdict(o2, cmd_lines, names) if o2 is not None else None
    results = rt.finalize(names, v1, None, axv)
    return rt.apply_version_problem(results, pins_problem), v1


def overall_result(results) -> str:
    """`accepted` only if every theorem is; `rejected` if any is (a rejection is never masked); else `no result (cause)`."""
    if results and all(r["result"] == "accepted" for r in results):
        return "accepted"
    if any(str(r["result"]).startswith("rejected") for r in results):
        return "rejected"
    causes = sorted({str(r["result"]) for r in results if r["result"] != "accepted"})
    return "no result (" + "; ".join(c.removeprefix("no result (").removesuffix(")") for c in causes) + ")"


def exit_code_for(result: str) -> int:
    return 0 if result == "accepted" else 1 if result == "rejected" else 5


def build_binding(*, record, record_file_sha, claim, lean_text, statement, claims_sha, results, v1, o1, o2, versions, version_problem, digest, result) -> dict:
    """The binding record (a dict). Every hash is of what the host read or generated, none of a container's say-so."""
    theorems = []
    for r in results:
        rejected_first = v1[r["name"]][0] == "rejected"
        theorems.append(
            {
                "name": r["name"], "route": "a", "result": r["result"], "axioms": r["axioms"], "detail": r["detail"],
                "exit_code": o1.rc if o1.cause is None else None,
                "axioms_exit_code": None if o2 is None or rejected_first else o2.rc,
            }
        )  # fmt: skip
    return {
        "record_type": cl.RECORD_TYPE,
        "compiler_version": cl.compiler.COMPILER_VERSION,
        "input": {
            "record": cl.RECORD_REL,
            "record_sha256": record["record_sha256"],
            "record_file_sha256": record_file_sha,
            "reflection_id": record["reflection_id"],
            "declaration": record.get("declaration"),
            "claim_id": claim["claim_id"],
            "claim_version": claim["claim_version"],
        },
        "declaration": cl.DECLARATION,
        "claims_source": {"path": cl.CLAIMS_REL, "sha256": claims_sha},
        "generated_statement": statement,
        "generated_file_sha256": cl.sha256_text(lean_text),
        "result": result,
        "exit_code": o1.rc if o1.cause is None else None,
        "axioms_exit_code": None if o2 is None else o2.rc,
        "cause": o1.cause if result.startswith("no result") else None,
        "theorems": theorems,
        "allowed_axioms": list(cl.ALLOWED_AXIOMS),
        "lean_version": versions["lean"],
        "mathlib_rev": versions["mathlib_rev"],
        "version_problem": version_problem,
        "image_digest": digest,
        "command_compile": o1.command,
        "command_axioms": None if o2 is None else o2.command,
        "seconds": round(o1.seconds + (o2.seconds if o2 is not None else 0.0), 1),
        "caveat": cl.CAVEAT,
    }  # fmt: skip


def write_outputs(out_dir, files: dict) -> None:
    """Write each named output through safeio (refuses a symlink, a hard link, a non-regular file and a symlinked directory at the name).
    The binding record, `corrected.json`, is written last so that a refused log leaves no new binding. Raises Unsafe."""
    order = [n for n in OUT_FILES if n in files and n != "corrected.json"] + (["corrected.json"] if "corrected.json" in files else [])
    for name in order:
        data = files[name]
        try:
            safeio.write_file(out_dir, name, data.encode("utf-8") if isinstance(data, str) else data)
        except safeio.UnsafeWrite as err:
            raise Unsafe(f"{name}: {err}") from err


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(SPIKE), help="the tree holding reflect/out/cancellation.json, lean/SignLoss/Claims.lean and reconstruct/out (tests use a copy)")
    ap.add_argument("--timeout", type=int, default=int(os.environ.get("CORRECTED_TIMEOUT", "900")))
    args = ap.parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    out_dir = root / "reconstruct" / "out"
    record_path = root / cl.RECORD_REL
    try:
        record_bytes = record_path.read_bytes()
        record = json.loads(record_bytes)
        lean_text, statement = cl.generate(record)
        claims_bytes = (root / cl.CLAIMS_REL).read_bytes()
        claim = choices.corrected_claim(status_mod.Paths.under(root))
    except cl.Refused as err:
        print(f"refused: {err.name}: {err.detail}", file=sys.stderr)
        return 4 if err.name == "unsupported-node" else 3
    except (OSError, ValueError, choices.ClaimError) as err:
        print(f"refused: record-unreadable: {err}", file=sys.stderr)
        return 3
    record_file_sha = hashlib.sha256(record_bytes).hexdigest()
    claims_sha = hashlib.sha256(claims_bytes).hexdigest()
    names = list(cl.THEOREMS)
    try:
        lock = rt._exclusive()
        lock.__enter__()
    except RuntimeError as err:
        print(f"no result: {err}", file=sys.stderr)
        return 5
    try:
        digest = image_digest()
        o1, o2, cmd_lines, axioms_text, versions, _ = run_check(lean_text, claims_bytes, names, args.timeout)
        try:
            version_problem = rt.check_versions(versions, rt.expected_pins())
        except (OSError, ValueError, KeyError, RuntimeError) as err:
            version_problem = f"the pin files could not be read ({type(err).__name__})"
        results, v1 = judge(lean_text, o1, o2, cmd_lines, names, versions, version_problem)
        if version_problem:
            versions = {"lean": None, "mathlib_rev": None}  # the unchecked text is not recorded
    finally:
        lock.__exit__(None, None, None)
    result = overall_result(results)
    doc = build_binding(
        record=record, record_file_sha=record_file_sha, claim=claim, lean_text=lean_text, statement=statement, claims_sha=claims_sha,
        results=results, v1=v1, o1=o1, o2=o2, versions=versions, version_problem=version_problem, digest=digest, result=result,
    )  # fmt: skip
    files = {
        "Corrected.lean": lean_text,
        "Corrected.Axioms.lean": axioms_text or "-- no second process ran\n",
        "corrected.lean1.jsonl": o1.stdout,
        "corrected.lean2.jsonl": o2.stdout if o2 is not None else "",
        "corrected.json": json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
    }
    try:
        write_outputs(out_dir, files)
    except Unsafe as err:
        print(f"unsafe output refused: {err}", file=sys.stderr)
        return 7
    for r in results:
        print(f"{r['result']:<40} {r['name']}  axioms={r['axioms']}")
    print(f"corrected binding: {result}  (exit code {doc['exit_code']}; record {record['record_sha256'][:12]}; claim {claim['claim_id']} {claim['claim_version']})")
    return exit_code_for(result)


if __name__ == "__main__":
    sys.exit(main())
