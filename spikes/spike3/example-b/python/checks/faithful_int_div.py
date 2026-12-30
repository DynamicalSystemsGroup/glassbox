"""Faithfulness of the reflection, against Lean's own evaluation (not against the user).

Runs Lean's `#eval` on a grid and compares with reflections.their.int_div, and shows
where Python's `//` would have been wrong.
"""
import json, pathlib, subprocess, tempfile
from reflections.their import int_div

GRID = [(a, b) for a in range(-6, 7) for b in range(-3, 4)]

def lean_table():
    src = "#eval " + "[" + ", ".join(f"(({a}:Int) / ({b}:Int))" for a, b in GRID) + "]\n"
    lean_dir = pathlib.Path(__file__).resolve().parents[2] / "lean"
    with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=False, dir=lean_dir) as t:
        t.write(src); p = t.name
    try:
        out = subprocess.run(["lake", "env", "lean", p], cwd=lean_dir, capture_output=True, text=True, check=True).stdout
    finally:
        pathlib.Path(p).unlink()
    return json.loads(out.strip())

if __name__ == "__main__":
    lean = lean_table()
    mism = [(a, b) for (a, b), v in zip(GRID, lean) if int_div(a, b) != v]
    floor_wrong = [(a, b) for (a, b), v in zip(GRID, lean) if b != 0 and a // b != v]
    print(json.dumps({"grid": len(GRID), "reflection_mismatches": mism,
                      "python_floor_div_would_be_wrong_at": floor_wrong[:6], "count": len(floor_wrong)}))
