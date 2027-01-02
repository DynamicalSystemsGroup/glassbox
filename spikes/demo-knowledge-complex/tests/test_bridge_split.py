"""No back-flow (S0/WP25-U10, B6, condition 2): projection and reflection are separate modules.

`bridge/emit.py` is the projection (RDF to Lean data); `bridge/leanprint.py` is the reflection (Lean's print, read back).
Neither may import the other, directly or through a third module, so what Lean printed can never reach the emitter's
output. `bridge/agreement.py` (and the driver `run_bridge.py`) may import both. The import graphs are read with `ast`.
A second static test: no Lean claim file imports a generated module except the data modules (`KC.Data.*`); U2b's gate
enforces the claim module's exact imports at run time, this is the static test beside it.

These are static checks over source files. Pure tests: plants are copies under tmp_path, no docker.
"""

import ast
import shutil
from pathlib import Path

import pytest

SPIKE = Path(__file__).resolve().parents[1]
BRIDGE = SPIKE / "bridge"
LEAN = SPIKE / "lean"
PROJECTION = "emit"
REFLECTION = "leanprint"


def sibling_imports(path, siblings):
    """The sibling modules (of `siblings`) that the file at `path` imports: `import bridge.x`, `from bridge import x`,
    `from bridge.x import y`, and relative forms."""
    found = set()
    for n in ast.walk(ast.parse(Path(path).read_text())):
        if isinstance(n, ast.Import):
            for a in n.names:
                parts = a.name.split(".")
                if parts[0] == "bridge" and len(parts) > 1 and parts[1] in siblings:
                    found.add(parts[1])
                elif len(parts) == 1 and parts[0] in siblings:
                    found.add(parts[0])
        elif isinstance(n, ast.ImportFrom):
            mod = (n.module or "").split(".")
            if n.level > 0 or mod[0] == "bridge":
                base = [m for m in mod if m and m != "bridge"]
                if base and base[0] in siblings:
                    found.add(base[0])
                elif not base:
                    found |= {a.name for a in n.names if a.name in siblings}
            elif len(mod) == 1 and mod[0] in siblings:
                found.add(mod[0])
    return found


def back_flow(bridge_dir):
    """Violations: the projection reaching the reflection or the reverse, through any chain of sibling imports."""
    bridge_dir = Path(bridge_dir)
    siblings = {p.stem for p in bridge_dir.glob("*.py")}
    graph = {s: sibling_imports(bridge_dir / f"{s}.py", siblings) for s in siblings}

    def reach(start):
        seen, todo = set(), [start]
        while todo:
            for m in graph.get(todo.pop(), ()):
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        return seen

    out = []
    if REFLECTION in reach(PROJECTION):
        out.append(f"back-flow: {PROJECTION}.py reaches {REFLECTION}.py (via {sorted(reach(PROJECTION))})")
    if PROJECTION in reach(REFLECTION):
        out.append(f"back-flow: {REFLECTION}.py reaches {PROJECTION}.py (via {sorted(reach(REFLECTION))})")
    return out


def _copy_bridge(tmp_path):
    dst = tmp_path / "bridge"
    dst.mkdir()
    for p in BRIDGE.glob("*.py"):
        shutil.copy(p, dst / p.name)
    return dst


def test_the_emitter_and_the_lean_print_reader_do_not_import_each_other():
    assert (BRIDGE / "emit.py").is_file() and (BRIDGE / "leanprint.py").is_file()
    assert back_flow(BRIDGE) == []


def test_the_agreement_check_is_the_module_that_imports_both():
    siblings = {p.stem for p in BRIDGE.glob("*.py")}
    assert sibling_imports(BRIDGE / "agreement.py", siblings) >= {PROJECTION, REFLECTION}


@pytest.mark.parametrize(
    "target,line",
    [
        ("emit.py", "from bridge import leanprint\n"),
        ("emit.py", "import bridge.leanprint\n"),
        ("emit.py", "from bridge.leanprint import PINS\n"),
        ("emit.py", "from . import leanprint\n"),
        ("leanprint.py", "from bridge import emit\n"),
        ("leanprint.py", "from bridge.emit import NS\n"),
        ("emit.py", "from bridge import agreement\n"),  # indirect: agreement imports leanprint
    ],
)
def test_plant_a_back_flow_import_is_caught(tmp_path, target, line):
    d = _copy_bridge(tmp_path)
    assert back_flow(d) == []
    (d / target).write_text((d / target).read_text() + "\n" + line)
    assert back_flow(d), line


# ---- Lean claim files import no generated module except the data modules


def _lean_imports(text):
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("import "):
            out += s.split()[1:]
    return out


def _is_generated(text):
    return text.lstrip().startswith("/- GENERATED")


def claim_import_problems(lean_dir):
    """Problems for every file under KC/ outside KC/Data/ (a claim or definition file): an import of a generated module that
    is not `KC.Data.*`, or of a KC module that is not a file in the tree."""
    lean_dir = Path(lean_dir)
    problems = []
    for f in sorted((lean_dir / "KC").glob("*.lean")):
        for imp in _lean_imports(f.read_text()):
            if imp.startswith("KC.Data."):
                continue
            if imp.split(".")[0] != "KC":
                continue  # Init, Lean, Mathlib: the library, not a generated module
            target = lean_dir / (imp.replace(".", "/") + ".lean")
            if not target.is_file():
                problems.append(f"{f.name} imports {imp}, which is not a file in the tree")
            elif _is_generated(target.read_text()):
                problems.append(f"{f.name} imports the generated module {imp}, which is not a data module")
    return problems


def _copy_lean(tmp_path):
    dst = tmp_path / "lean"
    shutil.copytree(LEAN / "KC", dst / "KC", ignore=shutil.ignore_patterns(".scratch*"))
    return dst


def test_no_claim_file_imports_a_generated_module_except_the_data_modules():
    assert (LEAN / "KC" / "Claims.lean").is_file()
    assert claim_import_problems(LEAN) == []
    # the data modules really are generated, so the rule has something to bite on
    assert all(_is_generated(p.read_text()) for p in (LEAN / "KC" / "Data").glob("*.lean"))


@pytest.mark.parametrize("module", ["KC.Gen", "KC.Generated", "KC.Missing"])
def test_plant_a_claim_importing_another_generated_module_is_caught(tmp_path, module):
    d = _copy_lean(tmp_path)
    assert claim_import_problems(d) == []
    stem = module.split(".")[1]
    if stem != "Missing":
        (d / "KC" / f"{stem}.lean").write_text("/- GENERATED by something -/\nimport KC.Cx\n")
    claims = d / "KC" / "Claims.lean"
    claims.write_text(claims.read_text().replace("import KC.Basic\n", f"import KC.Basic\nimport {module}\n"))
    assert claim_import_problems(d), module


def test_plant_a_generated_module_copied_outside_data_and_imported_is_caught(tmp_path):
    d = _copy_lean(tmp_path)
    shutil.copy(d / "KC" / "Data" / "Clean.lean", d / "KC" / "Clean.lean")
    claims = d / "KC" / "Claims.lean"
    claims.write_text(claims.read_text().replace("import KC.Data.Clean\n", "import KC.Clean\n"))
    assert claim_import_problems(d)
