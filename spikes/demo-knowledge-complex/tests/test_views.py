"""R11 (S0/WP25-U6): the three-worlds page, generated from the records.

Every test works on a copy of the records under tmp_path (never the committed ones) and needs no docker. The page is
parsed with the standard library's HTML parser; the one DOM-script selection runs the page's own script in node with a
tiny shim when node is on the path (no download, no browser), and the declarative half of the same selection is checked in
Python always.
"""

import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest
from rdflib import RDF, Graph, URIRef

KC_BOUNDED_BY = URIRef("https://w3id.org/kc#boundedBy")

SPIKE = Path(__file__).resolve().parents[1]
COPIED = [
    "semweb/out",
    "lean/captures/results.json",
    "lean/KC",
    "bridge/out",
    "audit/report.json",
    "complex/out",
    "status/out/verdict.json",
]
WORLDS = ("concept", "semweb", "formal")
VOID = {"meta", "link", "br", "hr", "img", "input"}
QUOTED = {"pre", "code", "q", "script", "style"}  # q: record text, verbatim
STATUS_WORDS = {
    "accepted",
    "rejected",
    "could not run",
    "no result",
    "not established",
    "stale, not established",
    "conforms",
    "does not conform",
    "agrees",
}
FORBIDDEN = re.compile(r"\b(valid|verified|confirmed|proved)\b", re.IGNORECASE)
# words of another namespace, each only in its qualified form (R11)
UNQUALIFIED = [
    # "_" is a separator, so a fixture name such as dangling_boundary counts (it must then sit in <code>)
    re.compile(r"(?<![A-Za-z])boundary(?![A-Za-z])(?! operator)", re.IGNORECASE),
    re.compile(r"(?<![A-Za-z])coboundary(?![A-Za-z])(?! operator)", re.IGNORECASE),
    re.compile(r"(?<!Lean )\btheorem\b", re.IGNORECASE),
    re.compile(r"(?<!SHACL )\bvalidation\b", re.IGNORECASE),
    re.compile(r"\bB\d{1,2}\b"),
]


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "spike"
    for rel in COPIED:
        src = SPIKE / rel
        dst = r / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy(src, dst)
    return r


def build(r: Path) -> str:
    from views import build_views

    return build_views.build(r)


class Page(HTMLParser):
    """Nodes in document order: tag, attrs, parent index, and the text directly inside (quoted or not)."""

    def __init__(self, text: str):
        super().__init__(convert_charrefs=True)
        self.nodes: list[dict] = []
        self.stack: list[int] = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        node = {
            "tag": tag,
            "attrs": {k: (v if v is not None else "") for k, v in attrs},
            "parent": self.stack[-1] if self.stack else None,
            "text": [],
        }
        self.nodes.append(node)
        if tag not in VOID:
            self.stack.append(len(self.nodes) - 1)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        while self.stack and self.nodes[self.stack[-1]]["tag"] != tag:
            self.stack.pop()
        if self.stack:
            self.stack.pop()

    def handle_data(self, data):
        if self.stack:
            self.nodes[self.stack[-1]]["text"].append(data)

    def ancestors(self, i):
        while i is not None:
            yield self.nodes[i]
            i = self.nodes[i]["parent"]

    def visible_text(self) -> str:
        out = []
        for i, n in enumerate(self.nodes):
            if any(a["tag"] in QUOTED for a in self.ancestors(i)):
                continue
            out.append(" ".join("".join(n["text"]).split()))
        return " ".join(t for t in out if t)

    def by_id(self) -> dict:
        ids: dict = {}
        for i, n in enumerate(self.nodes):
            if "id" in n["attrs"]:
                ids.setdefault(n["attrs"]["id"], []).append(i)
        return ids

    def inside(self, i, section_id) -> bool:
        return any(a["attrs"].get("id") == section_id for a in self.ancestors(i))


