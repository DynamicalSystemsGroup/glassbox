"""THROWAWAY SPIKE (S0/WP25-U6): `run.sh views` (R11). One self-contained page, views/index.html, generated from the records.

Three worlds side by side: the drawn complex (inline SVG, from the Turtle), the semantic web (RDF triples, the SHACL record,
the SPARQL tables, the OWL RL observation) and Lean (the hand-written definitions, the generated data, the claims, the
axioms, the route, the four statuses). Selecting an element in one world selects it in the other two. Nothing here decides a
status: the four statuses are computed by status/verdict.py from status/out/verdict.json, exactly as `run.sh status` does, and
every word a world gives is read from its own record. Every piece of text that comes from a record goes through `T`
(escape), and record text is shown verbatim inside <q> or <code>; the page's own words qualify every word of another
namespace (Lean theorem, SHACL validation, boundary operator).

No network: inline SVG, CSS and one inline script; no src, href, url() or import. IRIs are shown with their prefixes.
"""

import html
import json
import math
import re
import sys
from pathlib import Path

from rdflib import RDF, RDFS, Graph, Namespace, URIRef
from rdflib.plugins.parsers.notation3 import BadSyntax
from status import verdict

KC = Namespace("https://w3id.org/kc#")
PREFIXES = [
    ("https://example.org/demo#", "demo:"),
    ("https://w3id.org/kc/shape#", "kcs:"),
    ("https://w3id.org/kc#", "kc:"),
    ("http://www.w3.org/1999/02/22-rdf-syntax-ns#", "rdf:"),
    ("http://www.w3.org/2000/01/rdf-schema#", "rdfs:"),
    ("http://www.w3.org/2002/07/owl#", "owl:"),
    ("http://www.w3.org/2001/XMLSchema#", "xsd:"),
    ("http://www.w3.org/ns/shacl#", "sh:"),
]
LABEL = {
    "formal": "formal claim checked (Lean, route a)",
    "replay": "export replay (Lean, route b)",
    "shape": "shape conformance (SHACL)",
    "same": "same complex (comparison)",
}
OPERATOR = {"boundary": "boundary operator", "coboundary": "coboundary operator"}
NAT = re.compile(r"^([A-Za-z_]*)(\d*)$")


# ------------------------------------------------------------------------------------------------------ text helpers


def short(s) -> str:
    s = str(s)
    for full, pre in PREFIXES:
        s = s.replace(full, pre)
    return re.sub(r"https?://", "", s)


def T(x) -> str:
    """The one way record text reaches the page: prefix the IRIs, then escape markup and quotes."""
    return html.escape(short(x), quote=True)


def code(x) -> str:
    return f"<code>{T(x)}</code>"


def rec(x) -> str:
    """Record text, verbatim, in a quotation (the vocabulary check applies to the page's own words, not to these)."""
    return f'<q class="rec">{T(x)}</q>'


def st(word, kind, four=False) -> str:
    extra = ' data-four="1"' if four else ""
    return f'<span class="status" data-status="{T(kind)}"{extra}>{T(word)}</span>'


def local(x) -> str:
    return str(x).rsplit("#", 1)[-1]


def nat(n: str):
    m = NAT.match(n)
    return (m.group(1), int(m.group(2) or 0)) if m else (n, 0)


def key_id(world: str, cx: str, name: str) -> str:
    return f"{world}-{cx}-{name}"


def camel(cx: str) -> str:
    return "".join(p.capitalize() for p in cx.split("_"))


# ------------------------------------------------------------------------------------------------------------ records


