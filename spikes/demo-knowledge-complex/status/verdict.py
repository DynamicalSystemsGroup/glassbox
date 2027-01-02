"""One verdict record and four statuses (R8, S0/WP25-U4).

`collect` reads the evidence files once and writes everything the statuses need into ONE record: per status its evidence
paths and SHA-256, the hashes its evidence cites, the hashes of the inputs it speaks about (the complex Turtle, the shapes,
the Lean sources), and whether its checker ran. `statuses_from(record, paths)` computes the four statuses from that record
alone plus a fresh hash of the named inputs (for staleness). Statuses are never stored next to the record, so there is one
verdict and no second copy; a status never reads another status's evidence; missing evidence never defaults to success.

The four statuses, each its own key: formal (Lean, route a), replay (route b), shape (SHACL, R3's words), same (R7).
The words Lean earns are Lean's own ("accepted" on a named route); nothing here says valid, verified, confirmed or proved.
"""

import hashlib
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

SCHEMA = "s0-wp25-verdict-1"
KEYS = ("formal", "replay", "shape", "same")
STALE = "stale, not established"
NOT_EST = "not established"
NO_RESULT = "no result"
R3_WORDS = ("conforms", "does not conform", "no result")
LEAN_WORDS = ("accepted", "rejected", "could not run", "no result")
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
REQUIRED_CLAIMS = ("KC.Claims.clean_wellFormed", "KC.Claims.clean_counts")
REPLAY_MODES = ("default", "paranoid")
P2 = (
    "P2: a claim file is code. On route (a) alone, the claim's own process could forge its output; only independent "
    "kernel replay of an export (route b) closes that."
)
MISSING = "<missing>"


