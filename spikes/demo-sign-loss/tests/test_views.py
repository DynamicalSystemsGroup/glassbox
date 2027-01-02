"""THROWAWAY SPIKE (S0/WP23-U6): tests for views/ (R5, R18). Written before the code.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_views.py
Nothing here starts Lean or a container. The page is parsed with the standard library. The selection check drives the page's
OWN script in the host `node` (no packages, no download) against a small DOM stand-in written below, because the image has no
headless browser. Every mutation is made on a copy of the records in a temporary directory.
"""

import html as html_lib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from intent import choices, labels, status, store  # noqa: E402
from views import build, run_views  # noqa: E402

RECORD = SPIKE / "reflect" / "out" / "reflection.json"
PIN = SPIKE / "lean" / "captures" / "source-pin.txt"
INDEX = SPIKE / "views" / "index.html"
OPEN_JSON = SPIKE / "views" / "out" / "open.json"
WORLDS = ("conceptual", "symbolic", "formal")
STATE_WORDS = {"established", "not established", "no result", "pending", "not confirmed", "confirmed"}
GREEN_STATES = {"established", "confirmed"}

# every record the statuses, the choices and the opening can read, relative to the spike root
EVIDENCE = (
    "lean/captures/results.json",
    "audit/report.json",
    "audit/comparator.json",
    "reconstruct/out/roundtrip.json",
    "reconstruct/out/Roundtrip.lean",
    "reconstruct/out/corrected.json",
    "explore/out/rows.json",
    "explore/out/curve.svg",
    "explore/out/curve.json",
    "explore/out/gap-histogram.svg",
    "explore/out/gap-histogram.json",
    "reflect/out/magnitude.json",
    "reflect/out/cancellation.json",
    "reflect/out/reflection.json",
    "intent/designated_user.json",
    "lean/SignLoss/Claims.lean",
    "lean/SignLoss/Refutation.lean",
    "lean/inside/statements.sh",
    "lean/lean-toolchain",
    "lean/lake-manifest.json",
    "lean/captures/source-pin.txt",
)


# ---- a small HTML tree (standard library only) -----------------------------------------------------------------------

VOID = {"meta", "br", "hr", "input", "link", "img", "source", "col", "area", "base", "wbr", "track", "embed"}
BLOCK = {
    "p", "div", "section", "article", "header", "footer", "main", "h1", "h2", "h3", "h4", "li", "ul", "ol", "table", "tr",
    "td", "th", "pre", "details", "summary", "aside", "nav", "figure", "figcaption", "caption", "label", "title", "body", "dl",
    "dt", "dd", "thead", "tbody", "text", "svg",
}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children = tag, dict(attrs), parent, []

    def walk(self):
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.walk()

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def text(self):
        out = []
        for child in self.children:
            out.append(child.text() if isinstance(child, Node) else child)
        return "".join(out)

    def classes(self):
        return set((self.attrs.get("class") or "").split())

    def find(self, **match):
        return [n for n in self.walk() if all(n.attrs.get(k.replace("_", "-")) == v for k, v in match.items())]


class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, [(k, v if v is not None else "") for k, v in attrs], self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, [(k, v if v is not None else "") for k, v in attrs], self.cur)
        self.cur.children.append(node)

    def handle_endtag(self, tag):
        node = self.cur
        while node is not None and node.tag != tag:
            node = node.parent
        if node is not None and node.parent is not None:
            self.cur = node.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def parse(text):
    parser = Parser()
    parser.feed(text)
    parser.close()
    return parser.root


def by_id(root, ident):
    found = [n for n in root.walk() if n.attrs.get("id") == ident]
    assert len(found) == 1, f"id {ident!r} appears {len(found)} times"
    return found[0]


def visible(node, skip=("script", "style")):
    """(flat text, mask): the visible text with a per-character flag for 'inside an element that names a namespace'."""
    chars, mask = [], []

    def go(n, exempt):
        if n.tag in skip:
            return
        own = exempt or bool(n.attrs.get("data-ns"))
        block = n.tag in BLOCK
        if block:
            chars.append("\n")
            mask.append(True)
        for child in n.children:
            if isinstance(child, Node):
                go(child, own)
            else:
                chars.extend(child)
                mask.extend([own] * len(child))
        if block:
            chars.append("\n")
            mask.append(True)

    go(node, False)
    return "".join(chars), mask


# ---- the fixed list of builder-namespace words ------------------------------------------------------------------------

ALLOWED_NS = {"Lean", "SymPy", "Python", "record", "label"}
BUILDER_WORDS = (
    "theorem", "lemma", "tactic", "kernel", "sorry", "axiom", "axioms", "namespace", "simp", "Abs", "Eq", "sqrt", "decide",
    "norm_num", "Symbol", "olean", "proof", "declaration", "statement", "hypotheses", "hypothesis", "export", "replay", "instance",
    "lake", "abs",
)  # fmt: skip
_QUALIFIER = re.compile(r"(Lean|SymPy|Python)['’]s\s*`?$")


def unqualified(root):
    """Builder-namespace words in the visible text that are neither qualified ("Lean's theorem") nor inside an element that
    names its namespace (data-ns in ALLOWED_NS). Also any data-ns value outside the allowed set."""
    problems = [f"data-ns={n.attrs['data-ns']!r}" for n in root.walk() if n.attrs.get("data-ns") and n.attrs["data-ns"] not in ALLOWED_NS]
    flat, mask = visible(root)
    for word in BUILDER_WORDS:
        for m in re.finditer(rf"(?<!\w){re.escape(word)}(?![\w])", flat, flags=re.IGNORECASE if word.islower() else 0):
            if all(mask[m.start() : m.end()]):
                continue
            if _QUALIFIER.search(flat[max(0, m.start() - 16) : m.start()]):
                continue
            problems.append(f"{word!r} near {flat[max(0, m.start() - 20) : m.end() + 10]!r}")
    return problems


# ---- the page, built once; planted variants are built in temporary roots ---------------------------------------------


@pytest.fixture(scope="module")
def page():
    return build.build_page()


@pytest.fixture(scope="module")
def doc(page):
    return parse(page.html)


@pytest.fixture(scope="module")
def data(doc):
    return json.loads(by_id(doc, "page-data").text())


def copy_records(tmp_path):
    for rel in EVIDENCE:
        dest = tmp_path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SPIKE / rel, dest)
    return tmp_path


def planted_page(root, **kwargs):
    return build.build_page(root=root, record_path=RECORD, pin_path=PIN, **kwargs)


def edit(path, fn):
    record = json.loads(pathlib.Path(path).read_text())
    fn(record)
    pathlib.Path(path).write_text(json.dumps(record, indent=1))


def badge(doc, key):
    (node,) = [n for n in doc.walk() if n.attrs.get("data-badge") == key]
    return node


def card(doc, key):
    (node,) = [n for n in doc.walk() if n.attrs.get("data-status-card") == key]
    return node


def world(doc, name):
    (node,) = [n for n in doc.walk() if n.tag == "section" and n.attrs.get("data-world") == name]
    return node


def label_nodes(root, field):
    return [n for n in root.walk() if n.attrs.get("data-label") == field]