def jload(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load(root: Path) -> dict:
    d = {
        "shacl": jload(root / "semweb/out/shacl_record.json") or {},
        "owl": jload(root / "semweb/out/owl_rl.json") or {},
        "sparql": jload(root / "semweb/out/sparql_tables.json") or {},
        "lean": jload(root / "lean/captures/results.json") or {},
        "bridge": jload(root / "bridge/out/bridge.json") or {},
        "defects": jload(root / "complex/out/defects.json") or {},
        "verdict": jload(root / "status/out/verdict.json"),
    }
    d["complexes"] = [("clean", root / "complex/out/clean.ttl", None)]
    for x in d["defects"].get("defects", []):
        d["complexes"].append((x["name"], root / "complex/out" / x["file"], x))
    d["sources"] = {
        p.relative_to(root / "lean").as_posix(): p.read_text(encoding="utf-8")
        for p in sorted((root / "lean/KC").rglob("*.lean"))
    }
    return d


def four_statuses(root: Path, rec_):
    if rec_ is None:
        return {
            k: {
                "word": verdict.NOT_EST,
                "route": None,
                "cause": "no verdict record (status/out/verdict.json)",
                "note": None,
                "caveat": None,
                "evidence": [],
            }
            for k in verdict.KEYS
        }
    return verdict.statuses_from(rec_, verdict.Paths(root=root))


# ----------------------------------------------------------------------------------------------------- the complexes


def read_complex(name, path: Path, defect) -> dict:
    g = Graph()
    error = None
    try:
        g.parse(path, format="turtle")
    except (OSError, ValueError, BadSyntax) as e:
        g = Graph()
        error = f"{type(e).__name__}: {e}"
    kind, uri = {}, {}
    for cls, k in ((KC.Vertex, "vertex"), (KC.Edge, "edge"), (KC.Face, "face")):
        for sub in set(g.transitive_subjects(RDFS.subClassOf, cls)):
            for s in g.subjects(RDF.type, sub):
                if isinstance(s, URIRef):
                    kind.setdefault(local(s), k)
                    uri[local(s)] = s
    for _, _, o in g.triples((None, KC.boundedBy, None)):
        if isinstance(o, URIRef) and local(o) not in kind:
            kind[local(o)] = "missing"
            uri[local(o)] = o
    bounded = {
        n: sorted(local(o) for o in g.objects(uri[n], KC.boundedBy)) for n in kind
    }
    planted = set()
    if defect:
        for e in defect.get("edits", []):
            m = re.match(r"<([^>]*)>", e.get("triple", ""))
            if m:
                planted.add(local(m.group(1)))
        planted |= {n for n, k in kind.items() if k == "missing"}
    return {
        "name": name,
        "graph": g,
        "kind": kind,
        "uri": uri,
        "bounded": bounded,
        "planted": planted,
        "defect": defect,
        "error": error,
        "has_complex": any(True for _ in g.subjects(RDF.type, KC.Complex)),
    }


def names_of(cx, k) -> list:
    return sorted((n for n, kk in cx["kind"].items() if kk == k), key=nat)


# ----------------------------------------------------------------------------------------------------- conceptual world

W, H = 340, 290


def draw(cx: dict) -> tuple[str, list]:
    """The inline SVG of one complex, and the names of its elements (every element is drawn somewhere)."""
    name = cx["name"]
    verts = names_of(cx, "vertex")
    n = len(verts)
    pos = {}
    for i, v in enumerate(verts):
        a = -math.pi / 2 + math.pi / n + 2 * math.pi * i / n if n > 1 else 0
        pos[v] = (
            (170 + 95 * math.cos(a), 125 + 95 * math.sin(a)) if n > 1 else (170, 125)
        )
    planted = cx["planted"]
    parts = []

    def g(elem, inner, kind, title, extra=""):
        mark = f' data-planted="{T(name)}"' if elem in planted else ""
        tip = title + (" (planted defect)" if elem in planted else "")
        return (
            f'<g id="{T(key_id("concept", name, elem))}" data-sel="{T(name)}:{T(elem)}" data-kind="{kind}"{mark}{extra} '
            f'aria-selected="false" tabindex="0"><title>{T(tip)}</title>{inner}</g>'
        )

    def bang(x, y):
        return f'<text class="mark" x="{x + 7:.0f}" y="{y - 7:.0f}">!</text>'

    ends = {}
    for e in names_of(cx, "edge"):
        ev = [b for b in cx["bounded"][e] if cx["kind"].get(b) == "vertex"]
        if len(ev) >= 2:
            ends[e] = (ev[0], ev[1])
    groups = {}
    for e, ab in ends.items():
        groups.setdefault(ab, []).append(e)
    faces_svg, edges_svg, verts_svg, off = [], [], [], []
    degenerate_faces = {}
    for f in names_of(cx, "face"):
        es = [b for b in cx["bounded"][f] if cx["kind"].get(b) == "edge" and b in ends]
        vs = sorted({v for e in es for v in ends[e]}, key=lambda v: verts.index(v))
        if len(vs) >= 3:
            pts = " ".join(f"{pos[v][0]:.0f},{pos[v][1]:.0f}" for v in vs)
            cxm = sum(pos[v][0] for v in vs) / len(vs)
            cym = sum(pos[v][1] for v in vs) / len(vs)
            inner = f'<polygon class="face" points="{pts}"></polygon><text class="lbl" x="{cxm:.0f}" y="{cym:.0f}">{T(f)}</text>'
            if f in planted:
                inner += bang(cxm, cym)
            faces_svg.append(g(f, inner, "face", f"face {f}"))
        elif len(vs) >= 1:
            degenerate_faces[f] = (vs, es)
            mx = sum(pos[v][0] for v in vs) / len(vs)
            my = sum(pos[v][1] for v in vs) / len(vs)
            ang = 0.0
            if len(vs) == 2:
                ang = math.degrees(
                    math.atan2(
                        pos[vs[1]][1] - pos[vs[0]][1], pos[vs[1]][0] - pos[vs[0]][0]
                    )
                )
                rx = math.dist(pos[vs[0]], pos[vs[1]]) / 2 + 16
            else:
                rx = 24
            label = f"{f}: {len(vs)} point{'s' if len(vs) != 1 else ''}, {len(es)} arc{'s' if len(es) != 1 else ''}"
            inner = (
                f'<ellipse class="face degenerate" cx="{mx:.0f}" cy="{my:.0f}" rx="{rx:.0f}" ry="36" '
                f'transform="rotate({ang:.0f} {mx:.0f} {my:.0f})"></ellipse>'
                f'<text class="lbl" x="{mx:.0f}" y="{my + 52:.0f}">{T(label)}</text>'
            )
            if f in planted:
                inner += bang(mx, my - 30)
            faces_svg.append(
                g(
                    f,
                    inner,
                    "degenerate-face",
                    f"face {f}, drawn as what it is: {label}",
                )
            )
        else:
            off.append(f)
    for e, (a, b) in sorted(ends.items(), key=lambda kv: nat(kv[0])):
        grp = groups[(a, b)]
        o = (grp.index(e) - (len(grp) - 1) / 2) * 52
        (x1, y1), (x2, y2) = pos[a], pos[b]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1
        qx, qy = mx - dy / ln * o, my + dx / ln * o
        d = f"M {x1:.0f} {y1:.0f} Q {qx:.0f} {qy:.0f} {x2:.0f} {y2:.0f}"
        lx, ly = (mx + qx) / 2, (my + qy) / 2
        inner = (
            f'<path class="hit" d="{d}"></path>'
            f'<path class="edge" d="{d}" data-kind="edge" data-ends="{T(a)}-{T(b)}"></path>'
            f'<text class="lbl" x="{lx:.0f}" y="{ly - 4:.0f}">{T(e)}</text>'
        )
        if e in planted:
            inner += bang(lx, ly)
        edges_svg.append(g(e, inner, "edge", f"edge {e} between {a} and {b}"))
    for e in names_of(cx, "edge"):
        if e not in ends:
            off.append(e)
    on_degenerate = {}
    for f, (vs, _) in degenerate_faces.items():
        for v in vs:
            on_degenerate.setdefault(v, []).append(f)
    for v in verts:
        x, y = pos[v]
        fa = on_degenerate.get(v)
        extra = f' data-face="{T(" ".join(fa))}"' if fa else ""
        inner = (
            f'<circle class="vtx" cx="{x:.0f}" cy="{y:.0f}" r="9" data-kind="vertex"{extra}></circle>'
            f'<text class="lbl" x="{x:.0f}" y="{y + 22:.0f}">{T(v)}</text>'
        )
        if v in planted:
            inner += bang(x, y)
        verts_svg.append(g(v, inner, "vertex", f"vertex {v}"))
    off += [n_ for n_, k in cx["kind"].items() if k == "missing"]
    for i, m in enumerate(sorted(off, key=nat)):
        x, y = 22 + 40 * i, 268
        k = cx["kind"][m]
        inner = (
            f'<rect class="ghost" x="{x - 11}" y="{y - 11}" width="22" height="22"></rect>'
            f'<text class="lbl" x="{x}" y="{y + 24 - 8}">{T(m)}</text>'
        )
        if m in planted:
            inner += bang(x, y)
        why = (
            "has no triples and is not in the complex"
            if k == "missing"
            else "cannot be drawn between two vertices"
        )
        verts_svg.append(
            g(m, inner, "missing" if k == "missing" else k, f"{k} {m}: {why}")
        )
    cx_planted = cx["defect"] is not None and "_complex" in cx["planted"]
    cmark = f' data-planted="{T(name)}"' if cx_planted else ""
    cap = (
        "complex"
        + (" (planted defect)" if cx["defect"] else "")
        + ("" if cx["has_complex"] else " (no kc:Complex node)")
    )
    parts.append(
        f'<g id="{T(key_id("concept", name, "_cx"))}" data-sel="{T(name)}:_cx" data-kind="complex"{cmark} '
        f'aria-selected="false" tabindex="0"><title>{T(cap)}</title>'
        f'<text class="cap" x="6" y="16">{T(cap)}</text>{bang(6 + 6 * len(cap), 18) if cx_planted else ""}</g>'
    )
    parts += faces_svg + edges_svg + verts_svg
    svg = (
        f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{T(cap)}">'
        + "".join(parts)
        + "</svg>"
    )
    elems = (
        ["_cx"]
        + names_of(cx, "vertex")
        + names_of(cx, "edge")
        + names_of(cx, "face")
        + names_of(cx, "missing")
    )
    return svg, elems


# ---------------------------------------------------------------------------------------------------- semantic-web world


def table(headers, rows) -> str:
    th = "".join(f"<th>{code(h)}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{code(c)}</td>" for c in r) + "</tr>" for r in rows
    )
    return f'<table class="data"><tr>{th}</tr>{body}</table>'


