"""THROWAWAY SPIKE (S0/WP23-U10): builds a temporary root for one Lean-backed plant of the corrected-claim check. Test support only.
Usage: make_corrected_plants.py KIND ROOT    (KIND: good | drop-hypothesis | flip-relation)
It copies the files `corrected.py --root ROOT` and the statuses read into ROOT (the real tree is never written) and, for a plant, changes
reflect/out/cancellation.json and RESEALS it with the loader's own hash, so the record loads. It never touches the real files.
"""

import json
import pathlib
import shutil
import sys

SPIKE = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SPIKE / "reflect"))
import loader

COPY = (
    "reflect/out/cancellation.json", "reflect/out/magnitude.json", "reflect/out/reflection.json",
    "lean/SignLoss/Claims.lean", "lean/SignLoss/Refutation.lean", "lean/captures/results.json", "lean/captures/source-pin.txt",
    "lean/lean-toolchain", "lean/lake-manifest.json", "audit/report.json", "audit/comparator.json", "reconstruct/out/Roundtrip.lean",
    "reconstruct/out/roundtrip.json", "lean/inside/statements.sh", "explore/out/rows.json", "intent/designated_user.json",
)  # fmt: skip


def plant(record: dict, kind: str) -> dict:
    if kind == "drop-hypothesis":
        record["hypotheses"] = []  # finding F2
    elif kind == "flip-relation":
        record["relation"]["args"][1] = {"op": "neg", "args": [{"op": "var", "name": "x"}]}  # sqrt(x**2) = -x
    elif kind != "good":
        raise SystemExit(f"unknown plant {kind}")
    return loader.seal(record)


def main(kind: str, root: str) -> None:
    root = pathlib.Path(root)
    for rel in COPY:
        dest = root / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SPIKE / rel, dest)
    (root / "reconstruct" / "out").mkdir(parents=True, exist_ok=True)
    path = root / "reflect/out/cancellation.json"
    path.write_text(json.dumps(plant(json.loads(path.read_text()), kind)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
