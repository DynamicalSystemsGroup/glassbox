"""The trust table (R9) as structured records (S0/WP25-U4).

Each row says what a SHACL "conforms" or a Lean "checked" does or does not establish. SPEC holds the row text and, per
witness, a file, a selector into it and an expectation; `build` reads each witness from the run's own record, so the
result in the table is what the file holds, never a typed-in value. A row holds only if every witness file exists, the
selector finds a value and the expectation matches it. `problems` names each row that does not hold or has no witness.
"""

import hashlib
import json
import re
from pathlib import Path

SHACL = "semweb/out/shacl_record.json"
OWL = "semweb/out/owl_rl.json"
LEAN = "lean/captures/results.json"
BRIDGE = "bridge/out/bridge.json"
HEX64 = "^[0-9a-f]{64}$"


def rec(label, *tail):
    return ["records", {"label": label}, *tail]


def claim(name, *tail):
    return ["claims", {"name": f"KC.Claims.{name}"}, *tail]


def w(file, select, **expect):
    return {"file": file, "select": select, "expect": expect}


def row(id_, column, does, text, *witnesses):
    return {
        "id": id_,
        "column": column,
        "does": does,
        "text": text,
        "witnesses": list(witnesses),
    }


DEGENERATE = [
    w(SHACL, rec("degenerate", "status"), equals="conforms"),
    w(LEAN, claim("degenerate_not_wellFormed", "result"), equals="accepted"),
    w(
        LEAN,
        claim("degenerate_shape_ok_but_boundary_sq_ne_zero", "result"),
        equals="accepted",
    ),
]

SPEC = [
    row(
        "shacl-0-conforms",
        "shacl",
        "establishes",
        "the graph, as given, satisfies each constraint of the named shapes at each node they target",
        w(SHACL, rec("clean", "status"), equals="conforms"),
        w(SHACL, rec("clean", "complex_nodes_targeted"), equals=1),
        w(SHACL, rec("clean", "shapes", "sha256"), matches=HEX64),
    ),
    row(
        "shacl-1-approximation",
        "shacl",
        "does_not",
        "the closed-triangle shape is a SPARQL approximation: a face over three distinct edges on the same two vertices "
        "conforms, while the boundary operator applied twice is not zero and WellFormed is refuted",
        *DEGENERATE,
    ),
    row(
        "shacl-2-untargeted",
        "shacl",
        "does_not",
        "conformance covers only the nodes the shapes target: a graph with no kc:Complex node, or an empty graph, "
        "conforms with the closure constraint never fired",
        w(SHACL, rec("vacuous_no_complex", "status"), equals="conforms"),
        w(SHACL, rec("vacuous_no_complex", "complex_nodes_targeted"), equals=0),
        w(SHACL, rec("vacuous_empty", "status"), equals="conforms"),
        w(SHACL, rec("vacuous_empty", "complex_nodes_targeted"), equals=0),
    ),
    row(
        "shacl-3-owl",
        "shacl",
        "does_not",
        "OWL RL infers and does not report, so it cannot stand in for the shapes: the mistyped edge is inferred over "
        "with no message while SHACL does not conform",
        w(OWL, ["records", "mistyped_edge", "reported_messages"], equals=[]),
        w(SHACL, rec("mistyped_edge", "status"), equals="does not conform"),
    ),
    row(
        "shacl-4-shapes-code",
        "shacl",
        "does_not",
        "a shapes file is code (sh:sparql runs queries) and a weakened one conforms more, so conformance is a statement "
        "about a named shapes hash",
        w(SHACL, rec("open_triangle", "violations", 0, "constraint_component"), contains="SPARQLConstraintComponent"),
        w(SHACL, rec("clean", "shapes", "sha256"), matches=HEX64),
    ),
    row(
        "shacl-5-unoriented",
        "shacl",
        "does_not",
        "the library's complexes are unoriented, so what Lean can claim is mod 2: orientation is a sign the model does "
        "not carry",
        w(LEAN, claim("clean_wellFormed", "says"), contains="mod 2"),
    ),
    row(
        "shacl-6-meaning",
        "shacl",
        "does_not",
        "neither world says the complex means what its domain meant (this is the user's to confirm)",
        w(SHACL, rec("clean", "status"), equals="conforms"),
        w(LEAN, claim("clean_wellFormed", "certifies"), contains="that the complex means what its domain meant"),
    ),
    row(
        "shacl-7-lean-wins",
        "shacl",
        "does_not",
        "on disagreement Lean wins: the degenerate face conforms and Lean's negation of WellFormed is accepted",
        *DEGENERATE,
    ),
    row(
        "lean-0-checked",
        "lean",
        "establishes",
        "on route (a) the file elaborates and the kernel accepted the claim, in that process, with the pin not overridden",
        w(LEAN, ["route"], equals="a"),
        w(LEAN, ["pin_overridden"], equals=False),
        w(LEAN, claim("clean_wellFormed", "result"), equals="accepted"),
    ),
    row(
        "lean-1-p2",
        "lean",
        "does_not",
        "route (a) alone has the P2 hole: a claim file is code, and only independent replay of an export closes it",
        w(LEAN, ["route"], equals="a"),
        w(LEAN, ["caveat"], startswith="P2: a claim file is code"),
    ),
    row(
        "lean-2-instance-only",
        "lean",
        "does_not",
        "the proof is about the generated instance, not the emitter or the library",
        w(LEAN, claim("clean_wellFormed", "certifies"), contains="Not certified: the emitter, the library"),
        w(BRIDGE, ["emitted", {"module": "Clean"}, "file"], equals="lean/KC/Data/Clean.lean"),
    ),
    row(
        "lean-3-comparison",
        "lean",
        "does_not",
        "the agreement check is a comparison, not a proof",
        w(BRIDGE, ["agreement", {"complex": "Clean"}, "certifies"], contains="Not certified: that either world is right, a Lean proof"),
    ),
]  # fmt: skip


def sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def select_text(select) -> str:
    out = ""
    for step in select:
        if isinstance(step, dict):
            ((k, v),) = step.items()
            out += f"[{k}={v}]"
        elif isinstance(step, int):
            out += f"[{step}]"
        else:
            out += ("." if out else "") + step
    return out


def select_value(doc, select):
    """The value at the selector: a key, a list index, or {key: value} picking the list item that has it."""
    cur = doc
    for step in select:
        if isinstance(step, dict):
            ((k, v),) = step.items()
            cur = next(x for x in cur if isinstance(x, dict) and x.get(k) == v)
        else:
            cur = cur[step]
    return cur


def meets(value, expect) -> bool:
    if len(expect) != 1:
        return False
    ((op, arg),) = expect.items()
    if op == "equals":
        return type(value) is type(arg) and value == arg
    if not isinstance(value, str):
        return False
    if op == "contains":
        return arg in value
    if op == "startswith":
        return value.startswith(arg)
    if op == "matches":
        return re.search(arg, value) is not None
    return False


def read_witness(root: Path, spec: dict) -> dict:
    out = {
        "file": spec["file"],
        "select": spec["select"],
        "select_text": select_text(spec["select"]),
        "expect": spec["expect"],
        "state": "ok",
        "sha256": None,
        "value": None,
        "holds": False,
    }
    path = Path(root) / spec["file"]
    if not path.is_file():
        out["state"] = "missing"
        return out
    data = path.read_bytes()
    out["sha256"] = sha256_hex(data)
    try:
        doc = json.loads(data)
    except ValueError:
        out["state"] = "unreadable"
        return out
    try:
        out["value"] = select_value(doc, spec["select"])
    except (KeyError, IndexError, TypeError, StopIteration):
        out["state"] = "unselectable"
        return out
    out["holds"] = meets(out["value"], spec["expect"])
    return out


def build(root, spec=None) -> list:
    """The table as plain data, each witness read from the run's own files under root."""
    rows = []
    for r in SPEC if spec is None else spec:
        ws = [read_witness(root, s) for s in r["witnesses"]]
        rows.append(
            {
                "id": r["id"],
                "column": r["column"],
                "does": r["does"],
                "text": r["text"],
                "witnesses": ws,
                "holds": bool(ws) and all(x["holds"] for x in ws),
            }
        )
    return rows


def problems(rows) -> list:
    out = []
    for r in rows:
        if not r["witnesses"]:
            out.append(f"{r['id']}: no witness")
        for x in r["witnesses"]:
            if x["state"] != "ok":
                out.append(
                    f"{r['id']}: witness {x['file']} {x['select_text']} is {x['state']}"
                )
            elif not x["holds"]:
                out.append(
                    f"{r['id']}: read {x['value']!r} from {x['file']} {x['select_text']}, which does not match"
                )
    return out