def shacl_for(R, name):
    return next(
        (r for r in R["shacl"].get("records", []) if r.get("label") == name), None
    )


def shacl_block(R, cx) -> str:
    r = shacl_for(R, cx["name"])
    if r is None:
        return f"<p>SHACL validation result: {st('no result', 'shape')} (no record for this complex)</p>"
    rows = [
        ("status word", r.get("status")),
        ("complex nodes targeted", r.get("complex_nodes_targeted")),
        ("shapes hash", r.get("shapes", {}).get("sha256")),
        ("shapes source", r.get("shapes", {}).get("source")),
        ("ontology hash", r.get("ontology", {}).get("sha256")),
        ("data hash", r.get("data", {}).get("sha256")),
        ("inference", r.get("inference")),
        ("pyshacl / rdflib", f"{r.get('pyshacl_version')} / {r.get('rdflib_version')}"),
        ("cause", r.get("cause")),
    ]
    out = [
        f"<p>SHACL validation result: {st(r.get('status', 'no result'), 'shape')}</p>",
        f"<table class='data'>{''.join(f'<tr><th>{T(k)}</th><td>{code(v)}</td></tr>' for k, v in rows)}</table>",
    ]
    vs = r.get("violations", [])
    if vs:
        out.append(
            "<ul>"
            + "".join(
                f"<li>focus {code(local(v.get('focus_node')))}, shape {code(v.get('source_shape'))}: {rec(v.get('message'))}</li>"
                for v in vs
            )
            + "</ul>"
        )
    return "".join(out)