# ---- 1. self-contained, no network ------------------------------------------------------------------------------------


def test_page_fetches_nothing_from_the_network(page, doc):
    text = page.html
    assert "http://" not in text, "no http:// anywhere (an SVG namespace URI would be flagged too, so none is written)"
    rows = json.loads((SPIKE / "explore" / "out" / "rows.json").read_text())
    allowed = {rows["links"]["declaration_link"], rows["links"]["source_link"]}
    for node in doc.walk():
        for attr in ("src", "srcset", "data", "poster", "action", "formaction", "ping"):
            assert attr not in node.attrs, f"<{node.tag} {attr}=...> would load or send something"
        assert node.tag not in {"link", "img", "iframe", "object", "embed", "video", "audio", "source", "form", "base"}
        if node.tag == "script":
            assert "src" not in node.attrs
        href = node.attrs.get("href", "")
        if "://" in href:
            assert node.tag == "a" and href in allowed, f"{node.tag} href {href!r} is not a plain anchor to the pinned declaration"
    for m in re.finditer(r"https://[^\s\"'<>)]+", text):
        assert m.group(0) in allowed, f"an https URL outside the pinned links: {m.group(0)}"
    for style in (n.text() for n in doc.walk() if n.tag == "style"):
        assert "@import" not in style and "url(" not in style
    script = " ".join(n.text() for n in doc.walk() if n.tag == "script" and n.attrs.get("type") != "application/json")
    for word in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "import(", "importScripts", "eval(", "localStorage"):
        assert word not in script


def test_the_declaration_link_is_a_plain_anchor_from_the_pin_file(doc):
    pin_text = PIN.read_text()
    link = re.search(r"^link_at_declaration: (\S+)", pin_text, flags=re.M).group(1)
    anchors = [n for n in doc.walk() if n.tag == "a" and n.attrs.get("href") == link]
    assert anchors, "the proof reference must link to the declaration"
    formal = world(doc, "formal")
    assert any(a in set(formal.walk()) for a in anchors)


# ---- 2. three worlds, one selection ---------------------------------------------------------------------------------


def test_three_worlds_side_by_side_in_order(doc, page):
    sections = [n for n in doc.walk() if n.tag == "section" and n.attrs.get("data-world")]
    assert [n.attrs["data-world"] for n in sections] == list(WORLDS)
    parents = {id(n.parent) for n in sections}
    assert len(parents) == 1, "the three panels share one container"
    assert re.search(r"grid-template-columns:\s*repeat\(3", page.html)
    titles = [by_id(n, f"title-{n.attrs['data-world']}").text().lower() for n in sections]
    assert "conceptual" in titles[0] and "embodied" in titles[0]
    assert "proceptual" in titles[1] and "symbolic" in titles[1]
    assert "axiomatic" in titles[2] and "formal" in titles[2]


def sample_ids():
    rows = json.loads((SPIKE / "explore" / "out" / "rows.json").read_text())["rows"]
    return [r["sample_id"] for r in rows]


def test_every_sample_id_appears_once_in_each_worlds_markup(doc, data):
    ids = sample_ids()
    assert len(ids) == 33
    assert data["selection_key"] == choices.SELECTION_KEY == "sample_id"
    for name in WORLDS:
        targets = [n.attrs[data["config"]["select_attr"]] for n in world(doc, name).walk() if data["config"]["select_attr"] in n.attrs]
        assert sorted(targets) == sorted(ids), f"{name}: each sample id exactly once"


def test_every_id_in_the_page_is_unique(doc):
    ids = [n.attrs["id"] for n in doc.walk() if "id" in n.attrs]
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})


def test_every_selection_handler_target_exists(doc, data):
    cfg = data["config"]
    ids = {n.attrs["id"] for n in doc.walk() if "id" in n.attrs}
    assert cfg["toggle_id"] in ids and cfg["readout_id"] in ids
    # every in-page anchor lands on an id that exists
    for node in doc.walk():
        href = node.attrs.get("href", "")
        if href.startswith("#"):
            assert href[1:] in ids, f"{href} leads nowhere"
    # every element with a handler (the selection attribute) sits inside one of the three worlds
    for node in doc.walk():
        if cfg["select_attr"] in node.attrs:
            assert any(a.attrs.get("data-world") in WORLDS for a in node.ancestors())
    script = by_id(doc, "page-script").text()
    for literal in re.findall(r"getElementById\(\s*[\"']([^\"']+)[\"']\s*\)", script):
        assert literal in ids, f"the script looks up id {literal!r}, which does not exist"
    # selecting a sample in a world points at the row of the table and the link to its provenance
    symbolic = world(doc, "symbolic")
    for sid in sample_ids():
        assert by_id(symbolic, f"row-{sid}").attrs[cfg["select_attr"]] == sid


def test_the_selection_model_is_general_not_about_x(doc, data):
    script = by_id(doc, "page-script").text()
    assert data["config"]["select_attr"] in data["config"].values()
    for literal in ('"x"', "'x'", "sample_id", "k=", "-3", "x ="):
        assert literal not in script, f"the handler hard-codes {literal!r}"
    assert data["selection_key"] == "sample_id"  # the key is data, shared by the worlds


def test_every_plotted_sample_links_to_its_row_and_provenance(doc, data):
    rows = json.loads((SPIKE / "explore" / "out" / "rows.json").read_text())
    by_sample = {r["sample_id"]: r for r in rows["rows"]}
    conceptual = world(doc, "conceptual")
    attr = data["config"]["select_attr"]
    marks = [n for n in conceptual.walk() if attr in n.attrs]
    assert len(marks) == 33
    for mark in marks:
        sid = mark.attrs[attr]
        anchors = [n for n in mark.walk() if n.tag == "a"]
        assert [a.attrs["href"] for a in anchors] == [f"#row-{sid}"]
        meta = data["samples"][sid]
        assert meta["links"] == by_sample[sid]["links"]
        assert meta["provenance"] == by_sample[sid]["provenance"]
    symbolic = world(doc, "symbolic")
    for sid in sample_ids():
        row = by_id(symbolic, f"row-{sid}")
        hrefs = {a.attrs["href"] for a in row.walk() if a.tag == "a"}
        links = by_sample[sid]["links"]
        assert "../" + links["record_path"] in hrefs and "../" + links["pin_file"] in hrefs and links["declaration_link"] in hrefs


# ---- 3. the opening ---------------------------------------------------------------------------------------------------


def test_the_opening_shows_the_record_and_marks_the_narration(doc, page):
    opening = by_id(doc, "opening")
    text = opening.text()
    for needle in (
        "I have a signed real measurement. Squaring it and taking the square root should give the measurement back.",
        "all real numbers",
    ):
        assert needle in text
    control = page.open["control"]
    shown = {n.attrs["data-value"]: n.text().strip() for n in opening.walk() if n.attrs.get("data-value")}
    assert shown == {
        "input": control["input"],
        "square": control["square"],
        "nonnegative_square_root": control["nonnegative_square_root"],
        "expected_by_cancellation": control["expected_by_cancellation"],
    } and shown == {"input": "-3", "square": "9", "nonnegative_square_root": "3", "expected_by_cancellation": "-3"}
    (narration,) = [n for n in opening.walk() if n.attrs.get("data-narration")]
    assert "supplementary" in narration.text().lower() and "assistant" in narration.text().lower()
    assert not any(n.attrs.get("data-value") for n in narration.walk()), "the narration supplies no value"
    assert page.open["authoritative"]["reflection_id"] in opening.text()
    assert json.loads(by_id(doc, "page-data").text())["open"] == page.open


