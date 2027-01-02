"""THROWAWAY SPIKE (S0/WP23-U4): tests for the provenance of explore/ (R10). Written before the code.

Run: UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss pytest spikes/demo-sign-loss/tests/test_provenance.py
Each row and each figure's sidecar carries five fields: the expression, the theorem name, the source pin (read from the
committed pin file), the reflection id and version (and record hash), and the sample population. The validator checks the
outputs against the CURRENT record and pin and fails on anything that names another.
"""

import copy
import json
import os
import pathlib
import re
import shutil
import sys

import pytest

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE / "reflect"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import loader  # noqa: E402
from explore import provenance, run_explore  # noqa: E402

RECORD = SPIKE / "reflect" / "out" / "reflection.json"
PIN = SPIKE / "lean" / "captures" / "source-pin.txt"
LABEL = "this grid of 33 points, not a probability law over the real numbers"
FIELDS = ("expression", "theorem", "source_pin", "reflection", "sample_population")
OTHER_PIN = "0" * 40


@pytest.fixture()
def outputs(tmp_path):
    out = tmp_path / "out"
    run_explore.generate(out, RECORD, PIN)
    return out


def load_json(path):
    return json.loads(pathlib.Path(path).read_text())


def store_json(path, doc):
    pathlib.Path(path).write_text(json.dumps(doc, sort_keys=True, indent=1))


# ---- the five fields are present, with the right values -----------------------------------------------------------------

def test_every_row_and_both_sidecars_carry_the_five_fields(outputs):
    doc = load_json(outputs / "rows.json")
    assert len(doc["rows"]) == 33
    for row in doc["rows"]:
        for field in FIELDS:
            assert field in row["provenance"], (row["sample_id"], field)
    for sidecar in ("curve.json", "gap-histogram.json"):
        prov = load_json(outputs / sidecar)["provenance"]
        for field in FIELDS:
            assert field in prov, (sidecar, field)


def test_the_provenance_values(outputs):
    prov = load_json(outputs / "rows.json")["rows"][0]["provenance"]
    assert prov["expression"] == "Eq(sqrt(x**2), Abs(x))"
    assert prov["theorem"] == "Real.sqrt_sq_eq_abs"
    assert prov["sample_population"] == "33 exact points k/2, k = -16..16"
    record = load_json(RECORD)
    assert prov["reflection"] == {
        "id": record["reflection_id"],
        "version": record["reflection_version"],
        "record_sha256": record["record_sha256"],
    }
    assert re.fullmatch(r"[0-9a-f]{40}", prov["source_pin"])


def test_the_source_pin_is_read_from_the_pin_file_not_hard_coded(tmp_path):
    pin_file = tmp_path / "source-pin.txt"
    text = PIN.read_text().replace("pin: b19a33db3379b26e9dd8e640ee93c4f0548fca0a", f"pin: {OTHER_PIN}")
    pin_file.write_text(text)
    assert provenance.read_pin(pin_file)["pin"] == OTHER_PIN
    assert provenance.read_pin(PIN)["pin"] == load_json(RECORD)["source_pin"]["mathlib_rev"]
    # the record says another pin than this file: generation refuses rather than cite either
    with pytest.raises(provenance.ProvenanceError):
        run_explore.generate(tmp_path / "out", RECORD, pin_file)


def test_the_pin_constant_is_not_in_the_code():
    pin = provenance.read_pin(PIN)["pin"]
    for path in (SPIKE / "explore").glob("*.py"):
        assert pin not in path.read_text(), path.name


def test_a_malformed_pin_file_is_refused(tmp_path):
    bad = tmp_path / "pin.txt"
    bad.write_text("declaration: Real.sqrt_sq_eq_abs\npin: not-a-hash\n")
    with pytest.raises(provenance.ProvenanceError):
        provenance.read_pin(bad)


# ---- validation passes on the current outputs, fails on plants -----------------------------------------------------------

def test_validation_passes_on_the_current_outputs(outputs):
    assert provenance.validate_outputs(outputs, RECORD, PIN) == []


