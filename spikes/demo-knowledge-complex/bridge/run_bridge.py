"""THROWAWAY SPIKE (S0/WP25-U3): the `bridge` target (R6, R7).

1. emit the three representable complexes (Clean, OpenTriangle, Degenerate) into lean/KC/Data/ from the Turtle;
2. for each, run the agreement check (Lean printed in the container, one process at a time);
3. the cases the emitter does not support (dangling_boundary, mistyped_edge, vacuous_no_complex, vacuous_empty): each must
   give `unsupported`, name the element, write no file, and the same-complex result must be "not established".

Exit 0 only if all of that holds. Writes bridge/out/bridge.json (no times: the same inputs give the same bytes).
"""

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

from bridge import agreement, emit

BRIDGE = Path(__file__).resolve().parent
SPIKE = BRIDGE.parent
CX_OUT = SPIKE / "complex" / "out"
LEAN = SPIKE / "lean"

REPRESENTABLE = [
    ("Clean", "clean", CX_OUT / "clean.ttl"),
    ("OpenTriangle", "open_triangle", CX_OUT / "defects" / "open_triangle.ttl"),
    ("Degenerate", "degenerate", CX_OUT / "defects" / "degenerate.ttl"),
]
# (stem, expected code, expected element)
UNSUPPORTED = [
    ("dangling_boundary", "dangling", "e9"),
    ("mistyped_edge", "vertex_with_boundary", "e5"),
    ("vacuous_no_complex", "no_complex", None),
    ("vacuous_empty", "no_complex", None),
]


def main():
    out_dir = Path(os.environ.get("BRIDGE_OUT", BRIDGE / "out"))
    ok = True
    record = {"unit": "S0/WP25-U3", "emitted": [], "agreement": [], "unsupported": []}
    data_dir = LEAN / "KC" / "Data"
    for name, stem, ttl in REPRESENTABLE:
        r = emit.emit(ttl, name, data_dir)
        if isinstance(r, emit.Unsupported):
            print(f"bridge: {name}: {r.message()}", file=sys.stderr)
            ok = False
            continue
        print(f"bridge: emitted {name}.lean sha256 {r.sha256} from {ttl.name} sha256 {emit.sha256_file(ttl)}")
        record["emitted"].append({"module": name, "file": f"lean/KC/Data/{name}.lean", "sha256": r.sha256, "ttl_sha256": emit.sha256_file(ttl)})
    for name, stem, ttl in REPRESENTABLE:
        res = agreement.run_agreement(name, ttl, agreement.recorded_hash(CX_OUT, stem), LEAN)
        print(f"bridge: same complex, {name}: {res['result']}" + ("" if res["result"] == "agrees" else f" ({'; '.join(res['causes'])})"))
        record["agreement"].append(res)
        ok = ok and res["result"] == "agrees"
    for stem, code, element in UNSUPPORTED:
        ttl = CX_OUT / "defects" / f"{stem}.ttl"
        scratch = Path(tempfile.mkdtemp(prefix=".scratch.unsupported.", dir=BRIDGE))
        try:
            r = emit.emit(ttl, "Bad", scratch)
            wrote = sorted(p.name for p in scratch.iterdir())
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        same = agreement.run_agreement("Bad", ttl, emit.sha256_file(ttl), LEAN)
        row = {
            "case": stem,
            "complex_nodes": emit.count_complex_nodes(ttl),
            "emitter": r.message() if isinstance(r, emit.Unsupported) else "emitted",
            "code": getattr(r, "code", None),
            "element": getattr(r, "element", None),
            "files_written": wrote,
            "same_complex": same["result"],
            "same_complex_causes": same["causes"],
        }
        record["unsupported"].append(row)
        good = isinstance(r, emit.Unsupported) and r.code == code and r.element == element and not wrote and same["result"] == "not established"
        print(f"bridge: {stem}: {row['emitter']}; files written: {wrote or 'none'}; same complex: {same['result']}" + ("" if good else "  <-- UNEXPECTED"))
        ok = ok and good
    record["ok"] = ok
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "bridge.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print("bridge: all checks passed" if ok else "bridge: NOT all checks passed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