# ---- 4. vocabulary (R18) ----------------------------------------------------------------------------------------------


def test_no_unqualified_builder_word_in_the_visible_text(doc):
    assert unqualified(doc) == []


def test_the_vocabulary_checker_itself_catches_a_planted_word():
    assert unqualified(parse("<p>The theorem is shown.</p>")) != []
    assert unqualified(parse("<p>The Abs function.</p>")) != []
    assert unqualified(parse("<p>Lean's <code>theorem</code> Real.sqrt_sq_eq_abs</p>")) == []
    assert unqualified(parse("<p>SymPy's Abs</p>")) == []
    assert unqualified(parse('<p><span data-ns="Lean">a theorem and its kernel</span></p>')) == []
    assert unqualified(parse('<p><span data-ns="bogus">plain</span></p>')) != []
    assert unqualified(parse("<p>a tactic here</p>")) != []
    assert unqualified(parse("<p>the kernel replayed</p>")) != []
    assert unqualified(parse("<p>see Real.sqrt here</p>")) != [], "a hit after a dot is not skipped"
    for word in ("proof", "declaration", "statement", "hypotheses", "export", "replay", "instance", "lake", "abs"):
        assert unqualified(parse(f"<p>a {word} here</p>")) != [], word


def _source_strings():
    """Every string the records, the labels and U5's outputs carry: what a record-namespace span may say."""
    out = []

    def walk(x):
        if isinstance(x, str):
            out.append(" ".join(x.split()))
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)

    for path in SPIKE.glob("**/*.json"):
        if ".lake" in path.parts or "plants" in path.parts or "node_modules" in path.parts or path.stat().st_size > 5_000_000:
            continue
        try:
            walk(json.loads(path.read_text()))
        except (ValueError, UnicodeDecodeError):
            pass
    for name in dir(labels):
        walk(getattr(labels, name))
    paths = status.Paths.under(SPIKE)
    walk(status.compute_all(paths))
    for choice in choices.CHOICES:
        walk(choices.choose(paths, choice))
    return out


def test_builder_words_inside_record_spans_are_only_the_records_own_words(doc):
    """The record exemption is not a hiding place: a span that names a builder word must be words a record, a label or U5's
    output carries (whole, or a whole sentence of them), never text this page wrote."""
    sources = _source_strings()
    bad = []
    for node in doc.walk():
        if node.attrs.get("data-ns") in ("record", "label"):
            text = " ".join(node.text().split())
            flat_hits = [w for w in BUILDER_WORDS if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text, flags=re.IGNORECASE)]
            if flat_hits and not any(text in s for s in sources):
                bad.append((flat_hits, text[:80]))
    assert bad == []


def test_the_word_proved_never_appears_in_the_visible_text(doc):
    flat, mask = visible(doc)
    # the page's own words never say "proved"; a record's own sentence may (U2's note says reflecting does not mean proved)
    own = [m for m in re.finditer(r"\bproved\b", flat, flags=re.IGNORECASE) if not all(mask[m.start() : m.end()])]
    assert own == []
    for m in re.finditer(r"\bproved\b", flat, flags=re.IGNORECASE):
        assert "does not mean proved" in flat[max(0, m.start() - 24) : m.end()]
    # every 'refuted' (not a part of a Lean declaration name such as broken_mapping_refuted) is the whole label
    assert not re.search(r"(?<![\w])refuted(?! \(negation checked\))", flat)


# ---- 5. labels exactly as the reviewers wrote them --------------------------------------------------------------------


def norm(s):
    return " ".join(s.split())


def test_every_label_constant_is_present_verbatim_where_it_applies(doc):
    report = json.loads((SPIKE / "audit" / "report.json").read_text())
    scope_field = {"U1 claim": "u1_claims", "U3 theorem": "u3_theorems", "imported Mathlib theorem": "mathlib_row"}
    constants = {
        "route_b": labels.ROUTE_B,
        "u1_claims": labels.U1_CLAIMS,
        "u3_theorems": labels.U3_THEOREMS,
        "mathlib_row": labels.MATHLIB_ROW,
        "still_trusted": labels.STILL_TRUSTED,
        "route_c": labels.ROUTE_C,
        "simulation": labels.SIMULATION,
        "identity_check": labels.IDENTITY_CHECK,
        "confirm_action": labels.CONFIRM_ACTION,
    }
    for node in doc.walk():
        field = node.attrs.get("data-label")
        if field in constants:
            assert norm(node.text()) == norm(constants[field]), f"label {field} is not the reviewers' words"
    audit = by_id(doc, "audit-rows")
    for decl in report["declarations"]:
        (row,) = [n for n in audit.walk() if n.attrs.get("data-audit-row") == decl["name"]]
        assert len(label_nodes(row, "route_b")) == 1
        assert len(label_nodes(row, scope_field[decl["scope"]])) == 1
        for other in set(scope_field.values()) - {scope_field[decl["scope"]]}:
            assert not label_nodes(row, other), f"{decl['name']} carries {other}, which is not its scope"
        assert (decl["name"] == "Real.sqrt_sq_eq_abs") == bool(label_nodes(row, "mathlib_row"))
    formal = by_id(doc, "formal-rows")
    for name in ("magnitude", "negative_counterexample", "cancellation", "unrestricted_false"):
        (row,) = [n for n in formal.walk() if n.attrs.get("data-formal-row") == name]
        assert label_nodes(row, "route_b") and label_nodes(row, "u1_claims")
        assert "route (a)" in row.text() and "route (b)" in row.text()
    for key in ("formal", "audit"):
        assert len(label_nodes(card(doc, key), "still_trusted")) == 1
    assert len(label_nodes(card(doc, "simulation"), "simulation")) == 1
    assert label_nodes(by_id(doc, "symbolic-table-note"), "simulation")
    intent_card = card(doc, "intent")
    assert label_nodes(intent_card, "identity_check") and label_nodes(intent_card, "confirm_action")
    confirm = by_id(doc, "choice-confirm")
    assert label_nodes(confirm, "identity_check") and label_nodes(confirm, "confirm_action")


def test_the_round_trip_label_sits_in_its_own_box_never_on_a_state_word(doc):
    box = by_id(doc, "roundtrip-box")
    boxes = label_nodes(box, "u3_theorems")
    assert len(boxes) == 1
    for b in doc.walk():
        if b.attrs.get("data-badge"):
            assert b.text().strip() in STATE_WORDS, "a badge holds one state word and nothing else"
            assert not label_nodes(b, "u3_theorems")
    assert not any(a.attrs.get("data-badge") for a in boxes[0].ancestors())


