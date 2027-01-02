"""THROWAWAY SPIKE (S0/WP23-U4): provenance of the rows and figures (R10), and the validator that checks the outputs.

The reflection is loaded only through reflect/loader.py (`load_file`: record hash and guards). The record is read a second
time only for its metadata (id, version, hash, pin), and that read is checked to be the record that was loaded. The source
pin comes from the committed pin file, never from this code.
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import stat
import sys

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (_SPIKE, _SPIKE.joinpath("reflect")):  # (no `/` operator in the verdict modules: the AST scan forbids true division)
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import loader  # noqa: E402

FIELDS = ("expression", "theorem", "source_pin", "reflection", "sample_population")


class ProvenanceError(Exception):
    """The provenance cannot be made, or does not match the current record and pin."""


class UnsafePath(ProvenanceError):
    """A stated path is not a plain file inside the spike directory: it was not opened."""


MAX_LINKED_BYTES = 1 << 20


def read_spike_file(stated, cap: int = MAX_LINKED_BYTES) -> bytes:
    """Read a file named by a path stated in an untrusted output. Refuses, without opening: a non-string, an empty or NUL
    path, an absolute path, any `..` component, a path whose real location is outside the spike directory, a symlink, and
    anything not a regular file (a FIFO, a device, a directory). Opens with O_NOFOLLOW|O_NONBLOCK, re-checks the opened
    descriptor, and refuses a file over `cap` bytes."""
    if not isinstance(stated, str) or not stated or "\x00" in stated:
        raise UnsafePath(f"not a usable path: {stated!r}")
    parts = pathlib.PurePath(stated)
    if parts.is_absolute() or stated.startswith(("/", "\\")) or ".." in parts.parts:
        raise UnsafePath(f"{stated!r} is absolute or has a '..' component")
    base = _SPIKE.resolve()
    target = base.joinpath(stated)
    try:
        if not target.resolve().is_relative_to(base):
            raise UnsafePath(f"{stated!r} resolves outside the spike directory")
        st = os.lstat(target)
    except OSError as err:
        raise UnsafePath(f"{stated!r} cannot be examined: {err}") from err
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        raise UnsafePath(f"{stated!r} is not a regular file (symlink, FIFO, device or directory)")
    if st.st_size > cap:
        raise UnsafePath(f"{stated!r} is over the {cap} byte cap")
    try:
        fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as err:
        raise UnsafePath(f"{stated!r} cannot be opened: {err}") from err
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise UnsafePath(f"{stated!r} is not a regular file")
        data = os.read(fd, cap + 1)
    finally:
        os.close(fd)
    if len(data) > cap:
        raise UnsafePath(f"{stated!r} is over the {cap} byte cap")
    return data


def read_pin(path) -> dict:
    return parse_pin(pathlib.Path(path).read_text(), path)


def parse_pin(text: str, path="the pin file") -> dict:
    found = {}
    for line in text.splitlines():
        m = re.match(r"(pin|declaration|repository|link|link_at_declaration|source_path): (.*)\Z", line)
        if m and m.group(1) not in found:
            found[m.group(1)] = m.group(2).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", found.get("pin", "")):
        raise ProvenanceError(f"{path}: no 40-hex `pin:` line")
    for key in ("declaration", "link", "link_at_declaration", "source_path"):
        if not found.get(key):
            raise ProvenanceError(f"{path}: no `{key}:` line")
    return found


LINK_KEYS = ("record_path", "pin_file", "declaration_link", "source_path", "source_link")


def _relative(path) -> str:
    """A path relative to the spike directory, with forward slashes."""
    return pathlib.PurePath(os.path.relpath(os.path.abspath(path), _SPIKE)).as_posix()


def make_links(record_path, pin_path) -> dict:
    """Where a reader goes from a row or a figure: the record, the pin file, the declaration in the pinned source.
    Paths are relative to the spike directory (spikes/demo-sign-loss/); the declaration link and source path are the pin file's."""
    pin = read_pin(pin_path)
    return {
        "record_path": _relative(record_path),
        "pin_file": _relative(pin_path),
        "declaration_link": pin["link_at_declaration"],
        "source_path": pin["source_path"],
        "source_link": pin["link"],
    }