def turtle_elements(r: Path) -> dict:
    """The expected element names per complex, read from the Turtle independently of the page."""
    out = {}
    files = {"clean": r / "complex/out/clean.ttl"}
    for p in sorted((r / "complex/out/defects").glob("*.ttl")):
        files[p.stem] = p
    for name, p in files.items():
        g = Graph().parse(p, format="turtle")
        names = set()
        # typed subjects, and the objects of boundedBy that name an element with no triples (drawn as a ghost)
        nodes = [s for s, _, _ in g.triples((None, RDF.type, None))]
        nodes += [o for _, _, o in g.triples((None, KC_BOUNDED_BY, None))]
        for s in nodes:
            local = str(s).rsplit("#", 1)[-1]
            if re.fullmatch(r"[vef]\d+", local):
                names.add(local)
        out[name] = names
    return out


def expected_keys(r: Path) -> set:
    keys = set()
    for cx, names in turtle_elements(r).items():
        keys.add(f"{cx}:_cx")
        keys |= {f"{cx}:{n}" for n in names}
    return keys


def key_id(world: str, key: str) -> str:
    return f"{world}-{key.replace(':', '-')}"


# ------------------------------------------------------------------------------------------------------------ tests


def test_no_network_resource(root):
    html = build(root)
    assert "http://" not in html and "https://" not in html
    assert not re.search(r"\b(src|href|action|poster|srcset)\s*=", html)
    assert not re.search(
        r"url\(|@import|fetch\(|XMLHttpRequest|import\(|<link|<iframe", html
    )
    page = Page(html)
    assert [n["attrs"].get("type") for n in page.nodes if n["tag"] == "script"] == [
        None
    ]


def test_every_element_id_once_per_world(root):
    page = Page(build(root))
    ids = page.by_id()
    assert all(len(v) == 1 for v in ids.values()), [
        k for k, v in ids.items() if len(v) > 1
    ]
    keys = expected_keys(root)
    assert any(k.endswith(":e1") for k in keys) and any(k.endswith(":f3") for k in keys)
    for world in WORLDS:
        assert f"world-{world}" in ids
        for key in keys:
            node = ids.get(key_id(world, key))
            assert node is not None, (world, key)
            assert page.inside(node[0], f"world-{world}"), (world, key)
        # and nothing in the world names an element the Turtle does not have
        got = {i for i in ids if i.startswith(world + "-")}
        assert got == {key_id(world, k) for k in keys}


def test_every_selection_target_exists(root):
    page = Page(build(root))
    ids = page.by_id()
    clickable = [n["attrs"]["data-sel"] for n in page.nodes if "data-sel" in n["attrs"]]
    assert set(clickable) >= expected_keys(root)
    for key in clickable:
        for world in WORLDS:
            assert key_id(world, key) in ids, (world, key)
    # a handler names no key the pages lacks: every pane's key is also a clickable's key
    panes = {n["attrs"]["data-key"] for n in page.nodes if "data-key" in n["attrs"]}
    assert panes <= set(clickable)


def test_status_words_only_from_the_allowed_lists(root):
    page = Page(build(root))
    spans = [n for n in page.nodes if "data-status" in n["attrs"]]
    assert len(spans) > 20
    for n in spans:
        assert "".join(n["text"]).strip() in STATUS_WORDS, n
    assert not FORBIDDEN.search(page.visible_text())
    # the four statuses are U4's: present, one each
    four = [n["attrs"]["data-status"] for n in spans if n["attrs"].get("data-four")]
    assert sorted(four) == ["formal", "replay", "same", "shape"]


def test_four_statuses_are_read_from_the_verdict_record(root):
    from status import verdict

    rec = json.loads((root / "status/out/verdict.json").read_text())
    want = verdict.statuses_from(rec, verdict.Paths(root=root))
    page = Page(build(root))
    got = {
        n["attrs"]["data-status"]: "".join(n["text"]).strip()
        for n in page.nodes
        if n["attrs"].get("data-four")
    }
    assert got == {k: want[k]["word"] for k in verdict.KEYS}
    # a record with no verdict file is not a default success
    (root / "status/out/verdict.json").unlink()
    page2 = Page(build(root))
    words = [
        "".join(n["text"]).strip() for n in page2.nodes if n["attrs"].get("data-four")
    ]
    assert words == ["not established"] * 4


