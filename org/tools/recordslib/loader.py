"""The catalogue-driven loader: org/records.yaml says what records exist, where, and in which form (S0/WP2a R1, R3).

Path patterns use the catalogue's placeholders: `<S>` (a subsystem, S0 to S10), `WPn` (a lettered package, WP1a),
`<id>` and `<beat>` (one name); a path ending in `/` is a directory, every file under it. Nothing here lists a record:
a record added to the catalogue is found, and a file the catalogue does not cover is reported.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from recordslib.errors import ToolError
from recordslib.yamlio import YamlError, load_yaml

CATALOGUE = "org/records.yaml"
SCHEMAS = "org/schemas"
# The organisation's working data (org/PROTOCOL.md §1); every file in it is a record or is reported.
SCAN_ROOTS = ("ops",)
# Documentation next to the records, not a record.
NOT_RECORDS = ("README.md",)

_PLACEHOLDERS = {
    "<S>": r"S(?:[0-9]|10)",
    "WPn": r"WP[0-9]+[a-z]?",
    "<id>": r"[^/]+",
    "<beat>": r"[^/]+",
}


@dataclass(frozen=True)
class Record:
    spec: dict
    path: str  # relative to the root, with `/`
    file: Path

    @property
    def kind(self) -> str:
        return self.spec["kind"]

    @property
    def schema(self) -> str | None:
        return self.spec.get("schema")


def pattern_regex(pattern: str) -> re.Pattern:
    """The regular expression a catalogue path pattern stands for."""
    if pattern.endswith("/"):
        return re.compile(re.escape(pattern).replace("\\/", "/") + r".+")
    out, i = "", 0
    while i < len(pattern):
        for ph, rx in _PLACEHOLDERS.items():
            if pattern.startswith(ph, i):
                out += rx
                i += len(ph)
                break
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out)


def load_catalogue(root: Path) -> dict:
    f = root / CATALOGUE
    try:
        data = load_yaml(f.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, YamlError) as e:
        raise ToolError(f"cannot read {CATALOGUE}: {e}") from e
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ToolError(f"{CATALOGUE} has no `records` list")
    for rec in data["records"]:
        if (
            not isinstance(rec, dict)
            or not isinstance(rec.get("path"), str)
            or not isinstance(rec.get("kind"), str)
        ):
            raise ToolError(
                f"{CATALOGUE}: a record entry has no `path` and `kind`: {rec!r}"
            )
    return data


def _walk(root: Path, top: str):
    base = root / top
    if not base.is_dir():
        return
    for p in sorted(base.rglob("*")):
        if p.is_file() and not any(
            part.startswith(".") for part in p.relative_to(root).parts
        ):
            yield p


def find_records(root: Path, catalogue: dict):
    """Return (records found, files in the scan roots that no catalogue entry covers), both in path order."""
    compiled = [(pattern_regex(r["path"]), r) for r in catalogue["records"]]
    found: list[Record] = []
    unknown: list[str] = []
    seen: set[str] = set()
    candidates = [p for top in SCAN_ROOTS for p in _walk(root, top)]
    # catalogue records outside the scan roots (docs/design/...) are found by their literal path
    for rx, spec in compiled:
        if (
            not any(spec["path"].startswith(t + "/") for t in SCAN_ROOTS)
            and "<" not in spec["path"]
        ):
            f = root / spec["path"]
            if f.is_file():
                candidates.append(f)
    for f in candidates:
        rel = f.relative_to(root).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        for rx, spec in compiled:
            if rx.fullmatch(rel):
                found.append(Record(spec, rel, f))
                break
        else:
            if f.name not in NOT_RECORDS:
                unknown.append(rel)
    found.sort(key=lambda r: r.path)
    return found, sorted(unknown)