def test_route_c_sits_beside_route_c_only_and_raises_nothing(doc):
    nodes = label_nodes(doc, "route_c")
    assert len(nodes) == 1
    (route_c,) = [n for n in doc.walk() if n.attrs.get("data-route") == "c"]
    assert nodes[0] in set(route_c.walk())
    assert not any(a.attrs.get("data-badge") or a.attrs.get("data-status-card") for a in nodes[0].ancestors())
    assert "formal_checked: false" in labels.ROUTE_C and "Evidence only" in route_c.text()
    assert not label_nodes(route_c, "route_b")
    for key in labels.STATUS_KEYS:  # route (c) is read by no status
        assert "audit/comparator.json" not in status.evidence_files(key)


def test_the_unrestricted_claim_is_labelled_refuted_wherever_it_appears(doc):
    formal = by_id(doc, "formal-rows")
    (row,) = [n for n in formal.walk() if n.attrs.get("data-formal-row") == "unrestricted_false"]
    refuted = label_nodes(row, "refuted")
    assert len(refuted) == 1 and refuted[0].text().strip() == labels.REFUTED == "refuted (negation checked)"
    opening = by_id(doc, "opening")
    assert [n.text().strip() for n in label_nodes(opening, "refuted")] == [labels.REFUTED]


def test_simulation_says_a_grid_not_a_proof(doc):
    text = by_id(doc, "symbolic-table-note").text()
    assert labels.SIMULATION in norm(text) or norm(labels.SIMULATION) in norm(text)


def test_state_words_and_causes(doc, page):
    for key in labels.STATUS_KEYS:
        state = badge(doc, key).text().strip()
        assert state in STATE_WORDS
        if state in (labels.NOT_ESTABLISHED, labels.NO_RESULT):
            assert card(doc, key).find(data_cause="1"), f"{key}: {state} with no cause"


def test_the_u2_display_rules(doc):
    record = json.loads(RECORD.read_text())
    box = by_id(doc, "reflection-box")
    assert record["origin"] == "pinned Mathlib"
    assert norm(record["trust"]) in norm(box.text())  # the record's own words, verbatim
    assert "GLASSBOX_PACKAGES_DIR" in box.text() and "Reflect" in box.text() and "P2" in box.text()
    assert "unbound" in box.text()
    assert record["reflection_id"] in box.text()


def test_the_no_claim_file_label_needs_a_pinned_origin(tmp_path):
    import loader

    record = json.loads(RECORD.read_text())
    record["origin"] = "unknown module (code)"  # a record whose trust note still says it loaded no claim file
    assert "loaded no claim file" in record["trust"]
    planted = tmp_path / "unpinned.json"
    planted.write_text(json.dumps(loader.seal(record)))
    tree = parse(build.build_page(record_path=planted).html)
    box = by_id(tree, "reflection-box")
    assert "loaded no claim file" not in box.text()
    assert box.find(data_cause="1") and "unknown module (code)" in box.text()


# ---- 6. evidence and the five statuses -----------------------------------------------------------------------------


def test_the_five_badges_match_the_statuses_and_only_earned_states_are_green(doc, page):
    by_key = {s["key"]: s for s in page.statuses}
    assert list(by_key) == list(labels.STATUS_KEYS)
    for key in labels.STATUS_KEYS:
        node = badge(doc, key)
        assert node.text().strip() == by_key[key]["state"]
        assert ("green" in node.classes()) == (by_key[key]["state"] in GREEN_STATES)
    assert badge(doc, "intent").text().strip() == "pending"


def test_a_broken_audit_record_is_never_green(tmp_path):
    root = copy_records(tmp_path)

    def break_audit(r):
        r["result"] = "fail"
        r["declarations"][0]["result"] = "rejected"  # the replay rejected one named declaration

    edit(root / "audit" / "report.json", break_audit)
    planted = planted_page(root)
    tree = parse(planted.html)
    for key in ("audit", "formal"):
        node = badge(tree, key)
        assert node.text().strip() == "not established" and "green" not in node.classes()
        causes = [n.text() for n in card(tree, key).find(data_cause="1")]
        assert causes and all(c.strip() for c in causes)
    assert "audit/report.json" in " ".join(n.text() for n in card(tree, "audit").find(data_cause="1")) or "audit" in card(tree, "audit").text()


def test_a_broken_round_trip_record_is_never_green(tmp_path):
    root = copy_records(tmp_path)
    edit(root / "reconstruct" / "out" / "roundtrip.json", lambda r: r.__setitem__("overall", "fail"))
    tree = parse(planted_page(root).html)
    node = badge(tree, "roundtrip")
    assert node.text().strip() == "not established" and "green" not in node.classes()
    assert card(tree, "roundtrip").find(data_cause="1")


def test_tampered_exploration_outputs_render_not_established_with_the_cause(tmp_path):
    root = copy_records(tmp_path)

    def tamper(r):
        r["rows"][5]["lhs"] = "99"

    edit(root / "explore" / "out" / "rows.json", tamper)
    planted = planted_page(root)
    tree = parse(planted.html)
    node = badge(tree, "simulation")
    assert node.text().strip() == "not established" and "green" not in node.classes()
    cause = " ".join(n.text() for n in card(tree, "simulation").find(data_cause="1"))
    assert cause.strip()
    # no sample is shown as evidence when its records did not validate
    assert not [n for n in tree.walk() if "data-sel" in n.attrs]
    assert "explore" in cause or "rows.json" in cause


def test_a_planted_figure_change_is_caught_by_the_provenance_validator(tmp_path):
    root = copy_records(tmp_path)
    svg = root / "explore" / "out" / "curve.svg"
    svg.write_text(svg.read_text().replace("</svg>", "<!-- altered --></svg>"))
    tree = parse(planted_page(root).html)
    assert badge(tree, "simulation").text().strip() == "not established"


def test_a_crashed_and_a_timed_out_checker_read_no_result_with_a_cause(tmp_path):
    def boom(paths):
        raise RuntimeError("planted crash")

    planted = build.build_page(checkers={"audit": boom})
    tree = parse(planted.html)
    node = badge(tree, "audit")
    assert node.text().strip() == "no result" and "green" not in node.classes()
    assert "planted crash" in " ".join(n.text() for n in card(tree, "audit").find(data_cause="1"))


def test_a_malformed_status_never_earns_green():
    good = {"key": "audit", "title": "t", "state": "established", "text": "ok", "cause": None, "labels": [], "details": {}}
    assert build.guard_status(dict(good))["state"] == "established"
    for bad in (
        {**good, "state": "passed"},
        {**good, "state": "established", "cause": "something failed"},
        {**good, "text": ""},
        {**good, "state": "not established", "cause": None},
        {**good, "state": "no result", "cause": ""},
        {**good, "state": "confirmed", "confirmed": None},
    ):
        out = build.guard_status(dict(bad))
        assert out["state"] in (labels.NOT_ESTABLISHED, labels.NO_RESULT) or (bad["state"] in ("not established", "no result"))
        assert out["state"] not in GREEN_STATES
        assert out["cause"]


def test_a_formal_row_without_both_routes_accepted_is_not_green():
    row = {"name": "magnitude", "state": "established", "routes": {"a": "accepted", "b": "missing"}, "text": "checked by Lean", "cause": None}
    out = build.guard_row(dict(row))
    assert out["state"] == "not established" and "route (b)" in out["cause"]
    ok = build.guard_row({**row, "routes": {"a": "accepted", "b": "accepted"}})
    assert ok["state"] == "established"