def test_validation_fails_on_a_planted_record_citing_another_pin(outputs, tmp_path):
    other_pin_file = tmp_path / "other-pin.txt"
    other_pin_file.write_text(PIN.read_text().replace("pin: b19a33db3379b26e9dd8e640ee93c4f0548fca0a", f"pin: {OTHER_PIN}"))
    problems = provenance.validate_outputs(outputs, RECORD, other_pin_file)
    assert problems, "outputs naming the old pin must fail against a current pin that differs"


def test_validation_fails_on_a_row_citing_another_pin(outputs):
    doc = load_json(outputs / "rows.json")
    doc["rows"][5]["provenance"]["source_pin"] = OTHER_PIN
    store_json(outputs / "rows.json", doc)
    problems = provenance.validate_outputs(outputs, RECORD, PIN)
    assert any("source_pin" in p and "rows.json" in p for p in problems), problems


@pytest.mark.parametrize("sidecar", ["curve.json", "gap-histogram.json"])
@pytest.mark.parametrize(
    "field, value",
    [
        ("source_pin", OTHER_PIN),
        ("theorem", "Real.sqrt_sq_eq_abs'"),
        ("expression", "Eq(sqrt(x**2), x)"),
        ("sample_population", "33 exact points k/2, k = -16..17"),
        ("reflection", {"id": "reflect:other", "version": "glassbox-reflect/0.2", "record_sha256": "0" * 64}),
    ],
)
def test_validation_fails_on_a_sidecar_naming_another_pin_theorem_or_expression(outputs, sidecar, field, value):
    doc = load_json(outputs / sidecar)
    doc["provenance"][field] = value
    store_json(outputs / sidecar, doc)
    problems = provenance.validate_outputs(outputs, RECORD, PIN)
    assert any(field in p and sidecar in p for p in problems), problems


@pytest.mark.parametrize("field", FIELDS)
def test_validation_fails_when_a_field_is_missing_from_a_row_or_a_sidecar(outputs, field):
    doc = load_json(outputs / "rows.json")
    del doc["rows"][0]["provenance"][field]
    store_json(outputs / "rows.json", doc)
    assert any(field in p for p in provenance.validate_outputs(outputs, RECORD, PIN))
    shutil.rmtree(outputs)
    run_explore.generate(outputs, RECORD, PIN)
    side = load_json(outputs / "curve.json")
    del side["provenance"][field]
    store_json(outputs / "curve.json", side)
    assert any(field in p for p in provenance.validate_outputs(outputs, RECORD, PIN))


def test_validation_fails_against_a_current_record_with_another_expression(outputs, tmp_path):
    record = copy.deepcopy(load_json(RECORD))
    record["relation"]["args"][1] = {"op": "var", "name": "x"}
    planted = tmp_path / "other-reflection.json"
    store_json(planted, loader.seal(record))
    problems = provenance.validate_outputs(outputs, planted, PIN)
    assert any("expression" in p for p in problems), problems
    assert any("reflection" in p for p in problems), problems  # its id is the same, its hash is not


def test_validation_fails_against_a_record_whose_own_pin_differs_from_the_pin_file(outputs, tmp_path):
    record = copy.deepcopy(load_json(RECORD))
    record["source_pin"]["mathlib_rev"] = OTHER_PIN
    planted = tmp_path / "pin-reflection.json"
    store_json(planted, loader.seal(record))
    assert provenance.validate_outputs(outputs, planted, PIN)


def test_validation_fails_against_an_unsealed_record(outputs, tmp_path):
    record = copy.deepcopy(load_json(RECORD))
    record["declaration"] = "Real.sqrt_sq_eq_abs'"  # changed, not re-sealed: the guarded load refuses it
    planted = tmp_path / "unsealed.json"
    store_json(planted, record)
    assert provenance.validate_outputs(outputs, planted, PIN)


def test_validation_fails_on_a_changed_svg(outputs):
    svg = outputs / "curve.svg"
    svg.write_text(svg.read_text().replace("</svg>", "<!-- edited --></svg>"))
    problems = provenance.validate_outputs(outputs, RECORD, PIN)
    assert any("curve.svg" in p for p in problems), problems