def test_planted_markup_is_escaped(root):
    evil = "<script>alert(1)</script><img onerror=x>"
    shacl = root / "semweb/out/shacl_record.json"
    d = json.loads(shacl.read_text())
    d["records"][1]["violations"][0]["message"] = evil
    shacl.write_text(json.dumps(d))
    lean = root / "lean/captures/results.json"
    d = json.loads(lean.read_text())
    d["claims"][0]["says"] = evil
    lean.write_text(json.dumps(d))
    src = root / "lean/KC/Cx.lean"
    src.write_text(src.read_text() + "\n-- " + evil + "\n")
    tr = root / "status/out/verdict.json"
    d = json.loads(tr.read_text())
    d["trust"][1]["text"] = evil
    tr.write_text(json.dumps(d))
    html = build(root)
    assert evil not in html
    assert "<script>alert" not in html and "<img onerror" not in html
    assert html.count("&lt;script&gt;alert(1)&lt;/script&gt;") >= 4
    page = Page(html)
    assert [n["tag"] for n in page.nodes].count("script") == 1
    assert not any("onerror" in n["attrs"] for n in page.nodes)


def test_planted_quote_in_an_element_name_stays_in_its_attribute(root):
    shacl = root / "semweb/out/shacl_record.json"
    d = json.loads(shacl.read_text())
    d["records"][1]["violations"][0]["focus_node"] = 'x" onmouseover="y'
    shacl.write_text(json.dumps(d))
    page = Page(build(root))
    assert not any("onmouseover" in n["attrs"] for n in page.nodes)


NASTY = "a\"b'c<d"


def attr_names(page) -> set:
    return {k for n in page.nodes for k in n["attrs"]}


def test_nasty_characters_in_names_and_words_make_no_stray_attribute(root):
    baseline = Page(build(root))
    known_attrs = attr_names(baseline)
    known_tags = {n["tag"] for n in baseline.nodes}
    # a defect name, an element IRI, a SHACL status word and a Lean result, each with a double quote, an apostrophe and <
    dj = root / "complex/out/defects.json"
    d = json.loads(dj.read_text())
    d["defects"][0]["name"] = "open" + NASTY
    dj.write_text(json.dumps(d))
    ttl = root / "complex/out/defects/degenerate.ttl"
    ttl.write_text(
        ttl.read_text()
        + "\n<https://example.org/demo#v9\"q'x<y> a <https://w3id.org/kc#Vertex> .\n"
    )
    sj = root / "semweb/out/shacl_record.json"
    s = json.loads(sj.read_text())
    s["records"][0]["status"] = "conforms" + NASTY
    sj.write_text(json.dumps(s))
    lj = root / "lean/captures/results.json"
    lean = json.loads(lj.read_text())
    lean["claims"][0]["result"] = "accepted" + NASTY
    lj.write_text(json.dumps(lean))
    html = build(root)
    page = Page(html)
    assert attr_names(page) <= known_attrs, attr_names(page) - known_attrs
    assert {n["tag"] for n in page.nodes} <= known_tags
    assert NASTY not in html and "c<d" not in html
    assert 'v9"q' not in html and "q'x<y" not in html
    # the planted words come out as text, escaped
    assert (
        "conforms&quot;" in html
        or "conforms&#x27;" in html
        or "conforms" + NASTY not in html
    )
    assert "&lt;d" in html
    # a planted element and the planted defect are still reachable by key
    assert any(
        v.startswith("open" + NASTY + ":")
        for v in (n["attrs"].get("data-sel", "") for n in page.nodes)
    )


def test_each_clickable_selects_the_element_its_id_names(root):
    page = Page(build(root))
    rx = re.compile(
        r"^(?:concept|pick-semweb|pick-formal)-(?P<cx>[^-]+)-(?P<e>_cx|[vef]\d+)$"
    )
    seen = 0
    for node in page.nodes:
        m = rx.match(node["attrs"].get("id", ""))
        if m:
            seen += 1
            assert node["attrs"]["data-sel"] == f"{m['cx']}:{m['e']}", node["attrs"]
    keys = expected_keys(root)
    assert seen == 3 * len(keys)
    # the tabs select their complex
    for node in page.nodes:
        if node["attrs"].get("id", "").startswith("tab-"):
            assert node["attrs"]["data-sel"] == node["attrs"]["id"][4:] + ":_cx"


def test_a_record_name_is_shown_as_record_text(root):
    page = Page(build(root))
    ids = page.by_id()
    tab = ids["tab-dangling_boundary"][0]
    assert any(
        n["tag"] == "code" and page.nodes[tab] is page.nodes[n["parent"]]
        for n in page.nodes
        if n["parent"] is not None
    )
    assert "dangling_boundary" not in page.visible_text()