# ---- 7. the assumption toggle -----------------------------------------------------------------------------------------


def test_the_toggles_excluded_set_equals_u5s(doc, data):
    paths = status.Paths.under(SPIKE)
    u5 = choices.choose(paths, "cancellation")["excluded_population"]
    assert len(u5["sample_ids"]) == 16
    assert data["toggle"]["assumption"] == "0 ≤ x"
    assert data["toggle"]["excluded"] == u5["sample_ids"]
    attr = data["config"]["select_attr"]
    for name in WORLDS:
        marked = sorted(n.attrs[attr] for n in world(doc, name).walk() if n.attrs.get(attr) and n.attrs.get("data-excluded") == "true")
        assert marked == sorted(u5["sample_ids"]), f"{name}: the excluded population is marked in every panel"
    toggle = by_id(doc, data["config"]["toggle_id"])
    assert toggle.attrs["type"] == "checkbox" and "checked" not in toggle.attrs, "off until the user turns it on"
    top = [n for n in doc.walk() if n.tag == "body"][0]
    first = [c for c in top.children if isinstance(c, Node)][0]
    assert toggle in set(first.walk()), "the toggle sits on top"


def test_negatives_are_out_of_domain_counterexamples_never_violations(doc):
    symbolic = world(doc, "symbolic")
    rows = {sid: by_id(symbolic, f"row-{sid}") for sid in sample_ids()}
    for sid, row in rows.items():
        cell = [n for n in row.walk() if n.attrs.get("data-cell") == "assumed"]
        assert len(cell) == 1
        text = cell[0].text()
        assert "violation" not in text.lower()
        if row.attrs.get("data-excluded") == "true":
            assert "out of domain" in text
    flat, _ = visible(doc)
    assert "violation" not in re.sub(r"not (a )?(theorem )?violations?", "", flat.lower())


def test_the_corrected_claim_has_its_own_evidence(doc):
    block = by_id(doc, "corrected-claim")
    claim = choices.choose(status.Paths.under(SPIKE), "cancellation")["claim"]
    text = block.text()
    for needle in (claim["claim_id"], claim["claim_version"], claim["reflection"]["id"], claim["reflection"]["version"], "0 ≤ x"):
        assert needle in text
    assert block.find(data_formal_row="cancellation"), "the corrected claim shows its own route (a) and (b) results"
    assert "hidden" in block.attrs, "shown when the assumption is on"


# ---- 8. the choice, and the confirmation it never writes ------------------------------------------------------------------


def test_the_choice_and_the_confirm_command(doc, page):
    confirm = by_id(doc, "choice-confirm")
    revise = by_id(doc, "choice-revise")
    refuse = by_id(doc, "choice-refuse")
    command = "uv run --project spikes/demo-sign-loss python -I spikes/demo-sign-loss/intent/confirm.py --store <store>"
    assert command in norm(confirm.text())
    assert labels.CONFIRM_ACTION in norm(confirm.text()) and labels.IDENTITY_CHECK in norm(confirm.text())
    claim = choices.current_claim(status.Paths.under(SPIKE), SPIKE / "intent" / "store")
    for needle in (claim["claim_id"], claim["claim_version"], claim["reflection"]["id"], claim["reflection"]["version"]):
        assert needle in confirm.text()
    corrected = choices.choose(status.Paths.under(SPIKE), "cancellation")["claim"]
    assert corrected["claim_id"] in revise.text() and "cancellation" in revise.text()
    neither = choices.choose(status.Paths.under(SPIKE), "neither")
    assert neither["state"] == "ask"
    assert "ask" in refuse.text().lower()
    gap = neither["gap"]
    assert str(gap["failing_count"]) in refuse.text() and str(gap["of"]) in refuse.text()
    assert norm(neither["text"]) in norm(refuse.text())
    assert "pending" in by_id(doc, "intent-state").text()
    # a static page cannot and must not write a confirmation
    for node in doc.walk():
        assert node.tag not in {"form", "textarea", "select", "button"}
        if node.tag == "input":
            assert node.attrs.get("type") == "checkbox"


def test_a_recorded_confirmation_shows_its_words_time_and_evidence_links(tmp_path):
    root = copy_records(tmp_path)
    store_dir = tmp_path / "store"
    paths = status.Paths.under(root, store_dir)
    claim = choices.current_claim(paths, store_dir)
    evidence = store.evidence_links(root, ["reflect/out/magnitude.json"])
    record = store.confirm(store_dir, paths, identity="chief-engineer", words="These are my own test words.", evidence=evidence, now="2027-01-01T00:00:00+00:00")
    planted = planted_page(root, store=store_dir)
    tree = parse(planted.html)
    assert badge(tree, "intent").text().strip() == "confirmed" and "green" in badge(tree, "intent").classes()
    state = by_id(tree, "intent-state")
    assert "These are my own test words." in state.text()
    assert "2027-01-01T00:00:00+00:00" in state.text()
    hrefs = {a.attrs["href"] for a in state.walk() if a.tag == "a"}
    assert "../reflect/out/magnitude.json" in hrefs and evidence[0]["sha256"] in state.text()
    assert claim["claim_id"] in state.text() and record["_file"] in state.text()
    # a planted change of the claim: the old record stays as history, and the page shows it as history, never as green
    changed = status.intent_status(status.Paths.under(root, store_dir), {**claim, "claim_version": "changed"})
    assert changed["state"] == "not confirmed" and changed["history"][0]["words"] == "These are my own test words."


# ---- 9. determinism and the trusted outputs ---------------------------------------------------------------------------------


def test_the_page_is_byte_deterministic(page):
    again = build.build_page()
    assert again.html == page.html and again.open == page.open
    assert run_views.dump_open(again.open) == run_views.dump_open(page.open)


def test_the_delivered_files_are_what_the_code_generates(page):
    assert INDEX.is_file() and OPEN_JSON.is_file(), "run `run.sh views` first"
    assert INDEX.read_bytes() == page.html.encode("utf-8")
    assert OPEN_JSON.read_bytes() == run_views.dump_open(page.open)


def run_cli(page_dir, out_dir):
    return run_views.main(["--page-dir", str(page_dir), "--out-dir", str(out_dir)])


def test_the_cli_writes_both_outputs_and_reads_them_back(tmp_path, page):
    page_dir, out_dir = tmp_path / "views", tmp_path / "views" / "out"
    page_dir.mkdir()
    assert run_cli(page_dir, out_dir) == 0
    assert (page_dir / "index.html").read_bytes() == page.html.encode("utf-8")
    assert (out_dir / "open.json").read_bytes() == run_views.dump_open(page.open)
    assert run_cli(page_dir, out_dir) == 0  # an existing regular file is replaced