def _check_links(where: str, block, expected: dict, record_sha256: str, problems: list[str]) -> None:
    """The links block must equal the current one, and must lead somewhere: the record path exists and hashes to the recorded
    record_sha256, and the pin file at the stated path gives the stated declaration link, source path and source link."""
    if not isinstance(block, dict):
        problems.append(f"{where}: links block is missing")
        return
    for key in LINK_KEYS:
        if key not in block:
            problems.append(f"{where}: links field {key} is missing")
        elif block[key] != expected[key]:
            problems.append(f"{where}: links field {key} names {block[key]!r}, the current one is {expected[key]!r}")
    # Read only what equals the current, trusted value: a stated path that differs is reported above and never opened (it came
    # from an untrusted output). Even an equal one is opened only through read_spike_file.
    stated = block.get("record_path")
    if isinstance(stated, str) and stated == expected["record_path"]:
        try:
            record = json.loads(read_spike_file(stated))
            ok = record.get("record_sha256") == loader.record_hash(record) == record_sha256
        except (UnsafePath, ValueError, AttributeError) as err:
            ok = False
            problems.append(f"{where}: links field record_path {stated!r} refused: {err}")
        if not ok:
            problems.append(f"{where}: links field record_path {stated!r} is not a record that hashes to {record_sha256}")
    stated_pin = block.get("pin_file")
    if isinstance(stated_pin, str) and stated_pin == expected["pin_file"]:
        try:
            linked = parse_pin(read_spike_file(stated_pin).decode("utf-8"), stated_pin)
        except (UnsafePath, UnicodeDecodeError, ProvenanceError) as err:
            problems.append(f"{where}: links field pin_file {stated_pin!r} is not a readable pin file: {err}")
        else:
            for key, pin_key in (("declaration_link", "link_at_declaration"), ("source_path", "source_path"), ("source_link", "link")):
                if key in block and block[key] != linked[pin_key]:
                    problems.append(f"{where}: links field {key} {block[key]!r} is not the one in {stated_pin}")


def load_reflection(record_path):
    loaded = loader.load_file(record_path)
    record = json.loads(pathlib.Path(record_path).read_text())
    if record.get("record_sha256") != loader.record_hash(record) or record.get("reflection_id") != loaded.record_id:
        raise ProvenanceError("the record read for its metadata is not the record that was loaded")
    meta = {
        "id": record["reflection_id"],
        "version": record["reflection_version"],
        "record_sha256": record["record_sha256"],
        "record_pin": record.get("source_pin", {}).get("mathlib_rev"),
    }
    return loaded, meta


def make_provenance(loaded, meta: dict, pin: dict) -> dict:
    from explore import rows as rows_mod

    if meta["record_pin"] != pin["pin"]:
        raise ProvenanceError(f"the record's pin {meta['record_pin']} is not the pin file's {pin['pin']}")
    if loaded.declaration != pin["declaration"]:
        raise ProvenanceError(f"the record's declaration {loaded.declaration} is not the pin file's {pin['declaration']}")
    return {
        "expression": str(loaded.relation),
        "theorem": loaded.declaration,
        "source_pin": pin["pin"],
        "reflection": {"id": meta["id"], "version": meta["version"], "record_sha256": meta["record_sha256"]},
        "sample_population": rows_mod.population_label(),
    }


OUTPUT_NAMES = ("rows.json", "curve.svg", "curve.json", "gap-histogram.svg", "gap-histogram.json")
_SVG_NS = "{http://www.w3.org/2000/svg}"


def _check_block(where: str, block, expected: dict, problems: list[str]) -> None:
    """Every one of the five fields must be present and equal the current provenance."""
    if not isinstance(block, dict):
        problems.append(f"{where}: no provenance block")
        return
    for field in FIELDS:
        if field not in block:
            problems.append(f"{where}: provenance field {field} is missing")
        elif block[field] != expected[field]:
            problems.append(f"{where}: provenance field {field} names {block[field]!r}, the current one is {expected[field]!r}")