def test_validation_fails_when_a_figure_embeds_another_pin(outputs):
    for name in ("curve.svg", "gap-histogram.svg"):
        text = (outputs / name).read_text()
        pin = provenance.read_pin(PIN)["pin"]
        assert pin in text  # the figure carries its own provenance, beside the sidecar
    planted = (outputs / "curve.svg").read_text().replace(provenance.read_pin(PIN)["pin"], OTHER_PIN)
    (outputs / "curve.svg").write_text(planted)
    assert provenance.validate_outputs(outputs, RECORD, PIN)


def test_validation_fails_on_stale_rows(outputs):
    doc = load_json(outputs / "rows.json")
    doc["rows"][0]["gap"] = "1"  # a value no longer what the current record gives
    store_json(outputs / "rows.json", doc)
    assert any("rows.json" in p for p in provenance.validate_outputs(outputs, RECORD, PIN))


def test_validation_fails_on_a_missing_output(outputs):
    (outputs / "gap-histogram.json").unlink()
    assert any("gap-histogram.json" in p for p in provenance.validate_outputs(outputs, RECORD, PIN))


# ---- the figures ----------------------------------------------------------------------------------------------------

def test_the_histogram_caption_holds_the_coverage_label(outputs):
    side = load_json(outputs / "gap-histogram.json")
    assert side["caption"] == LABEL
    assert LABEL in (outputs / "gap-histogram.svg").read_text()


def test_the_curve_shows_the_points_the_aid_lines_and_the_diagonal(outputs):
    side = load_json(outputs / "curve.json")
    assert side["points"] == 33
    assert "visual aid" in side["connecting_lines"]
    assert "identity diagonal" in side["identity_diagonal"]
    svg = (outputs / "curve.svg").read_text()
    assert svg.count('class="point"') == 33
    assert "visual aid" in svg and "identity diagonal" in svg


def test_the_sidecars_say_the_grid_is_evidence_never_a_proof(outputs):
    for name in ("curve.json", "gap-histogram.json", "rows.json"):
        note = load_json(outputs / name)["evidence_note"]
        assert "never a proof" in note, name
    assert "floats" in load_json(outputs / "curve.json")["drawing"]


def test_the_histogram_bins_are_exact_counts(outputs):
    side = load_json(outputs / "gap-histogram.json")
    assert sum(b["count"] for b in side["bins"]) == 33
    assert side["bins"][0] == {"lo": 0, "hi": 1, "count": 17}
    assert all(b["count"] == 1 for b in side["bins"][1:])  # gaps 1..16, one negative input each


# ---- the SVG is refused before it is parsed when it could carry an entity -------------------------------------------------

SVG_BODY = '<svg xmlns="http://www.w3.org/2000/svg"><metadata>&a;</metadata></svg>'
DOCTYPE = '<!DOCTYPE svg [<!ENTITY a "boom">]>'


def _no_parse(monkeypatch, planted: bytes):
    """Fail if the planted bytes (or their decoded text) ever reach ElementTree.fromstring; the valid SVG still parses."""
    from xml.etree import ElementTree

    real = ElementTree.fromstring

    def guarded(text, *args, **kwargs):
        raw = text if isinstance(text, bytes) else text.encode("utf-8", "replace")
        if raw == planted or b"boom" in raw or b"<!" in raw or b"\x00" in raw:
            raise AssertionError("ElementTree.fromstring was called on a planted SVG: it must be refused before parsing")
        return real(text, *args, **kwargs)

    monkeypatch.setattr(ElementTree, "fromstring", guarded)