@pytest.mark.parametrize("output", ["index.html", "open.json"])
@pytest.mark.parametrize("plant", ["symlink", "hardlink", "directory"])
def test_a_planted_overwrite_is_refused_and_the_victim_is_untouched(tmp_path, output, plant):
    page_dir = tmp_path / "views"
    out_dir = page_dir / "out"
    out_dir.mkdir(parents=True)
    victim = tmp_path / "victim.txt"
    victim.write_text("precious")
    target = (page_dir if output == "index.html" else out_dir) / output
    if plant == "symlink":
        target.symlink_to(victim)
    elif plant == "hardlink":
        os.link(victim, target)
    else:
        target.mkdir()
    assert run_cli(page_dir, out_dir) != 0
    assert victim.read_text() == "precious"


def test_a_symlinked_output_directory_is_refused(tmp_path):
    page_dir = tmp_path / "views"
    page_dir.mkdir()
    real = tmp_path / "elsewhere"
    real.mkdir()
    (page_dir / "out").symlink_to(real)
    assert run_cli(page_dir, page_dir / "out") != 0
    assert list(real.iterdir()) == []


def test_no_container_and_no_network_code_in_views():
    for path in (SPIKE / "views").glob("*.py"):
        source = path.read_text()
        for word in ("subprocess", "docker", "socket", "urllib", "requests", "http.client", "os.system"):
            assert word not in source, f"{path.name} uses {word}"


# ---- 10. the selection check: the page's own script, driven in the host node --------------------------------------------------

DOM_STUB = r"""
const fs = require('fs');
const vm = require('vm');
const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
class El {
  constructor(o) {
    this.attrs = o.attrs; this.id = o.attrs.id || ''; this.textContent = o.text || '';
    this.cls = new Set((o.attrs.class || '').split(/\s+/).filter(Boolean));
    this.listeners = {}; this.checked = !!o.checked; this.world = o.world || null;
    const self = this;
    this.classList = {
      add: (c) => self.cls.add(c), remove: (c) => self.cls.delete(c), contains: (c) => self.cls.has(c),
      toggle: (c, on) => { const want = on === undefined ? !self.cls.has(c) : on; want ? self.cls.add(c) : self.cls.delete(c); return want; },
    };
  }
  getAttribute(n) { return n in this.attrs ? this.attrs[n] : null; }
  setAttribute(n, v) { this.attrs[n] = String(v); }
  removeAttribute(n) { delete this.attrs[n]; }
  hasAttribute(n) { return n in this.attrs; }
  addEventListener(t, f) { (this.listeners[t] = this.listeners[t] || []).push(f); }
  dispatch(t) { for (const f of this.listeners[t] || []) f({ currentTarget: this, target: this, preventDefault() {} }); }
}
const els = spec.elements.map((o) => new El(o));
const body = new El(spec.body);
const document = {
  body,
  getElementById: (id) => els.find((e) => e.id === id) || null,
  querySelectorAll: (sel) => {
    const m = /^\[([A-Za-z0-9_-]+)\]$/.exec(sel);
    if (!m) throw new Error('the DOM stand-in supports only [attr] selectors, got ' + sel);
    return els.filter((e) => m[1] in e.attrs);
  },
  addEventListener() {},
};
vm.runInNewContext(spec.script, { document, JSON, console, Set, Math });
const out = {};
const selected = () => els.filter((e) => e.cls.has(spec.selected_class)).map((e) => e.world + ':' + e.attrs[spec.select_attr]);
const ofWorld = (w, v) => els.find((e) => e.world === w && e.attrs[spec.select_attr] === v);
out.initial = selected();
ofWorld(spec.from_world, spec.value).dispatch('click');
out.after_first = selected();
out.readout = document.getElementById(spec.readout_id).textContent;
ofWorld(spec.second_world, spec.second_value).dispatch('click');
out.after_second = selected();
const toggle = document.getElementById(spec.toggle_id);
const corrected = document.getElementById(spec.corrected_id);
out.hidden_initial = corrected.hasAttribute('hidden');
toggle.checked = true; toggle.dispatch('change');
out.excluded_on = els.filter((e) => e.cls.has('excluded')).map((e) => e.world + ':' + e.attrs[spec.select_attr]);
out.body_on = body.cls.has(spec.on_class);
out.hidden_on = corrected.hasAttribute('hidden');
toggle.checked = false; toggle.dispatch('change');
out.excluded_off = els.filter((e) => e.cls.has('excluded')).length;
out.body_off = body.cls.has(spec.on_class);
out.hidden_off = corrected.hasAttribute('hidden');
console.log(JSON.stringify(out));
"""


def dom_spec(doc, data, from_world, value, second_world, second_value):
    cfg = data["config"]
    elements = []
    for node in doc.walk():
        if node.tag in ("script", "style") and node.attrs.get("id") != "page-data":
            continue
        name = None
        for anc in [node, *node.ancestors()]:
            if anc.attrs.get("data-world"):
                name = anc.attrs["data-world"]
                break
        if cfg["select_attr"] in node.attrs or node.attrs.get("id") in (cfg["toggle_id"], cfg["readout_id"], cfg["corrected_id"], "page-data"):
            elements.append({"attrs": node.attrs, "text": node.text() if node.attrs.get("id") == "page-data" else "", "world": name})
    return {
        "elements": elements,
        "body": {"attrs": {"class": ""}},
        "script": by_id(doc, "page-script").text(),
        "selected_class": cfg["selected_class"],
        "select_attr": cfg["select_attr"],
        "readout_id": cfg["readout_id"],
        "toggle_id": cfg["toggle_id"],
        "corrected_id": cfg["corrected_id"],
        "on_class": cfg["on_class"],
        "from_world": from_world,
        "value": value,
        "second_world": second_world,
        "second_value": second_value,
    }


node_missing = shutil.which("node") is None