def sparql_block(R, cx) -> str:
    s = R["sparql"]
    if cx["name"] != "clean" or not s:
        return "<p>SPARQL tables: no result (the tables were recorded for the clean complex only).</p>"
    out = [
        f"<p>SPARQL tables over {code(s.get('source'))}; counts {code(json.dumps(s.get('counts'), sort_keys=True))}</p>"
    ]
    for key in ("vertices", "boundary", "coboundary"):
        t = s.get(key)
        if t:
            label = OPERATOR.get(key, key)
            out.append(
                f"<details><summary>{T(label)} table ({code(t.get('query'))})</summary>"
                + table(
                    t["columns"],
                    [
                        [", ".join(c) if isinstance(c, list) else c for c in row]
                        for row in t["rows"]
                    ],
                )
                + "</details>"
            )
    return "".join(out)


def owl_block(R, cx) -> str:
    o = R["owl"].get("records", {}).get(cx["name"])
    if not o:
        return "<p>OWL RL observation: no result (the pass was recorded for the clean and mistyped-edge graphs only).</p>"
    return (
        f"<p>OWL RL observation ({code(o.get('owlrl_version'))}): inferred {code(o.get('inferred_triples'))} triples "
        f"({code(o.get('triples_before'))} before, {code(o.get('triples_after'))} after); it reported "
        f"{code(len(o.get('reported_messages', [])))} messages (inference adds, it does not refuse); "
        f"e5 typed as an edge by inference: {code(o.get('e5_typed_as_edge_by_inference'))}</p>"
    )


def triple_rows(cx, elem):
    g, uri = cx["graph"], cx["uri"]
    if elem == "_cx":
        subs = sorted(g.subjects(RDF.type, KC.Complex))
    else:
        subs = [uri[elem]] if elem in uri else []
    out_rows, in_rows = [], []
    for s in subs:
        out_rows += [(short(s), short(p), short(o)) for p, o in g.predicate_objects(s)]
        in_rows += [
            (short(s_), short(p), short(o)) for s_, p, o in g.triples((None, None, s))
        ]
    return sorted(out_rows), sorted(in_rows)