def test_malformed_turtle_is_no_result_with_its_cause(root):
    (root / "complex/out/defects/open_triangle.ttl").write_text("<a> <b> @@ not turtle")
    html = build(root)
    page = Page(html)
    text = " ".join(" ".join("".join(n["text"]).split()) for n in page.nodes)
    assert "no result" in text and "cannot be read as Turtle" in text
    assert "Traceback" not in html


def test_degenerate_verdict_says_why_the_worlds_differ(root):
    page = Page(build(root))
    box = page.by_id()["verdict-degenerate"][0]
    text = " ".join(
        " ".join("".join(n["text"]).split())
        for i, n in enumerate(page.nodes)
        if any(a is page.nodes[box] for a in page.ancestors(i))
    )
    assert "a face has three edges that close" in text
    assert "boundary operator applied twice gives zero, mod 2" in text


def test_vocabulary_is_qualified(root):
    text = Page(build(root)).visible_text()
    assert "boundary operator" in text and "Lean theorem" in text
    assert "SHACL validation" in text
    for rx in UNQUALIFIED:
        assert not rx.search(text), (rx.pattern, rx.search(text).group(0))


def test_degenerate_face_is_two_points_and_three_arcs(root):
    page = Page(build(root))
    ids = page.by_id()
    face = ids["concept-degenerate-f3"][0]
    assert page.nodes[face]["attrs"].get("data-kind") == "degenerate-face"
    svg = [
        i
        for i, n in enumerate(page.nodes)
        if n["tag"] == "svg" and page.inside(i, "draw-degenerate")
    ]
    assert len(svg) == 1
    arcs = [
        n
        for i, n in enumerate(page.nodes)
        if n["tag"] == "path"
        and n["attrs"].get("data-kind") == "edge"
        and page.inside(i, "draw-degenerate")
        and n["attrs"].get("data-ends") == "v1-v2"
    ]
    assert len(arcs) == 3
    assert len({n["attrs"]["d"] for n in arcs}) == 3
    points = [
        n
        for i, n in enumerate(page.nodes)
        if n["attrs"].get("data-kind") == "vertex"
        and page.inside(i, "draw-degenerate")
        and n["attrs"].get("data-face") == "f3"
    ]
    assert len(points) == 2
    # the defect is drawn on its planted elements
    planted = {
        n["attrs"]["id"]
        for n in page.nodes
        if n["attrs"].get("data-planted") == "degenerate"
    }
    assert {
        "concept-degenerate-e6",
        "concept-degenerate-e7",
        "concept-degenerate-f3",
    } <= planted


def test_defects_are_on_their_planted_elements(root):
    page = Page(build(root))
    planted = {n["attrs"]["id"] for n in page.nodes if n["attrs"].get("data-planted")}
    assert "concept-open_triangle-f2" in planted
    assert "concept-mistyped_edge-e5" in planted
    assert "concept-dangling_boundary-f1" in planted
    assert not any(p.startswith("concept-clean-") for p in planted)


def test_defect_verdicts_side_by_side_with_trust_table(root):
    page = Page(build(root))
    ids = page.by_id()
    box = ids["verdict-degenerate"][0]
    text = " ".join(
        " ".join("".join(n["text"]).split())
        for i, n in enumerate(page.nodes)
        if any(a is page.nodes[box] for a in page.ancestors(i))
    )
    assert "conforms" in text and "accepted" in text
    assert "degenerate_not_wellFormed" in text
    assert page.nodes[box]["attrs"].get("data-defect") == "1"
    assert page.nodes[ids["verdict-clean"][0]]["attrs"].get("data-defect") == "0"
    # the trust table: twelve rows, from the verdict record
    rows = [
        n
        for i, n in enumerate(page.nodes)
        if n["tag"] == "tr" and "data-trust-row" in n["attrs"]
    ]
    assert len(rows) == 12
    assert len([n for n in page.nodes if "data-trust" in n["attrs"]]) == 1


# ----------------------------------------------------------------------------------------- the DOM-script selection