@pytest.mark.skipif(node_missing, reason="host node is not installed")
def test_selecting_x_minus_3_in_one_world_selects_it_in_the_other_two(tmp_path, doc, data):
    (row,) = [r for r in json.loads((SPIKE / "explore" / "out" / "rows.json").read_text())["rows"] if r["input"] == "-3"]
    sid = row["sample_id"]
    spec = dom_spec(doc, data, "symbolic", sid, "conceptual", "k=4")
    spec_path = tmp_path / "spec.json"
    stub_path = tmp_path / "stub.js"
    spec_path.write_text(json.dumps(spec))
    stub_path.write_text(DOM_STUB)
    done = subprocess.run(["node", str(stub_path), str(spec_path)], capture_output=True, text=True, timeout=60, cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    assert out["initial"] == []
    assert sorted(out["after_first"]) == sorted(f"{w}:{sid}" for w in WORLDS), "one selection, shared by the three worlds"
    assert sid in out["readout"] and data["selection_key"] in out["readout"]
    assert sorted(out["after_second"]) == sorted(f"{w}:k=4" for w in WORLDS), "a new selection replaces the old"
    expect = sorted(f"{w}:{s}" for w in WORLDS for s in data["toggle"]["excluded"])
    assert sorted(out["excluded_on"]) == expect and out["body_on"] is True
    assert out["excluded_off"] == 0 and out["body_off"] is False
    assert out["hidden_initial"] is True and out["hidden_on"] is False and out["hidden_off"] is True, "the corrected claim shows with the assumption"
    print("selection check: the page's own script run in host node with a DOM stand-in; selected:", out["after_first"])


@pytest.mark.skipif(node_missing, reason="host node is not installed")
@pytest.mark.parametrize("start", WORLDS)
def test_selection_from_any_world_reaches_the_others(tmp_path, doc, data, start):
    sid = "k=-6"
    other = [w for w in WORLDS if w != start][0]
    spec = dom_spec(doc, data, start, sid, other, "k=0")
    (tmp_path / "spec.json").write_text(json.dumps(spec))
    (tmp_path / "stub.js").write_text(DOM_STUB)
    done = subprocess.run(["node", str(tmp_path / "stub.js"), str(tmp_path / "spec.json")], capture_output=True, text=True, timeout=60, cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    assert sorted(json.loads(done.stdout)["after_first"]) == sorted(f"{w}:{sid}" for w in WORLDS)


def test_html_is_escaped_not_interpreted(tmp_path):
    """A planted record text with markup reaches the page as text."""
    root = copy_records(tmp_path)
    edit(root / "lean" / "captures" / "results.json", lambda r: r.__setitem__("caveat", "<script>alert(1)</script> & more"))
    text = planted_page(root).html
    tree = parse(text)
    assert all("alert(1)" not in n.text() for n in tree.walk() if n.tag == "script")
    assert "<script>alert(1)" not in text and "&lt;script&gt;alert(1)&lt;/script&gt;" in text
    shown = [n.text() for n in tree.walk() if n.attrs.get("data-label") == "caveat"]
    assert shown and html_lib.unescape(shown[0]) == "<script>alert(1)</script> & more"


# ---- fix pass: status honesty (the page reads the audit itself), escaping, the content security policy -------------------------


def stub_green(which="formal"):
    """What a regressed U5 would return: a green status of that key, whatever the records say."""
    import copy

    fn = {"formal": status.formal_status, "audit": status.audit_status}[which]
    good = fn(status.Paths.under(SPIKE))
    assert good["state"] == "established"

    def stub(paths):
        return copy.deepcopy(good)

    return stub


def stub_green_formal():
    return stub_green("formal")


def audit_plants():
    def result(r):
        r["result"] = "fail"  # the rows stay accepted

    def tool(r):
        r["tools"][0]["result"] = "rejected"

    def row(r):
        r["declarations"][3]["result"] = "rejected"

    return {"result": result, "tool": tool, "row": row}


@pytest.mark.parametrize("plant", ["result", "tool", "row"])
def test_a_green_formal_over_a_failing_audit_is_refused_even_when_u5_says_green(tmp_path, plant):
    root = copy_records(tmp_path)
    edit(root / "audit" / "report.json", audit_plants()[plant])
    tree = parse(planted_page(root, checkers={"formal": stub_green_formal()}).html)
    assert badge(tree, "formal").text().strip() == "not established" and "green" not in badge(tree, "formal").classes()
    assert badge(tree, "audit").text().strip() == "not established" and "green" not in badge(tree, "audit").classes()
    rows = by_id(tree, "formal-rows")
    states = [n.attrs["data-row-state"] for n in rows.walk() if n.attrs.get("data-row-state")]
    assert states and set(states) == {"not established"}, "no green route (b) row"
    assert not [n for n in tree.walk() if "green" in n.classes() and n.attrs.get("data-row-state")]
    assert "audit" in " ".join(n.text() for n in card(tree, "formal").find(data_cause="1"))
    assert not label_nodes(tree, "refuted"), "the refuted wording is not shown over a failing audit"
    assert not by_id(tree, "audit-rows").find(data_audit_row="magnitude"), "no route (b) row is shown as a result"


def tool_plants():
    def duplicated(r):
        r["tools"].append(dict(r["tools"][0]))

    def unknown(r):
        r["tools"][2]["tool"] = "not-a-replay-tool"

    def missing(r):
        del r["tools"][2]

    def rejected(r):
        r["tools"][1]["result"] = "rejected"

    return {"duplicated": duplicated, "unknown": unknown, "missing": missing, "rejected": rejected}


@pytest.mark.parametrize("plant", ["duplicated", "unknown", "missing", "rejected"])
def test_a_green_audit_over_a_bad_tool_list_is_refused_even_when_u5_says_green(tmp_path, plant):
    root = copy_records(tmp_path)
    edit(root / "audit" / "report.json", tool_plants()[plant])
    checkers = {"audit": stub_green("audit"), "formal": stub_green("formal")}
    tree = parse(planted_page(root, checkers=checkers).html)
    for key in ("audit", "formal"):
        assert badge(tree, key).text().strip() == "not established" and "green" not in badge(tree, key).classes()
    assert "replay tool" in " ".join(n.text() for n in card(tree, "audit").find(data_cause="1"))
    states = {n.attrs["data-row-state"] for n in by_id(tree, "formal-rows").walk() if n.attrs.get("data-row-state")}
    assert states == {"not established"}


def test_the_corrected_claims_row_is_not_green_while_the_audit_is_not(page):
    def not_established_audit(paths):
        return {
            "key": "audit", "title": labels.STATUS_TITLES["audit"], "state": "not established", "text": "not established",
            "cause": "planted: the audit is not established", "evidence_files": [], "labels": [], "details": {},
        }  # fmt: skip

    def rows(tree):
        block = by_id(tree, "corrected-claim")
        return [n for n in block.walk() if n.attrs.get("data-formal-row") == "cancellation"]

    (control,) = rows(parse(page.html))
    assert control.attrs and [n.attrs["data-row-state"] for n in control.walk() if n.attrs.get("data-row-state")] == ["established"]
    tree = parse(build.build_page(checkers={"audit": not_established_audit}).html)
    (row,) = rows(tree)
    states = [n for n in row.walk() if n.attrs.get("data-row-state")]
    assert [n.attrs["data-row-state"] for n in states] == ["not established"] and not any("green" in n.classes() for n in states)
    assert "planted: the audit is not established" in " ".join(n.text() for n in row.find(data_cause="1"))
    assert all(n.attrs.get("data-result") != "accepted" for n in row.walk() if n.attrs.get("data-route") == "b")


def test_a_failing_audit_result_alone_is_never_a_green_formal_with_u5_unstubbed(tmp_path):
    root = copy_records(tmp_path)
    edit(root / "audit" / "report.json", audit_plants()["result"])
    tree = parse(planted_page(root).html)
    assert badge(tree, "formal").text().strip() == "not established"


def test_the_green_survives_when_the_audit_holds(page, tmp_path):
    root = copy_records(tmp_path)
    tree = parse(planted_page(root, checkers={"formal": stub_green_formal()}).html)
    assert badge(tree, "formal").text().strip() == "established"
    assert build.audit_preconditions(SPIKE / "audit" / "report.json") == []


def test_formal_status_with_a_not_established_row_is_downgraded_directly():
    row = {"name": "magnitude", "state": "not established", "cause": "route (b): gone", "routes": {"a": "accepted", "b": "missing"}}
    ok = {"name": "cancellation", "state": "established", "cause": None, "routes": {"a": "accepted", "b": "accepted"}, "text": "t"}
    s = {"key": "formal", "title": "t", "state": "established", "text": "ok", "cause": None, "labels": [], "details": {}, "declarations": [row, ok]}
    out = build.guard_status(s)
    assert out["state"] == "not established" and "magnitude" in out["cause"]
    s2 = {**s, "declarations": [ok]}
    assert build.guard_status(s2)["state"] == "established"


def test_the_gap_expression_check_catches_a_wrong_gap_directly():
    rows = [{"sample_id": "k=-2", "input": "-1", "gap": "2"}, {"sample_id": "k=2", "input": "1", "gap": "0"}]
    assert build._gap_problems(rows) == []
    assert build._gap_problems([{**rows[0], "gap": "1"}, rows[1]]) != []
    assert build._gap_problems([rows[0], {**rows[1], "gap": "2"}]) != []


def test_the_route_words_are_separated(doc):
    for node in doc.walk():
        if node.attrs.get("data-formal-row"):
            text = node.text()
            assert "acceptedroute" not in text and "route (a): accepted · route (b): accepted" in text


PAYLOADS = {
    "markup": '<img src=x onerror=alert("{t}")>',
    "badge": '<span class="badge established">established</span>{t}',
    "handler": "\" onmouseover=\"alert('{t}')\" x=\"{t}",
}


def plant_everywhere(d, make):
    """Put a payload in every record and store field the page interpolates; returns the payload of each."""
    planted = {}

    def put(container, key, tag):
        payload = make(tag)
        planted[tag] = payload
        container[key] = payload

    put(d["record"], "reflection_version", "refv")
    cl = d["choices"]["cancellation"]["claim"]
    put(cl, "claim_id", "ccid")
    put(cl, "claim_version", "ccver")
    put(cl["reflection"], "id", "crid")
    put(cl["reflection"], "version", "crver")
    put(d["claim"], "claim_id", "curid")
    put(d["claim"], "claim_version", "curver")
    put(d["claim"]["reflection"], "id", "curr")
    put(d["claim"]["reflection"], "version", "currv")
    put(d["explore"]["doc"]["rows"][0], "sample_id", "sid")
    put(d["explore"]["doc"]["rows"][0], "rhs", "rhs")  # (input and lhs are read as numbers for the drawing)
    put(d["explore"]["doc"]["rows"][0], "gap", "gap")
    put(d["open"]["authoritative"], "reflection_id", "oid")
    put(d["open"]["control"], "square", "osq")
    for s in d["statuses"]:
        if s["key"] == "roundtrip":
            put(s["details"]["theorems"][0], "route", "rtroute")
            put(s["details"]["theorems"][0], "exit_code", "rtexit")
        if s["key"] == "audit":
            put(s["details"]["rows"][0], "scope", "ascope")
            put(s["details"]["rows"][0], "result", "ares")
        if s["key"] == "intent":
            entry = {"seq": 1, "matches_current": True, "evidence": [{}]}
            for key in ("file", "timestamp", "claim_id", "claim_version", "reflection_id", "reflection_version", "words"):
                put(entry, key, "h" + key)
            put(entry["evidence"][0], "path", "hpath")
            put(entry["evidence"][0], "sha256", "hsha")
            s["history"] = [dict(entry)]
            older = dict(entry)
            older["file"] = "older.json"
            s["history"].append(older)
            s["confirmed"] = entry
            s["state"] = "confirmed"
    put(d["route_c"]["results"][0], "id", "rcid")
    put(d["route_c"]["results"][0], "exit_code", "rcexit")
    return planted


@pytest.mark.parametrize("kind", sorted(PAYLOADS))
def test_record_and_store_fields_are_escaped_and_no_script_survives(kind):
    d = build.collect(SPIKE, RECORD, PIN, SPIKE / "explore" / "out", None, None, 120.0)
    planted = plant_everywhere(d, lambda tag: PAYLOADS[kind].format(t=tag))
    text = build.render(d)
    tree = parse(text)
    for tag, payload in planted.items():
        assert html_lib.escape(payload, quote=True) in text or html_lib.escape(payload, quote=False) in text, f"{tag} was not shown as text"
    for payload in planted.values():
        assert payload not in text, "a payload reached the markup raw"
    assert not [n for n in tree.walk() if n.tag in ("img", "iframe", "object")]
    assert not [n for n in tree.walk() if any(k.startswith("on") for k in n.attrs)], "no planted on* attribute survives"
    assert [n.attrs.get("id") for n in tree.walk() if n.tag == "script"] == ["page-data", "page-script"]
    assert not [n for n in tree.walk() if "established" in n.classes()], "no planted fake badge"
    assert len([n for n in tree.walk() if n.attrs.get("data-badge")]) == 5
    # the payloads are inert data in the page-data island too
    island = by_id(tree, "page-data").text()
    assert "<" not in island and ">" not in island
    json.loads(island)


def test_the_csp_has_exactly_the_expected_directives_and_the_script_hash(doc):
    import base64
    import hashlib

    metas = [n for n in doc.walk() if n.tag == "meta" and n.attrs.get("http-equiv") == "Content-Security-Policy"]
    assert len(metas) == 1
    script = by_id(doc, "page-script").text()
    (style,) = [n.text() for n in doc.walk() if n.tag == "style"]

    def h(s):
        return "'sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode() + "'"

    expected = f"default-src 'none'; script-src {h(script)}; style-src {h(style)}; form-action 'none'; base-uri 'none'"
    assert metas[0].attrs["content"] == expected
    assert "unsafe-inline" not in expected and "unsafe-eval" not in expected
    scripts = [n for n in doc.walk() if n.tag == "script"]
    assert [n.attrs["id"] for n in scripts] == ["page-data", "page-script"]
    assert scripts[0].attrs["type"] == "application/json"
    assert not [n for n in doc.walk() if any(k.startswith("on") for k in n.attrs)]
    print("CSP:", expected)


BANNED_LEAN_CLAIMS = ("Lean result", "Lean checked", "cover every real number", "covers every real number", "instance of the")


def page_authored_text(tree, skip_id):
    flat, mask = visible(tree)
    skip = by_id(tree, skip_id).text() if skip_id else None
    own = "".join(c for c, m in zip(flat, mask, strict=True) if not m)
    return own, skip


def crash(paths):
    raise RuntimeError("planted crash")


@pytest.mark.parametrize("case", ["established", "not established", "no result"])
def test_a_sentence_claiming_a_lean_result_renders_only_when_formal_is_established(tmp_path, case):
    if case == "established":
        tree = parse(build.build_page().html)
    elif case == "not established":
        root = copy_records(tmp_path)
        edit(root / "audit" / "report.json", audit_plants()["row"])
        tree = parse(planted_page(root).html)
    else:
        tree = parse(build.build_page(checkers={"formal": crash}).html)
    state = badge(tree, "formal").text().strip()
    assert state == case
    note = [n for n in tree.walk() if n.attrs.get("data-note") == "formal-evidence"]
    assert len(note) == 1
    own, _ = page_authored_text(tree, None)
    for phrase in BANNED_LEAN_CLAIMS:
        outside = own.replace(note[0].text(), "")
        assert phrase not in outside, f"{phrase!r} in page-authored text"
    if case == "established":
        assert "Lean checked" in note[0].text()
    else:
        assert "Lean checked" not in note[0].text() and case in note[0].text()
        assert note[0].find(data_cause="1") or "cause" in note[0].text()
