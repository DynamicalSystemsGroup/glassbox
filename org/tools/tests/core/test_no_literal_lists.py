"""S0/WP2c R9: the library holds no literal list of two or more state, event or trigger names.

The names are read from org/lifecycle.yaml and org/signals.yaml, never written here. A rule that needs them reads the
data, so changing the data changes the rule (S0/WP2a-R3).
"""

import ast
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
LIB = ROOT / "org" / "tools" / "recordslib"


def data_names(root=ROOT):
    """States, events and alarm/thrash/watchdog trigger ids taken from the two data files."""
    life = yaml.safe_load((root / "org/lifecycle.yaml").read_text())
    sig = yaml.safe_load((root / "org/signals.yaml").read_text())
    names = set()
    for kind in ("work_package", "unit"):
        for state, body in life[kind].items():
            names.add(state)
            names.add(body["event"])
    names |= set(life["other_events"])
    names |= {a["id"] for a in sig["alarms"]}
    names |= {s["id"] for s in sig["thrash_signals"]["signals"]}
    names |= {c["id"] for c in sig["watchdog"]["checks"]}
    return names


def literal_lists(source):
    """Yield (line, strings) for every list, tuple, set or dict-key literal made of string constants."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.List | ast.Tuple | ast.Set):
            elts = node.elts
        elif isinstance(node, ast.Dict):
            elts = [k for k in node.keys if k is not None]
        else:
            continue
        strings = [
            e.value
            for e in elts
            if isinstance(e, ast.Constant) and isinstance(e.value, str)
        ]
        yield node.lineno, strings


def offenders(lib, names):
    out = []
    for path in sorted(lib.rglob("*.py")):
        for line, strings in literal_lists(path.read_text()):
            hit = sorted(set(strings) & names)
            if len(hit) >= 2:
                out.append(f"{path.relative_to(lib.parent)}:{line}: {hit}")
    return out


def test_names_are_read_from_the_data():
    names = data_names()
    assert {"in execution", "dev-red", "contested-file"} <= names
    assert len(names) > 20


def test_library_has_no_literal_list_of_data_names():
    assert offenders(LIB, data_names()) == []


def test_a_planted_literal_list_is_found(tmp_path):
    lib = tmp_path / "recordslib"
    (lib / "rules").mkdir(parents=True)
    (lib / "rules" / "x.py").write_text(
        "GOOD = ['accepted', 'dropped']\nOK = ['accepted', 'nonsense']\n"
        "D = {'dev-red': 1, 'spend': 2}\n"
    )
    found = offenders(lib, data_names())
    assert len(found) == 2
    assert "x.py:1" in found[0] and "x.py:3" in found[1]