def sha256_hex(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


@dataclass(frozen=True)
class Paths:
    """Where the evidence and the inputs live, relative to root. shapes None means the library's packaged shapes."""

    root: Path
    shacl: str = "semweb/out/shacl_record.json"
    lean: str = "lean/captures/results.json"
    bridge: str = "bridge/out/bridge.json"
    audit: str = "audit/report.json"
    complex_ttl: str = "complex/out/clean.ttl"
    lean_dir: str = "lean/KC"
    shapes: str | None = None

    def evidence(self) -> dict:
        return {
            "formal": self.lean,
            "replay": self.audit,
            "shape": self.shacl,
            "same": self.bridge,
        }


# ---------------------------------------------------------------------------------------------------- reading files


def hash_file(p: Path):
    return sha256_hex(p.read_bytes()) if p.is_file() else None


def hash_inputs(paths: Paths) -> dict:
    root = Path(paths.root)
    if paths.shapes is None:
        from semweb.shapes_pkg import packaged

        shapes = {"path": None, "sha256": packaged()["shapes_sha256"]}
    else:
        shapes = {"path": paths.shapes, "sha256": hash_file(root / paths.shapes)}
    srcs = {}
    lean_root = root / paths.lean_dir
    if lean_root.is_dir():
        for p in sorted(lean_root.rglob("*.lean")):
            srcs[p.relative_to(root).as_posix()] = sha256_hex(p.read_bytes())
    return {
        "complex_ttl": {
            "path": paths.complex_ttl,
            "sha256": hash_file(root / paths.complex_ttl),
        },
        "shapes": shapes,
        "lean_sources": srcs,
    }


def read_evidence(root: Path, rel: str):
    """(evidence entry, parsed document or None). Bytes are read once: the hash is of what was parsed."""
    p = Path(root) / rel
    if not p.is_file():
        return {
            "path": rel,
            "state": "missing",
            "sha256": None,
            "cause": f"evidence missing: {rel}",
        }, None
    data = p.read_bytes()
    try:
        doc = json.loads(data)
        if not isinstance(doc, dict):
            raise ValueError("not an object")
    except ValueError as e:
        return {
            "path": rel,
            "state": "unreadable",
            "sha256": sha256_hex(data),
            "cause": f"evidence unreadable: {rel}: {e}",
        }, None
    return {"path": rel, "state": "ok", "sha256": sha256_hex(data), "cause": None}, doc


def run_checker(spec: dict) -> dict:
    """Run a checker command. A crash (non-zero exit, or it cannot start) or a timeout is recorded, never a success."""
    try:
        cp = subprocess.run(
            spec["argv"], capture_output=True, timeout=spec.get("timeout", 600)
        )
    except subprocess.TimeoutExpired:
        return {
            "outcome": "timeout",
            "cause": f"checker timeout after {spec.get('timeout', 600)} s",
        }
    except OSError as e:
        return {
            "outcome": "crash",
            "cause": f"checker crash: could not start: {e.__class__.__name__}",
        }
    if cp.returncode != 0:
        return {
            "outcome": "crash",
            "cause": f"checker crash: exit code {cp.returncode}",
        }
    return {"outcome": "ok", "cause": None}


# ------------------------------------------------------------------------------------------------ facts per status


def facts_formal(doc):
    if doc is None:
        return None
    return {
        "ok": doc.get("ok", MISSING),
        "pin_overridden": doc.get("pin_overridden", MISSING),
        "route": doc.get("route", MISSING),
        "claims": [
            {
                "name": c.get("name"),
                "result": c.get("result"),
                "axioms": c.get("axioms"),
            }
            for c in doc.get("claims", [])
            if isinstance(c, dict)
        ],
        "cited": {"lean_sources": doc.get("sources", MISSING)},
    }


def facts_shape(doc):
    if doc is None:
        return None
    clean = [
        r
        for r in doc.get("records", [])
        if isinstance(r, dict) and r.get("label") == "clean"
    ]
    if not clean:
        return {"found": False}
    r = clean[0]
    return {
        "found": True,
        "status": r.get("status"),
        "conforms": r.get("conforms"),
        "cause": r.get("cause"),
        "targeted": r.get("complex_nodes_targeted"),
        "cited": {
            "complex_ttl": (r.get("data") or {}).get("sha256"),
            "shapes": (r.get("shapes") or {}).get("sha256"),
        },
    }


def facts_same(doc):
    if doc is None:
        return None
    clean = [
        a
        for a in doc.get("agreement", [])
        if isinstance(a, dict) and a.get("complex") == "Clean"
    ]
    if not clean:
        return {"found": False}
    a = clean[0]
    inputs = a.get("inputs") or {}
    return {
        "found": True,
        "result": a.get("result"),
        "lean_print": a.get("lean_print"),
        "differences": a.get("differences"),
        "causes": a.get("causes"),
        "recorded_sha256": a.get("recorded_sha256"),
        "cited": {
            "complex_ttl": a.get("ttl_sha256"),
            "lean_sources": {
                f"lean/{k}": v for k, v in inputs.items() if k.startswith("KC/")
            },
        },
    }


def facts_replay(doc):
    if doc is None:
        return None
    return {
        "route": doc.get("route", MISSING),
        "replays": doc.get("replays", MISSING),
        "claims": doc.get("claims", MISSING),
        "freshness": (doc.get("freshness") or {}).get("export_matches_source", MISSING),
        "cited": {"lean_sources": doc.get("sources", MISSING)},
    }


FACTS = {
    "formal": facts_formal,
    "replay": facts_replay,
    "shape": facts_shape,
    "same": facts_same,
}
SPEAKS_ABOUT = {
    "formal": ["lean_sources"],
    "replay": ["lean_sources"],
    "shape": ["complex_ttl", "shapes"],
    "same": ["complex_ttl", "lean_sources"],
}


def collect(paths: Paths, checkers: dict | None = None) -> dict:
    """The one verdict record. `checkers` maps a status key to {"argv", "timeout"}: run before its evidence is read."""
    from status import trust

    root = Path(paths.root)
    inputs = hash_inputs(paths)
    entries = {}
    for key, rel in paths.evidence().items():
        run = run_checker(checkers[key]) if checkers and key in checkers else None
        ev, doc = read_evidence(root, rel)
        entries[key] = {
            "evidence": [ev],
            "speaks_about": {n: inputs[n] for n in SPEAKS_ABOUT[key]},
            "run": run,
            "facts": FACTS[key](doc),
        }
    return {
        "schema": SCHEMA,
        "inputs": inputs,
        "entries": entries,
        "trust": trust.build(root),
    }


# -------------------------------------------------------------------------------------------------------- statuses


def status(key, word, route=None, cause=None, note=None, caveat=None, entry=None):
    return {
        "key": key,
        "word": word,
        "route": route,
        "cause": cause,
        "note": note,
        "caveat": caveat,
        "evidence": entry["evidence"] if entry else [],
        "speaks_about": entry["speaks_about"] if entry else {},
    }


def stale_cause(entry, live_inputs, live_evidence):
    """The first way the entry's hashes no longer match the current complex, shapes, Lean source or evidence file."""
    for ev, now in zip(entry["evidence"], live_evidence):
        if ev["sha256"] != now:
            return f"evidence file {ev['path']} changed after the record"
    for name, rec in entry["speaks_about"].items():
        live = live_inputs[name]
        if name == "lean_sources":
            if rec != live:
                return "a Lean source changed after the record"
        elif rec["sha256"] != live["sha256"]:
            label = "shapes" if name == "shapes" else "complex Turtle"
            return f"the {label} changed after the record"
    cited = (entry["facts"] or {}).get("cited") or {}
    if (
        "complex_ttl" in cited
        and cited["complex_ttl"] != live_inputs["complex_ttl"]["sha256"]
    ):
        return "the evidence cites another complex Turtle hash than the current one"
    if "shapes" in cited and cited["shapes"] != live_inputs["shapes"]["sha256"]:
        return "the evidence cites another shapes hash than the current one"
    if isinstance(cited.get("lean_sources"), dict):
        for path, h in cited["lean_sources"].items():
            # a key that is not a current file is not stale: the key-set rule in the derive step names it
            live = live_inputs["lean_sources"]
            if path in live and live[path] != h:
                return f"the evidence cites another Lean source hash for {path} than the current one"
    return None


BRIDGE_SOURCES = ("lean/KC/Cx.lean", "lean/KC/Data/Clean.lean")


def sources_problem(cited, expected, what):
    """None if the cited map has exactly the expected keys; else the cause. Hash equality is the stale check's."""
    if not isinstance(cited, dict):
        return f"{what} carries no sources"
    if not cited:
        return f"{what}'s sources map (the Lean source hashes) is empty"
    missing = sorted(set(expected) - set(cited))
    extra = sorted(set(cited) - set(expected))
    if missing or extra:
        return f"{what}'s cited Lean source hashes are not the Lean files: missing {missing}, extra {extra}"
    return None


def repeated(names):
    return sorted({n for n in names if names.count(n) > 1}, key=str)


def lean_word(results: list):
    """Lean's own words, folded over all results: accepted only if every one is accepted."""
    if any(r not in LEAN_WORDS for r in results):
        return None
    for w in ("rejected", "could not run", "no result"):
        if w in results:
            return w
    return "accepted"


def derive_formal(entry):
    f = entry["facts"]
    pin = f["pin_overridden"]
    if pin == MISSING:
        return status(
            "formal",
            NOT_EST,
            cause="pin_overridden is missing from the capture",
            entry=entry,
        )
    if pin is not False:
        return status(
            "formal",
            NOT_EST,
            cause=f"pin_overridden is {pin!r}: the pin was overridden or cannot be read",
            entry=entry,
        )
    if f["route"] != "a":
        return status(
            "formal",
            NOT_EST,
            cause=f"the capture names route {f['route']!r}, not a",
            entry=entry,
        )
    why = sources_problem(
        f["cited"]["lean_sources"],
        entry["speaks_about"]["lean_sources"],
        "the capture",
    )
    if why:
        return status("formal", NOT_EST, cause=why, entry=entry)
    dup = repeated([c["name"] for c in f["claims"]])
    if dup:
        return status(
            "formal", NOT_EST, cause=f"repeated claim name(s): {dup}", entry=entry
        )
    claims = {c["name"]: c for c in f["claims"]}
    absent = [n for n in REQUIRED_CLAIMS if n not in claims]
    if absent:
        return status(
            "formal",
            NOT_EST,
            cause=f"claims absent from the capture: {', '.join(absent)}",
            entry=entry,
        )
    word = lean_word([c["result"] for c in claims.values()])
    if word is None:
        return status(
            "formal",
            NOT_EST,
            cause="a claim result is outside Lean's words",
            entry=entry,
        )
    if word != "accepted":
        return status(
            "formal",
            word,
            route="a",
            cause=f"a claim is {word}",
            caveat=P2,
            entry=entry,
        )
    for c in claims.values():
        ax = c["axioms"]
        if not isinstance(ax, list) or "sorryAx" in ax or not set(ax) <= ALLOWED_AXIOMS:
            return status(
                "formal",
                NOT_EST,
                cause=f"axioms of {c['name']} are not inside the allowed set",
                entry=entry,
            )
    if f["ok"] is not True:
        return status(
            "formal", NOT_EST, cause="the capture's own ok is not true", entry=entry
        )
    return status("formal", "accepted", route="a", caveat=P2, entry=entry)


def derive_shape(entry):
    f = entry["facts"]
    if not f["found"]:
        return status(
            "shape",
            NO_RESULT,
            cause="the SHACL record has no entry for the clean complex",
            entry=entry,
        )
    word, conforms = f["status"], f["conforms"]
    if word not in R3_WORDS:
        return status(
            "shape",
            NO_RESULT,
            cause=f"the record's word {word!r} is not one of R3's three",
            entry=entry,
        )
    if word == "no result":
        return status(
            "shape",
            NO_RESULT,
            cause=f["cause"] or "the record gives no cause",
            entry=entry,
        )
    if conforms is not (word == "conforms"):
        return status(
            "shape",
            NO_RESULT,
            cause="the record's word and its conforms flag disagree",
            entry=entry,
        )
    t = f["targeted"]
    if not isinstance(t, int) or isinstance(t, bool) or t < 1:
        return status(
            "shape",
            NO_RESULT,
            cause=(
                "0 complexes targeted: nothing was checked"
                if t == 0 and not isinstance(t, bool)
                else f"complex_nodes_targeted is {t!r}, not a positive integer"
            ),
            entry=entry,
        )
    return status("shape", word, entry=entry)


def derive_same(entry):
    f = entry["facts"]
    if not f["found"]:
        return status(
            "same",
            NOT_EST,
            cause="the bridge record has no entry for the clean complex",
            entry=entry,
        )
    if f["lean_print"] != "ok":
        return status(
            "same", NOT_EST, cause=f"the Lean print is {f['lean_print']!r}", entry=entry
        )
    if f["differences"] != [] or f["result"] != "agrees":
        return status(
            "same",
            NOT_EST,
            cause=f"the lists differ: {f['differences']!r}, result {f['result']!r}",
            entry=entry,
        )
    why = sources_problem(
        f["cited"]["lean_sources"], BRIDGE_SOURCES, "the bridge record"
    )
    if why:
        return status("same", NOT_EST, cause=why, entry=entry)
    if f["recorded_sha256"] != f["cited"]["complex_ttl"]:
        return status(
            "same",
            NOT_EST,
            cause="the recorded complex hash differs from the compared Turtle's",
            entry=entry,
        )
    return status(
        "same", "agrees", note="a comparison of lists, not a proof", entry=entry
    )


def derive_replay(entry):
    f = entry["facts"]
    if f["route"] != "b":
        return status(
            "replay",
            NOT_EST,
            cause=f"the report names route {f['route']!r}, not b",
            entry=entry,
        )
    why = sources_problem(
        f["cited"]["lean_sources"],
        entry["speaks_about"]["lean_sources"],
        "the report",
    )
    if why:
        return status("replay", NOT_EST, cause=why, entry=entry)
    reps = f["replays"]
    if not isinstance(reps, list) or not all(isinstance(r, dict) for r in reps):
        return status(
            "replay", NOT_EST, cause="the report has no replay list", entry=entry
        )
    if sorted(str(r.get("mode")) for r in reps) != sorted(REPLAY_MODES):
        return status(
            "replay",
            NOT_EST,
            cause="the default and paranoid replays are not both reported",
            entry=entry,
        )
    for r in reps:
        code = r.get("exit_code")
        if r.get("result") == "accepted" and (
            not isinstance(code, int) or isinstance(code, bool) or code != 0
        ):
            return status(
                "replay",
                NOT_EST,
                cause=f"the {r.get('mode')} replay is accepted with exit_code {code!r}, not 0",
                entry=entry,
            )
    results = [r.get("result") for r in reps]
    word = lean_word(results)
    if word is None:
        return status(
            "replay",
            NOT_EST,
            cause="a replay result is outside Lean's words",
            entry=entry,
        )
    if word != "accepted":
        causes = [
            str(r.get("cause"))
            for r in reps
            if r.get("result") == word and r.get("cause")
        ]
        return status(
            "replay",
            word,
            route="b",
            cause="; ".join(causes) or f"a replay is {word}",
            entry=entry,
        )
    claims = f["claims"]
    if not isinstance(claims, list):
        return status(
            "replay", NOT_EST, cause="the report has no claim list", entry=entry
        )
    dup = repeated([c.get("name") for c in claims if isinstance(c, dict)])
    if dup:
        return status(
            "replay", NOT_EST, cause=f"repeated claim name(s): {dup}", entry=entry
        )
    by = {c.get("name"): c for c in claims if isinstance(c, dict)}
    for n in REQUIRED_CLAIMS:
        c = by.get(n)
        if c is None or c.get("in_export") is not True:
            return status(
                "replay", NOT_EST, cause=f"{n} is not in the export", entry=entry
            )
        if c.get("type_matches") is not True:
            return status(
                "replay",
                NOT_EST,
                cause=f"{n} has not the type the source gives",
                entry=entry,
            )
    for c in by.values():
        ax = c.get("axioms")
        if not isinstance(ax, list) or "sorryAx" in ax or not set(ax) <= ALLOWED_AXIOMS:
            return status(
                "replay",
                NOT_EST,
                cause=f"axioms of {c.get('name')} are not inside the allowed set",
                entry=entry,
            )
    if f["freshness"] is not True:
        return status(
            "replay",
            NOT_EST,
            cause="the export is not shown fresh against the source",
            entry=entry,
        )
    return status("replay", "accepted", route="b", entry=entry)


DERIVE = {
    "formal": derive_formal,
    "replay": derive_replay,
    "shape": derive_shape,
    "same": derive_same,
}
MISSING_WORD = {
    "formal": NOT_EST,
    "replay": NOT_EST,
    "shape": NO_RESULT,
    "same": NOT_EST,
}


def derive(record: dict, live_inputs: dict, live_evidence: dict) -> dict:
    """The four statuses from the record. live_* are fresh hashes, used only to detect staleness."""
    out = {}
    for key in KEYS:
        entry = record["entries"][key]
        ev = entry["evidence"][0]
        run = entry["run"]
        if run and run["outcome"] != "ok":
            out[key] = status(key, NO_RESULT, cause=run["cause"], entry=entry)
        elif ev["state"] == "missing":
            cause = "route (b) evidence missing" if key == "replay" else ev["cause"]
            out[key] = status(key, MISSING_WORD[key], cause=cause, entry=entry)
        elif ev["state"] == "unreadable":
            out[key] = status(key, NO_RESULT, cause=ev["cause"], entry=entry)
        else:
            why = stale_cause(entry, live_inputs, live_evidence[key])
            out[key] = (
                status(key, STALE, cause=why, entry=entry)
                if why
                else DERIVE[key](entry)
            )
    return out


def statuses_from(record: dict, paths: Paths) -> dict:
    """Compute the statuses from the record, with the current hashes of its inputs and evidence files."""
    root = Path(paths.root)
    live_inputs = hash_inputs(paths)
    live_evidence = {
        k: [hash_file(root / e["path"]) for e in v["evidence"]]
        for k, v in record["entries"].items()
    }
    return derive(record, live_inputs, live_evidence)