def _svg_refusal(data: bytes) -> str:
    """Why an SVG must not reach the XML parser ("" when it may). Our SVG is plain UTF-8 with no DTD, so anything else is
    refused on the decoded text, before parsing (defusedxml is not installed): a byte-order mark, a NUL (UTF-16 without a
    BOM), bytes that are not strict UTF-8, a declared encoding other than UTF-8, and a DOCTYPE or ENTITY in any letter case."""
    if data.startswith((b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")):
        return "starts with a byte-order mark"
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return "is not strict UTF-8"
    if "\x00" in text or "\ufeff" in text:
        return "contains a NUL or a byte-order mark (UTF-16?)"
    declaration = re.match(r"\s*<\?xml[^>]*\?>", text)
    if declaration:
        encoding = re.search(r"encoding\s*=\s*([\"'])(.*?)\1", declaration.group(0), re.I)
        if encoding and encoding.group(2).strip().lower() != "utf-8":
            return f"declares the encoding {encoding.group(2)!r}, not UTF-8"
    lowered = text.lower()
    if "<!doctype" in lowered or "<!entity" in lowered:
        return "contains a DOCTYPE or ENTITY declaration"
    return ""


def validate_outputs(out_dir, record_path, pin_path) -> list[str]:
    """Check explore/out/ against the CURRENT guarded record and the committed pin file. Returns the problems (empty: valid).

    Fails on a row, a sidecar or a figure that names another expression, theorem, pin, reflection or population, on a
    missing field, on a figure changed after its sidecar was written, and on any output that the current record and pin would
    not generate byte for byte."""
    from xml.etree import ElementTree

    problems: list[str] = []
    out = pathlib.Path(out_dir)
    try:
        loaded, meta = load_reflection(record_path)
        pin = read_pin(pin_path)
        expected = make_provenance(loaded, meta, pin)
        expected_links = make_links(record_path, pin_path)
    except Exception as err:  # the guarded load, the pin file or the consistency check refused
        return [f"the current record and pin were refused: {type(err).__name__}: {err}"]
    record_sha = expected["reflection"]["record_sha256"]
    raw: dict[str, bytes] = {}
    for name in OUTPUT_NAMES:
        path = out.joinpath(name)
        if path.is_symlink() or not path.is_file():
            problems.append(f"{name}: missing, or not a regular file")
        else:
            raw[name] = path.read_bytes()
    docs: dict[str, dict] = {}
    for name in ("rows.json", "curve.json", "gap-histogram.json"):
        if name in raw:
            try:
                docs[name] = json.loads(raw[name])
            except ValueError as err:
                problems.append(f"{name}: not JSON: {err}")
    if "rows.json" in docs:
        doc = docs["rows.json"]
        _check_block("rows.json", doc.get("provenance"), expected, problems)
        _check_links("rows.json", doc.get("links"), expected_links, record_sha, problems)
        for row in doc.get("rows", []):
            _check_block(f"rows.json row {row.get('sample_id')}", row.get("provenance"), expected, problems)
            _check_links(f"rows.json row {row.get('sample_id')}", row.get("links"), expected_links, record_sha, problems)
    for name in ("curve.json", "gap-histogram.json"):
        if name in docs:
            side = docs[name]
            _check_block(name, side.get("provenance"), expected, problems)
            _check_links(name, side.get("links"), expected_links, record_sha, problems)
            svg_name = side.get("figure")
            if svg_name not in raw:
                problems.append(f"{name}: names the figure {svg_name!r}, which is not among the outputs")
            elif side.get("svg_sha256") != hashlib.sha256(raw[svg_name]).hexdigest():
                problems.append(f"{name}: svg_sha256 is not the hash of {svg_name} (the figure changed after its sidecar)")
    for name in ("curve.svg", "gap-histogram.svg"):
        if name in raw:
            refusal = _svg_refusal(raw[name])
            if refusal:
                problems.append(f"{name}: refused before parsing: {refusal}")
                continue
            try:
                root = ElementTree.fromstring(raw[name])
                meta_el = root.find(_SVG_NS + "metadata")
                embedded = json.loads(meta_el.text) if meta_el is not None and meta_el.text else None
            except (ElementTree.ParseError, ValueError) as err:
                problems.append(f"{name}: unreadable: {err}")
                continue
            _check_block(f"{name} <metadata>", embedded, expected, problems)
    if "gap-histogram.json" in docs and docs["gap-histogram.json"].get("caption") is not None:
        if "this grid of 33 points, not a probability law over the real numbers" not in docs["gap-histogram.json"]["caption"]:
            problems.append("gap-histogram.json: the caption lacks the coverage label")
    # what the current record and pin would write, byte for byte
    from explore import run_explore

    fresh = run_explore.build_documents(record_path, pin_path)
    for name, data in fresh.items():
        if name in raw and raw[name] != data:
            problems.append(f"{name}: differs from what the current record and pin generate (stale or altered)")
    return problems