@pytest.mark.parametrize(
    "label, data",
    [
        ("utf-16 with BOM", ("\ufeff" + DOCTYPE + SVG_BODY).encode("utf-16")),
        ("utf-16-le without BOM", (DOCTYPE + SVG_BODY).encode("utf-16-le")),
        ("utf-16-be without BOM", (DOCTYPE + SVG_BODY).encode("utf-16-be")),
        ("utf-8 BOM", b"\xef\xbb\xbf" + (DOCTYPE + SVG_BODY).encode()),
        ("declared utf-16", ('<?xml version="1.0" encoding="UTF-16"?>' + SVG_BODY).encode()),
        ("declared latin-1", ("<?xml version='1.0' encoding='iso-8859-1'?>" + SVG_BODY).encode()),
        ("plain utf-8 doctype", (DOCTYPE + SVG_BODY).encode()),
        ("lower-case doctype and entity", ("<!doctype svg [<!entity a 'boom'>]>" + SVG_BODY).encode()),
    ],
)
def test_a_planted_svg_with_an_encoding_trick_or_entity_is_refused_before_parsing(outputs, monkeypatch, label, data):
    (outputs / "curve.svg").write_bytes(data)
    _no_parse(monkeypatch, data)
    problems = provenance.validate_outputs(outputs, RECORD, PIN)
    assert any("curve.svg" in p and "refused" in p for p in problems), (label, problems)


# ---- the link chain: a plotted point reaches the row, the reflection and the declaration -----------------------------------

LINK_KEYS = ("record_path", "pin_file", "declaration_link", "source_path", "source_link")


def test_every_row_and_sidecar_carries_links_that_reach_the_record_and_the_declaration(outputs):
    pin_text = PIN.read_text()
    link_at = re.search(r"^link_at_declaration: (.*)$", pin_text, re.M).group(1)
    link = re.search(r"^link: (.*)$", pin_text, re.M).group(1)
    source_path = re.search(r"^source_path: (.*)$", pin_text, re.M).group(1)
    blocks = [row["links"] for row in load_json(outputs / "rows.json")["rows"]]
    blocks += [load_json(outputs / n)["links"] for n in ("rows.json", "curve.json", "gap-histogram.json")]
    assert len(blocks) == 33 + 3
    for links in blocks:
        assert set(LINK_KEYS) <= set(links)
        assert links["record_path"] == "reflect/out/reflection.json"
        assert links["pin_file"] == "lean/captures/source-pin.txt"
        assert links["declaration_link"] == link_at
        assert links["source_link"] == link
        assert links["source_path"] == source_path
        record = json.loads((SPIKE / links["record_path"]).read_text())
        assert record["record_sha256"] == loader.record_hash(record)
        assert record["record_sha256"] == load_json(outputs / "rows.json")["provenance"]["reflection"]["record_sha256"]
        assert (SPIKE / links["pin_file"]).is_file()


def test_the_five_provenance_fields_are_unchanged_by_the_links(outputs):
    prov = load_json(outputs / "rows.json")["rows"][0]["provenance"]
    assert sorted(prov) == sorted(FIELDS)


@pytest.mark.parametrize("where", ["row", "rows.json", "curve.json", "gap-histogram.json"])
@pytest.mark.parametrize(
    "key, value",
    [
        ("record_path", "reflect/out/magnitude.json"),  # exists, but hashes to another record
        ("record_path", "reflect/out/no-such-record.json"),
        ("pin_file", "lean/captures/results.json"),
        ("declaration_link", "https://github.com/leanprover-community/mathlib4/blob/main/Mathlib/Analysis/Real/Sqrt.lean#L1-L1"),
        ("source_path", "Mathlib/Analysis/Real/Other.lean"),
        ("source_link", "https://example.invalid/x"),
    ],
)
def test_validation_fails_on_a_planted_wrong_link(outputs, where, key, value):
    name = "rows.json" if where == "row" else where
    doc = load_json(outputs / name)
    block = doc["rows"][7] if where == "row" else doc
    block["links"][key] = value
    store_json(outputs / name, doc)
    problems = provenance.validate_outputs(outputs, RECORD, PIN)
    assert any(key in p and name in p for p in problems), problems


@pytest.mark.parametrize("where", ["row", "curve.json"])
def test_validation_fails_when_the_links_block_is_missing(outputs, where):
    name = "rows.json" if where == "row" else where
    doc = load_json(outputs / name)
    del (doc["rows"][0] if where == "row" else doc)["links"]
    store_json(outputs / name, doc)
    assert any("links" in p for p in provenance.validate_outputs(outputs, RECORD, PIN))


# ---- a stated path from an untrusted output is never opened unless it is a plain file inside the spike -------------------------

MARKER = "secret-outside-the-spike"