def sparql_rows_for(R, cx, elem) -> str:
    s = R["sparql"]
    if cx["name"] != "clean" or not s or elem == "_cx":
        return "<p>SPARQL rows: no result for this selection.</p>"
    out = []
    for key in ("vertices", "boundary", "coboundary"):
        t = s.get(key, {})
        rows = [r for r in t.get("rows", []) if r and r[0] == elem]
        if rows:
            label = OPERATOR.get(key, key)
            out.append(
                f"<p>{T(label)} row: "
                + "; ".join(
                    code(
                        " -> ".join(
                            ", ".join(c) if isinstance(c, list) else str(c) for c in r
                        )
                    )
                    for r in rows
                )
                + "</p>"
            )
    slots = [
        r for r in s.get("face_vertex_slots", {}).get("rows", []) if r and r[0] == elem
    ]
    if slots:
        info = s["face_vertex_slots"].get("per_face", {}).get(elem, {})
        out.append(
            f"<p>face vertex slots: {code(len(slots))} rows, {code(info.get('distinct_vertices'))} distinct vertices: "
            + code("; ".join("/".join(r) for r in slots))
            + "</p>"
        )
    return "".join(out) or "<p>SPARQL rows: none for this element.</p>"


def semweb_pane(R, cx, elem) -> str:
    outr, inr = triple_rows(cx, elem)
    parts = []
    if elem == "_cx" and not cx["has_complex"]:
        parts.append("<p>RDF triples: no kc:Complex node in this graph, so none.</p>")
    else:
        parts.append(
            f"<p>RDF triples with this element as subject ({len(outr)}):</p>"
            + table(["subject", "predicate", "object"], outr)
        )
        if inr:
            parts.append(
                f"<p>as object ({len(inr)}):</p>"
                + table(["subject", "predicate", "object"], inr)
            )
    r = shacl_for(R, cx["name"])
    if r is not None:
        vs = [
            v
            for v in r.get("violations", [])
            if elem == "_cx" or local(v.get("focus_node")) == elem
        ]
        if vs:
            parts.append(
                "<p>SHACL validation: violations at this node:</p><ul>"
                + "".join(
                    f"<li>{rec(v.get('message'))} (shape {code(v.get('source_shape'))})</li>"
                    for v in vs
                )
                + "</ul>"
            )
        else:
            parts.append("<p>SHACL validation: no violation names this node.</p>")
    parts.append(sparql_rows_for(R, cx, elem))
    o = R["owl"].get("records", {}).get(cx["name"])
    if o and elem != "_cx":
        before = o.get("element_types_before", {}).get(elem)
        after = o.get("element_types_after", {}).get(elem)
        if before is not None:
            parts.append(
                f"<p>OWL RL types of {code(elem)}: before {code(', '.join(before))}; after {code(', '.join(after or []))}</p>"
            )
    return "".join(parts)


# ------------------------------------------------------------------------------------------------------------ formal


def claims_for(R, cx) -> list:
    return [
        c
        for c in R["lean"].get("claims", [])
        if c.get("name", "").split(".")[-1].startswith(cx["name"] + "_")
    ]


def claims_block(R, cx) -> str:
    cl = claims_for(R, cx)
    if not cl:
        return f"<p>Lean result: {st('no result', 'claim')} (no Lean theorem names this complex)</p>"
    rows = "".join(
        f"<li>{code(c['name'])} {st(c.get('result', 'no result'), 'claim')} route {code(c.get('route'))}, axioms "
        f"{code(', '.join(c.get('axioms', [])))}<br>{rec(c.get('says'))}<br>statement {code(c.get('statement'))}</li>"
        for c in cl
    )
    return f"<p>Lean theorem claims for this complex (each claim is a Lean theorem):</p><ul>{rows}</ul>"


def data_module(R_sources, cx):
    return R_sources.get(f"KC/Data/{camel(cx['name'])}.lean")


def parse_rows(text: str, field: str):
    m = re.search(field + r" := !\[(.*)\]", text)
    if not m:
        return None
    return [
        [int(x) for x in row.split(",") if x.strip()]
        for row in re.findall(r"!\[([\d, ]*)\]", m.group(1))
    ]


