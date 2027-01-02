"""THROWAWAY SPIKE (S0/WP23-U4): `run.sh explore`. Regenerates explore/out/ from the loaded, guarded reflection record.

Host code only, no container: the outputs are trusted, so nothing that runs artefact code writes them. Each output goes
through safeio (symlinks, directories and hard links at an output name are refused). After writing, the outputs are
validated against the current record and pin, and the exit is non-zero on any problem.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
from fractions import Fraction

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (_SPIKE, _SPIKE.joinpath("reflect")):  # (no `/` operator in the verdict modules: the AST scan forbids true division)
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from explore import figures, independent, provenance, rows as rows_mod, safeio  # noqa: E402

DEFAULT_OUT = _SPIKE.joinpath("explore", "out")
DEFAULT_RECORD = _SPIKE.joinpath("reflect", "out", "reflection.json")
DEFAULT_PIN = _SPIKE.joinpath("lean", "captures", "source-pin.txt")

CONNECTING_LINES = "the connecting lines between the 33 exact points are a visual aid only; they show no value between the points"
IDENTITY_DIAGONAL = "the identity diagonal y = x is the user's expected cancellation, drawn to compare the V against x"
DRAWING = "floats are used for drawing only; every count and verdict is exact rational or boolean arithmetic"


def _dump(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_documents(record_path, pin_path) -> dict[str, bytes]:
    """Every output file's bytes, from the current record and pin (also what the validator regenerates)."""
    loaded, meta = provenance.load_reflection(record_path)
    pin = provenance.read_pin(pin_path)
    prov = provenance.make_provenance(loaded, meta, pin)
    links = provenance.make_links(record_path, pin_path)
    rows = rows_mod.build_rows(loaded, prov, links)
    # the independent integer recomputation must equal the reflected rows, or nothing is written
    for row, ind in zip(rows, independent.recompute(), strict=True):
        got = tuple(Fraction(int(row[k].p), int(row[k].q)) for k in ("input", "lhs", "gap"))
        if got != (ind["input"], ind["root"], ind["gap"]):
            raise provenance.ProvenanceError(f"{row['sample_id']}: the reflected row differs from the integer recomputation")
    bins = rows_mod.gap_bins(rows)
    doc = {
        "schema": "s0-wp23-explore-rows-1",
        "provenance": prov,
        "links": links,
        "population": prov["sample_population"],
        "counts": rows_mod.summarise(rows),
        "evidence_note": rows_mod.EVIDENCE_NOTE,
        "rows": [rows_mod.row_to_json(r) for r in rows],
    }
    files = {"rows.json": _dump(doc)}
    figs = {
        "curve": figures.curve_svg(rows, prov).encode("utf-8"),
        "gap-histogram": figures.histogram_svg(bins, prov).encode("utf-8"),
    }
    for name, svg in figs.items():
        files[f"{name}.svg"] = svg
    common = {"provenance": prov, "links": links, "evidence_note": rows_mod.EVIDENCE_NOTE, "drawing": figures_drawing_note()}
    files["curve.json"] = _dump(
        {
            **common,
            "schema": "s0-wp23-explore-figure-1",
            "figure": "curve.svg",
            "svg_sha256": _sha(figs["curve"]),
            "points": len(rows),
            "connecting_lines": CONNECTING_LINES,
            "identity_diagonal": IDENTITY_DIAGONAL,
        }
    )
    files["gap-histogram.json"] = _dump(
        {
            **common,
            "schema": "s0-wp23-explore-figure-1",
            "figure": "gap-histogram.svg",
            "svg_sha256": _sha(figs["gap-histogram"]),
            "caption": figures.COVERAGE_LABEL,
            "bins": bins,
        }
    )
    return files


def figures_drawing_note() -> str:
    return DRAWING


def generate(out_dir, record_path=DEFAULT_RECORD, pin_path=DEFAULT_PIN) -> dict[str, bytes]:
    files = build_documents(record_path, pin_path)
    safeio.ensure_dir(out_dir)
    for name, data in files.items():
        safeio.write_file(out_dir, name, data)
    problems = provenance.validate_outputs(out_dir, record_path, pin_path)
    if problems:
        raise provenance.ProvenanceError("; ".join(problems))
    return files


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="regenerate explore/out/ from the guarded reflection record")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT))
    parser.add_argument("--record", default=str(DEFAULT_RECORD))
    parser.add_argument("--pin", default=str(DEFAULT_PIN))
    args = parser.parse_args(argv)
    try:
        files = generate(args.out_dir, args.record, args.pin)
    except (safeio.UnsafeWrite, provenance.ProvenanceError, rows_mod.ExactnessError) as err:
        print(f"explore: FAILED: {type(err).__name__}: {err}", file=sys.stderr)
        return 1
    except Exception as err:  # the loader's named errors: the record was refused
        print(f"explore: FAILED: {type(err).__name__}: {err}", file=sys.stderr)
        return 1
    doc = json.loads(files["rows.json"])
    counts = doc["counts"]
    print(f"explore: wrote {len(files)} files to {args.out_dir}")
    for name in sorted(files):
        print(f"  {name}  sha256 {_sha(files[name])}")
    print(f"explore: population: {doc['population']}")
    print("explore: counts: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    minus3 = [r for r in doc["rows"] if r["input"] == "-3"][0]
    print(f"explore: x = -3 -> left {minus3['lhs']}, right {minus3['rhs']}, gap {minus3['gap']}")
    print("explore: validated against the current record and pin; sample agreement is evidence about a grid, never a proof")
    return 0


if __name__ == "__main__":
    sys.exit(main())