@pytest.fixture()
def open_spy(monkeypatch):
    """Record every path handed to an open call (os.open, builtins.open, io.open, Path.open), calling through."""
    import builtins
    import io

    seen = []

    def wrap(real):
        def spy(file, *args, **kwargs):
            seen.append(str(file))
            return real(file, *args, **kwargs)

        return spy

    monkeypatch.setattr(os, "open", wrap(os.open))
    monkeypatch.setattr(builtins, "open", wrap(builtins.open))
    monkeypatch.setattr(io, "open", wrap(io.open))
    real_path_open = pathlib.Path.open

    def path_open(self, *args, **kwargs):
        seen.append(str(self))
        return real_path_open(self, *args, **kwargs)

    monkeypatch.setattr(pathlib.Path, "open", path_open)
    return seen


@pytest.mark.parametrize("key", ["record_path", "pin_file"])
@pytest.mark.parametrize("style", ["absolute", "dotdot"])
def test_a_stated_path_outside_the_spike_is_refused_without_being_opened(outputs, tmp_path, open_spy, key, style):
    outside = tmp_path / MARKER
    outside.write_text(PIN.read_text() if key == "pin_file" else RECORD.read_text())
    stated = str(outside) if style == "absolute" else os.path.relpath(outside, SPIKE)
    doc = load_json(outputs / "curve.json")
    doc["links"][key] = stated
    store_json(outputs / "curve.json", doc)
    open_spy.clear()  # the set-up above opened the outside file itself; only what the validator opens counts
    problems = provenance.validate_outputs(outputs, RECORD, PIN)
    assert any("curve.json" in p and key in p for p in problems), problems
    assert not [s for s in open_spy if MARKER in s], open_spy


def test_a_mismatched_link_is_not_read_at_all(outputs, open_spy):
    """A link that differs from the current one is reported without opening what it names (even a file inside the spike)."""
    doc = load_json(outputs / "curve.json")
    doc["links"]["record_path"] = "reflect/out/magnitude.json"
    doc["links"]["pin_file"] = "lean/captures/results.json"
    store_json(outputs / "curve.json", doc)
    problems = provenance.validate_outputs(outputs, RECORD, PIN)
    assert any("record_path" in p for p in problems) and any("pin_file" in p for p in problems)
    assert not [s for s in open_spy if s.endswith("magnitude.json") or s.endswith("results.json")], open_spy


def test_a_symlink_inside_the_spike_that_points_out_is_refused_without_being_opened(tmp_path, monkeypatch, open_spy):
    fake = tmp_path / "spike"
    (fake / "reflect" / "out").mkdir(parents=True)
    outside = tmp_path / MARKER
    outside.write_text("{}")
    os.symlink(outside, fake / "reflect" / "out" / "evil.json")
    os.symlink(tmp_path, fake / "reflect" / "escape")
    monkeypatch.setattr(provenance, "_SPIKE", fake)
    open_spy.clear()  # the set-up wrote the outside file; only what read_spike_file opens counts
    for stated in ("reflect/out/evil.json", "reflect/escape/" + MARKER):
        with pytest.raises(provenance.UnsafePath):
            provenance.read_spike_file(stated)
    assert not [s for s in open_spy if MARKER in s], open_spy


def test_read_spike_file_refuses_fifos_absolute_dotdot_oversize_and_reads_a_plain_file(tmp_path, monkeypatch):
    fake = tmp_path / "spike"
    fake.mkdir()
    (fake / "ok.txt").write_text("hello")
    (fake / "big.txt").write_bytes(b"x" * 100)
    os.mkfifo(fake / "pipe")
    monkeypatch.setattr(provenance, "_SPIKE", fake)
    assert provenance.read_spike_file("ok.txt") == b"hello"
    for stated in ("pipe", "/etc/hosts", "../spike/ok.txt", "a/../ok.txt", "", "ok.txt\x00", "missing.txt", "."):
        with pytest.raises(provenance.UnsafePath):
            provenance.read_spike_file(stated)
    with pytest.raises(provenance.UnsafePath):
        provenance.read_spike_file("big.txt", cap=10)