def formal_pane(R, cx, elem) -> str:
    text = data_module(R["sources"], cx)
    if text is None:
        return "<p>Generated data: no result (no data module for this complex).</p>"
    counts = {k: re.search(rf"\b{k} := (\d+)", text) for k in "VEF"}
    ends, faces = parse_rows(text, "ends"), parse_rows(text, "faces")
    if elem == "_cx":
        return (
            "<p>Generated data counts: "
            + code(
                ", ".join(
                    f"{k} = {m.group(1) if m else '?'}" for k, m in counts.items()
                )
            )
            + "</p>"
        )
    k = cx["kind"].get(elem)
    order = names_of(cx, k) if k else []
    if (
        k not in ("vertex", "edge", "face")
        or elem not in order
        or ends is None
        or faces is None
    ):
        return "<p>Generated data: no row for this element.</p>"
    i = order.index(elem)
    if k == "vertex":
        return f"<p>Vertex row {code(i)} (a vertex is an index below V; it has no row of its own).</p>"
    names_v, names_e = names_of(cx, "vertex"), names_of(cx, "edge")
    if k == "edge" and i < len(ends):
        row = ends[i]
        return f"<p>Edge row {code(i)} of ends: {code(row)} = vertices {code(', '.join(names_v[j] for j in row if j < len(names_v)))}</p>"
    if k == "face" and i < len(faces):
        row = faces[i]
        return f"<p>Face row {code(i)} of faces: {code(row)} = edges {code(', '.join(names_e[j] for j in row if j < len(names_e)))}</p>"
    return "<p>Generated data: no row for this element.</p>"


def formal_block(R, cx) -> str:
    out = [claims_block(R, cx)]
    text = data_module(R["sources"], cx)
    if text is not None:
        out.append(
            f"<details><summary>generated data: KC/Data/{T(camel(cx['name']))}.lean</summary><pre>{T(text)}</pre></details>"
        )
    else:
        out.append(
            "<p>generated data: no result (no data module for this complex).</p>"
        )
    for a in R["bridge"].get("agreement", []):
        if a.get("complex") == camel(cx["name"]):
            out.append(
                f"<p>Same-complex comparison for this complex: {st(a.get('result', 'no result'), 'bridge')} "
                f"(a comparison of lists read from Lean and from SPARQL, not a proof)</p>"
            )
    return "".join(out)


def statuses_block(S) -> str:
    rows = []
    for k in verdict.KEYS:
        s = S[k]
        route = f" (route {T(s['route'])})" if s.get("route") else ""
        ev = "; ".join(
            f"{code(e['path'])} {code(str(e.get('sha256', ''))[:12])}"
            for e in s.get("evidence", [])
        )
        extra = "".join(
            f"<div>{rec(x)}</div>"
            for x in (s.get("cause"), s.get("note"), s.get("caveat"))
            if x
        )
        rows.append(
            f"<tr><th>{T(LABEL[k])}</th><td>{st(s['word'], k, four=True)}{route}{extra}<div>evidence {ev}</div></td></tr>"
        )
    return (
        "<table class='data'>" + "".join(rows) + "</table>"
        "<p>The four statuses are computed by the verdict code from the verdict record; they bind the clean complex only. "
        "A status is its own evidence's word and stands in for no other.</p>"
    )


# ------------------------------------------------------------------------------------------------------- verdicts, trust


def verdict_box(R, cx) -> str:
    name = cx["name"]
    r = shacl_for(R, cx["name"])
    word = r.get("status", "no result") if r else "no result"
    cl = claims_for(R, cx)
    left = [f"<h3>Semantic web: SHACL validation result</h3><p>{st(word, 'shape')}</p>"]
    if r:
        left.append(
            f"<p>shapes hash {code(r.get('shapes', {}).get('sha256'))}; complex nodes targeted "
            f"{code(r.get('complex_nodes_targeted'))}</p>"
        )
        left.append(
            "".join(
                f"<p>focus {code(local(v.get('focus_node')))}: {rec(v.get('message'))}</p>"
                for v in r.get("violations", [])
            )
        )
    right = ["<h3>Formal: Lean</h3>"]
    if cl:
        right += [
            f"<p>{code(c['name'].split('.')[-1])} {st(c.get('result', 'no result'), 'claim')}</p>"
            for c in cl
        ]
    else:
        right.append(
            f"<p>{st('no result', 'claim')} no Lean theorem names this complex</p>"
        )
    note = ""
    refuted = [
        c
        for c in cl
        if "not_wellFormed" in c.get("name", "") and c.get("result") == "accepted"
    ]
    if word == "conforms" and refuted:
        note = (
            f"<p class='differ'>The two worlds differ here: the SHACL validation result is {st('conforms', 'shape')} while Lean "
            f"{st('accepted', 'claim')} {code(refuted[0]['name'].split('.')[-1])}, the refutation of WellFormed. The shape is an "
            "approximation (trust rows shacl-1 and shacl-7): on disagreement the Lean result governs. In plain words: the shape "
            "checks that a face has three edges that close, while Lean's WellFormed asks that the boundary operator applied "
            "twice gives zero, mod 2, which fails here.</p>"
        )
    elif word == "conforms" and r and not r.get("complex_nodes_targeted"):
        note = "<p class='differ'>conforms over no targeted complex node: the closure constraint never fired (trust row shacl-2).</p>"
    defect = cx["defect"]
    head = f"<h3>{code(name)}</h3>" + (
        f"<p>planted defect: {rec(defect.get('description'))}</p>"
        if defect
        else "<p>the clean complex</p>"
    )
    if cx["error"]:
        head += f"<p>{st('no result', 'shape')} this complex's Turtle cannot be read as Turtle: {rec(cx['error'])}</p>"
    return (
        f'<div class="verdict" id="verdict-{T(name)}" data-cx="{T(name)}" data-defect="{1 if defect else 0}">{head}'
        f'<div class="two"><div>{"".join(left)}</div><div>{"".join(right)}</div></div>{note}</div>'
    )