NODE_SHIM = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const nodes = input.nodes.map((n) => {
  const attrs = Object.assign({}, n.attrs);
  const handlers = {};
  return {
    id: attrs.id, attrs, hidden: 'hidden' in attrs, handlers,
    getAttribute(k) { return k in attrs ? attrs[k] : null; },
    setAttribute(k, v) { attrs[k] = String(v); },
    addEventListener(t, f) { handlers[t] = f; },
  };
});
global.document = {
  querySelectorAll(sel) {
    const m = /^\[([a-z-]+)\]$/.exec(sel);
    if (!m) throw new Error('shim: unsupported selector ' + sel);
    return nodes.filter((n) => m[1] in n.attrs);
  },
};
// test-only: evaluates the page's own inline script, generated by this spike from its records, inside a throwaway node
// process that has the shim above and nothing else (no network, no files beyond stdin)
eval(input.script);
const target = nodes.find((n) => n.id === input.click);
target.handlers.click();
const out = {};
for (const n of nodes) if (n.id) out[n.id] = { hidden: n.hidden, selected: n.attrs['aria-selected'] || null };
console.log(JSON.stringify(out));
"""


def run_dom(html: str, click: str) -> dict:
    page = Page(html)
    script = "".join(next(n["text"] for n in page.nodes if n["tag"] == "script"))
    payload = json.dumps(
        {
            "nodes": [{"attrs": n["attrs"]} for n in page.nodes],
            "script": script,
            "click": click,
        }
    )
    node = shutil.which("node")
    if node is None:
        pytest.skip(
            "node is not on the path; the declarative selection test still runs"
        )
    res = subprocess.run(
        [node, "-e", NODE_SHIM],
        input=payload,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)


def test_declarative_selection_reaches_the_other_two_worlds(root):
    page = Page(build(root))
    ids = page.by_id()
    for start in (
        "concept-degenerate-f3",
        "pick-semweb-open_triangle-f2",
        "pick-formal-clean-e3",
    ):
        key = page.nodes[ids[start][0]]["attrs"]["data-sel"]
        for world in ("semweb", "formal"):
            pane = page.nodes[ids[key_id(world, key)][0]]
            assert pane["attrs"]["data-key"] == key
        assert page.nodes[ids[key_id("concept", key)][0]]["attrs"]["data-sel"] == key
    script = next("".join(n["text"]) for n in page.nodes if n["tag"] == "script")
    assert "data-key" in script and "data-sel" in script and "data-cx" in script
    # the logic the node test exercises, pinned as text for a machine without node: a pane is hidden unless its key is the
    # selected one, a complex's blocks are hidden unless it is the selected complex, a clickable is selected iff its key is
    flat = " ".join(script.split())
    assert 'n.hidden = n.getAttribute("data-key") !== key;' in flat
    assert 'var on = n.getAttribute("data-cx") === cx; n.hidden = !on;' in flat
    assert 'n.getAttribute("data-sel") === key ? "true" : "false"' in flat
    assert "n.hidden = !defect;" in flat


@pytest.mark.parametrize(
    "click",
    ["concept-degenerate-f3", "pick-semweb-open_triangle-f2", "pick-formal-clean-e3"],
)
def test_dom_selection_reaches_the_other_two_worlds(root, click):
    html = build(root)
    page = Page(html)
    ids = page.by_id()
    key = page.nodes[ids[click][0]]["attrs"]["data-sel"]
    cx = key.split(":")[0]
    state = run_dom(html, click)
    assert state[key_id("semweb", key)]["hidden"] is False
    assert state[key_id("formal", key)]["hidden"] is False
    assert state[key_id("concept", key)]["selected"] == "true"
    other_keys = expected_keys(root) - {key}
    for k in other_keys:
        assert state[key_id("semweb", k)]["hidden"] is True, k
        assert state[key_id("formal", k)]["hidden"] is True, k
        assert state[key_id("concept", k)]["selected"] == "false", k
    assert state[f"verdict-{cx}"]["hidden"] is False
    others = [c for c in turtle_elements(root) if c != cx]
    assert all(state[f"verdict-{c}"]["hidden"] is True for c in others)
    trust = next(n["attrs"]["id"] for n in page.nodes if "data-trust" in n["attrs"])
    assert state[trust]["hidden"] is (cx == "clean")