def trust_table(V) -> str:
    rows = V.get("trust") if V else None
    if not rows:
        return "<p>trust table: not established (no verdict record).</p>"
    body = []
    for t in rows:
        wit = "; ".join(
            f"{code(w.get('select_text'))} = {code(json.dumps(w.get('value'))[:70])}"
            for w in t.get("witnesses", [])
        )
        held = (
            "witness read and matches" if t.get("holds") else "witness does not match"
        )
        world = "SHACL conforms" if t.get("column") == "shacl" else "Lean accepted"
        does = "establishes" if t.get("does") == "establishes" else "does not establish"
        body.append(
            f'<tr data-trust-row="{T(t.get("id"))}"><td>{T(world)}</td><td>{T(does)}</td><td>{rec(t.get("text"))}</td>'
            f"<td>{wit}</td><td>{T(held)}</td></tr>"
        )
    head = "<tr><th>world</th><th></th><th>statement</th><th>witness from this package's own runs</th><th>witness</th></tr>"
    return f'<table class="data">{head}{"".join(body)}</table>'


# --------------------------------------------------------------------------------------------------------------- page

CSS = """
body{font:14px/1.4 system-ui,sans-serif;margin:0;padding:0 1em 2em}
h1{font-size:1.3em}h2{font-size:1.05em;margin:.2em 0}h3{font-size:1em;margin:.3em 0}
.worlds{display:grid;grid-template-columns:repeat(3,1fr);gap:.8em}
.world{border:1px solid #889;padding:.5em;overflow:auto;min-width:0}
[hidden]{display:none!important}
.tabs button,.picker button{margin:1px;cursor:pointer}
[aria-selected=true]{outline:2px solid #06c}
button[aria-selected=true]{background:#cde}
svg{max-width:100%;height:auto;background:#fafafa}svg g{cursor:pointer}
.edge{fill:none;stroke:#345;stroke-width:3}.hit{fill:none;stroke:transparent;stroke-width:14}
.vtx{fill:#fff;stroke:#345;stroke-width:2}.face{fill:#8ac;fill-opacity:.25;stroke:none}
.face.degenerate{fill:none;stroke:#a60;stroke-dasharray:4 3;stroke-width:1.5}
.ghost{fill:none;stroke:#a00;stroke-dasharray:3 2}
.lbl{font-size:11px;text-anchor:middle}.cap{font-size:12px}.mark{fill:#c00;font-weight:bold;font-size:15px}
[data-planted] .edge,[data-planted] .vtx,[data-planted] .ghost{stroke:#c00}
[data-planted] .face{fill:#c66;fill-opacity:.3}
[aria-selected=true] .edge,[aria-selected=true] .vtx{stroke-width:5}
table.data{border-collapse:collapse;font-size:12px}table.data td,table.data th{border:1px solid #ccd;padding:1px 4px;text-align:left;vertical-align:top}
.status{font-weight:bold;padding:0 4px;background:#eef;border:1px solid #99a}
.two{display:grid;grid-template-columns:1fr 1fr;gap:1em}.verdict{border:1px solid #889;padding:.5em;margin:.5em 0}
.differ{background:#fed;padding:.3em}q.rec{quotes:none;font-style:italic}pre{font-size:11px;overflow:auto;max-height:18em}
"""

SCRIPT = """
(function () {
  function each(list, f) { for (var i = 0; i < list.length; i++) f(list[i]); }
  function select(key) {
    var cx = key.split(":")[0], defect = false;
    each(document.querySelectorAll("[data-cx]"), function (n) {
      var on = n.getAttribute("data-cx") === cx;
      n.hidden = !on;
      if (on && n.getAttribute("data-defect") === "1") defect = true;
    });
    each(document.querySelectorAll("[data-key]"), function (n) {
      n.hidden = n.getAttribute("data-key") !== key;
    });
    each(document.querySelectorAll("[data-sel]"), function (n) {
      n.setAttribute("aria-selected", n.getAttribute("data-sel") === key ? "true" : "false");
    });
    each(document.querySelectorAll("[data-trust]"), function (n) { n.hidden = !defect; });
  }
  each(document.querySelectorAll("[data-sel]"), function (n) {
    n.addEventListener("click", function () { select(n.getAttribute("data-sel")); });
  });
  select("clean:_cx");
})();
"""


def picker(world, name, elems, names) -> str:
    """One row of buttons in a world: selecting an element here selects it in the other two worlds."""
    return (
        f'<div class="picker" data-cx="{T(name)}">'
        + "".join(
            f'<button id="pick-{world}-{T(name)}-{T(e)}" data-sel="{T(name)}:{T(e)}" aria-selected="false">{T(names[e])}</button>'
            for e in elems
        )
        + "</div>"
    )


def build(root: Path) -> str:
    root = Path(root)
    R = load(root)
    cxs = [read_complex(*c) for c in R["complexes"]]
    S = four_statuses(root, R["verdict"])
    tabs, concept, semweb, formal = [], [], [], []
    for cx in cxs:
        name = cx["name"]
        svg, elems = draw(cx)
        label = code(name) + ("" if cx["defect"] is None else " (defect)")
        tabs.append(
            f'<button id="tab-{T(name)}" data-sel="{T(name)}:_cx" aria-selected="false">{label}</button>'
        )
        concept.append(f'<div id="draw-{T(name)}" data-cx="{T(name)}">{svg}</div>')
        names = {e: (e if e != "_cx" else "complex") for e in elems}
        semweb.append(picker("semweb", name, elems, names))
        semweb.append(
            f'<div data-cx="{T(name)}">{shacl_block(R, cx)}{sparql_block(R, cx)}{owl_block(R, cx)}</div>'
        )
        formal.append(picker("formal", name, elems, names))
        formal.append(f'<div data-cx="{T(name)}">{formal_block(R, cx)}</div>')
        for e in elems:
            key = f"{name}:{e}"
            semweb.append(
                f'<div class="pane" id="{T(key_id("semweb", name, e))}" data-key="{T(key)}"><h3>{T(names[e])}</h3>{semweb_pane(R, cx, e)}</div>'
            )
            formal.append(
                f'<div class="pane" id="{T(key_id("formal", name, e))}" data-key="{T(key)}"><h3>{T(names[e])}</h3>{formal_pane(R, cx, e)}</div>'
            )
    defs = "".join(
        f"<details><summary>{T(p)} (hand-written)</summary><pre>{T(R['sources'].get(p, ''))}</pre></details>"
        for p in ("KC/Cx.lean", "KC/Basic.lean")
    )
    lean = R["lean"]
    route = (
        f"<p>Route {code(lean.get('route'))}; allowed axioms {code(', '.join(lean.get('allowed_axioms', [])))}; "
        f"pin overridden {code(lean.get('pin_overridden'))}; {code(lean.get('lean_version'))}</p>"
        f"<p>{rec(lean.get('caveat'))}</p>"
    )
    verdicts = "".join(verdict_box(R, cx) for cx in cxs)
    body = f"""<h1>Three worlds of one knowledge complex</h1>
<p>Select a face, an edge, a vertex or the complex in any world; the other two follow. The page only shows what the records say:
the Lean result governs where the worlds differ, and neither world says what the complex means. IRIs are shown with their
prefixes.</p>
<div class="tabs">{"".join(tabs)}</div>
<div class="worlds">
<section class="world" id="world-concept"><h2>Conceptual world: the drawn complex</h2>{"".join(concept)}
<p>A dashed ring is a face with fewer than three distinct vertices, drawn as its points and arcs. A red ! marks a planted defect.</p></section>
<section class="world" id="world-semweb"><h2>Semantic-web world: RDF, SHACL, SPARQL, OWL RL</h2>{"".join(semweb)}</section>
<section class="world" id="world-formal"><h2>Formal world: Lean</h2>
<h3>Four statuses</h3>{statuses_block(S)}
{defs}{route}{"".join(formal)}</section>
</div>
<h2>Both worlds' verdicts for the selected complex</h2>{verdicts}
<div id="trust-table" data-trust><h2>What each world's word establishes (from the verdict record)</h2>{trust_table(R["verdict"])}</div>
"""
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>Three worlds of one knowledge complex</title>'
        f"<style>{CSS}</style></head><body>{body}<script>{SCRIPT}</script></body></html>\n"
    )


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]) if argv else Path(__file__).resolve().parents[1]
    out = root / "views" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(root), encoding="utf-8")
    print(f"views: wrote {out.relative_to(root)} ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
