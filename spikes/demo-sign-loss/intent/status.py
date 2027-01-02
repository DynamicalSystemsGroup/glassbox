"""THROWAWAY SPIKE (S0/WP23-U5): the five statuses (R15). Each is computed only from its own evidence files.

| status                                | evidence files                                                              |
|---------------------------------------|------------------------------------------------------------------------------|
| formal statement and proof checked    | lean/captures/results.json (route a), audit/report.json rows (route b)        |
| export audit                          | audit/report.json                                                            |
| reflection round trip checked         | reconstruct/out/roundtrip.json, reconstruct/out/Roundtrip.lean (the hash it names) |
| simulation agreement                  | explore/out/rows.json                                                        |
| user intent confirmed                 | the confirmation store and the reflection record of the current claim        |

The Python runtime interprets; it never decides a Lean status. A status is a reading of the records Lean's tools wrote. Missing,
unreadable, stale or failing evidence is "not established" with its cause; a checker that crashes, times out or returns nonsense,
or a record that itself says `no result`, is "no result" with its cause. Nothing here defaults to success. Route (c)
(`audit/comparator.json`) is evidence only: it is read for display by `comparator_note` and by no status.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import threading
from dataclasses import dataclass
from fractions import Fraction

SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (SPIKE, SPIKE.joinpath("reflect")):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from intent import labels  # noqa: E402

STATES = {
    labels.ESTABLISHED,
    labels.NOT_ESTABLISHED,
    labels.NO_RESULT,
    labels.PENDING,
    labels.NOT_CONFIRMED,
    labels.CONFIRMED,
}
ROWS_SCHEMA = "s0-wp23-explore-rows-1"
COUNT_KEYS = (
    "rows",
    "theorem_agreements",
    "expectation_agreements",
    "negative_inputs",
    "negative_inputs_failing_cancellation",
    "nonnegative_inputs",
    "nonnegative_inputs_satisfying_cancellation",
)


@dataclass(frozen=True)
class Paths:
    """Where the records are, under one root (the spike, or a temporary copy of it)."""

    root: pathlib.Path
    store_override: pathlib.Path | None = None  # the confirm tool shows the store it was told to write, never a default

    @classmethod
    def under(cls, root, store=None) -> "Paths":
        return cls(pathlib.Path(root), None if store is None else pathlib.Path(store))

    results = property(lambda self: self.root / "lean/captures/results.json")
    report = property(lambda self: self.root / "audit/report.json")
    comparator = property(lambda self: self.root / "audit/comparator.json")
    roundtrip = property(lambda self: self.root / "reconstruct/out/roundtrip.json")
    roundtrip_lean = property(lambda self: self.root / "reconstruct/out/Roundtrip.lean")
    corrected_binding = property(lambda self: self.root / "reconstruct/out/corrected.json")
    rows = property(lambda self: self.root / "explore/out/rows.json")
    reflection = property(lambda self: self.root / "reflect/out/reflection.json")
    baseline_record = property(lambda self: self.root / "reflect/out/magnitude.json")
    cancellation_record = property(lambda self: self.root / "reflect/out/cancellation.json")
    designated = property(lambda self: self.root / "intent/designated_user.json")
    store = property(lambda self: self.store_override or self.root / "intent/store")
    out_dir = property(lambda self: self.root / "intent/out")

    def rel(self, path) -> str:
        try:
            return pathlib.Path(path).relative_to(self.root).as_posix()
        except ValueError:
            return pathlib.Path(path).as_posix()


# The files the audit hashed, as the host re-hashes them. Audit.lean is a fixed text the audit generates. Statements.lean
# (generated in a shell function) and the image digest cannot be recomputed here: for those only `current == recorded` is
# required, and the limit is stated in DELIVERY.md.
LIVE_SOURCES = {
    "Claims.lean": "lean/SignLoss/Claims.lean",
    "Refutation.lean": "lean/SignLoss/Refutation.lean",
    "Roundtrip.lean": "reconstruct/out/Roundtrip.lean",
}
LIVE_INPUTS = {"statements.sh": "lean/inside/statements.sh"}
AUDIT_LEAN_TEXT = "import SignLoss.Claims\nimport SignLoss.Refutation\nimport Roundtrip\n"
PIN_FILES = ["lean/lean-toolchain", "lean/lake-manifest.json", "lean/captures/source-pin.txt"]


def evidence_files(key: str) -> list[str]:
    """The files a status reads, relative to the root. The comparator is in none of them."""
    fresh = [*LIVE_SOURCES.values(), *LIVE_INPUTS.values()]
    return {
        "formal": ["lean/captures/results.json", "audit/report.json", *fresh, *PIN_FILES],
        "audit": ["audit/report.json", *fresh],
        "roundtrip": ["reconstruct/out/roundtrip.json", "reconstruct/out/Roundtrip.lean", "reflect/out/reflection.json"],
        "simulation": ["explore/out/rows.json"],
        "intent": ["intent/store", "intent/designated_user.json", "reflect/out/magnitude.json"],
    }[key]


# ---- small helpers -------------------------------------------------------------------------------------------------


def read_json(paths: Paths, path):
    """(object, None), or (None, cause). The cause names the file."""
    rel = paths.rel(path)
    try:
        text = pathlib.Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None, f"{rel} is missing"
    except OSError as err:
        return None, f"{rel} is unreadable: {err}"
    try:
        data = json.loads(text)
    except ValueError as err:
        return None, f"{rel} is unreadable: not valid JSON ({err})"
    if not isinstance(data, dict):
        return None, f"{rel} is unreadable: not a JSON object"
    return data, None


def _const_labels(key: str) -> list[dict]:
    """The reviewers' constants a status always carries, in `labels` only: a label is never part of the state text."""

    def one(field, text):
        return {"source": None, "field": field, "text": text}

    return {
        "formal": [one("still_trusted", labels.STILL_TRUSTED)],
        "audit": [one("route_b", labels.ROUTE_B), one("still_trusted", labels.STILL_TRUSTED)],
        "roundtrip": [one("u3_theorems", labels.U3_THEOREMS)],
    }.get(key, [])


def _status(key, state, text, *, cause=None, files=None, label_list=None, details=None, **extra) -> dict:
    assert state in STATES
    out = {
        "key": key,
        "title": labels.STATUS_TITLES[key],
        "state": state,
        "text": text,
        "cause": cause,
        "evidence_files": list(files if files is not None else evidence_files(key)),
        "labels": list(label_list or []),
        "details": details or {},
    }
    out.update(extra)
    return out


def _failed(key, failures, no_results, *, files=None, label_list=None, details=None, ok_text="", **extra) -> dict:
    """Aggregate: a definite failure is `not established`; otherwise a no-result is `no result`; otherwise established."""
    label_list = [*(label_list or []), *_const_labels(key)]
    if failures:
        cause = "; ".join(dict.fromkeys(failures + no_results))
        return _status(key, labels.NOT_ESTABLISHED, labels.NOT_ESTABLISHED, cause=cause, files=files, label_list=label_list, details=details, **extra)
    if no_results:
        cause = "; ".join(dict.fromkeys(no_results))
        return _status(key, labels.NO_RESULT, labels.NO_RESULT, cause=cause, files=files, label_list=label_list, details=details, **extra)
    return _status(key, labels.ESTABLISHED, ok_text, files=files, label_list=label_list, details=details, **extra)


def _kind(result) -> str:
    """'accepted' | 'no result' | 'other' for a result word in the Lean-side records (every other word is simply not accepted)."""
    if result == "accepted":
        return "accepted"
    if isinstance(result, str) and result.startswith("no result"):
        return "no result"
    return "other"


def _record_hash(record: dict) -> str:
    import loader  # the reflector's own hash definition; the path is set below

    return loader.record_hash(record)


def _sha256(path) -> str | None:
    try:
        return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


# ---- formal statement and proof checked ------------------------------------------------------------------------------

ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def _route_a(entry, rel) -> tuple[str, str | None]:
    """(result word, cause) for one declaration's route (a) record."""
    result = entry.get("result")
    kind = _kind(result)
    if kind == "accepted":
        bad = []
        if entry.get("statement_check") != "matched":
            bad.append(f"statement_check is {entry.get('statement_check')!r}")
        if entry.get("structural_check") != "equal":
            bad.append(f"structural_check is {entry.get('structural_check')!r}")
        if not _is_int(entry.get("exit_code"), 0):
            bad.append(f"exit_code is {entry.get('exit_code')!r}")
        if not set(entry.get("axioms", [])) <= ALLOWED_AXIOMS:
            bad.append("axioms outside the allowlist")
        if bad:
            return "rejected", f"route (a): {entry.get('name')}: accepted but " + ", ".join(bad) + f" in {rel}"
        return "accepted", None
    if kind == "no result":
        return str(result), f"route (a): {entry.get('name')}: {result}"
    return str(result), f"route (a): {entry.get('name')} is {result!r} in {rel}"


# freshness inputs that cannot be re-hashed here but must still be listed (only current == recorded is checked for them)
REQUIRED_EXTRA_INPUTS = ("Audit.lean", "Statements.lean", "image")


def freshness_problems(paths: Paths, report: dict) -> list[str]:
    """Re-hash, on the host, the sources and inputs the audit says it hashed, and compare. Every problem is a string."""
    fr = report.get("freshness")
    if not isinstance(fr, dict):
        return ["the audit record carries no freshness block"]
    problems = []
    if fr.get("fresh") is not True:
        problems.append("the audit is stale (its sources changed after it ran)")
    for group, live in (("sources", LIVE_SOURCES), ("inputs", LIVE_INPUTS)):
        block = fr.get(group)
        if not isinstance(block, dict):
            problems.append(f"freshness.{group} is missing from the audit record")
            continue
        for name in (*live, *(REQUIRED_EXTRA_INPUTS if group == "inputs" else ())):
            if name not in block:
                problems.append(f"freshness.{group} does not list {name}, so the audit did not hash it")
        for name, entry in block.items():
            entry = entry if isinstance(entry, dict) else {}
            current, recorded = entry.get("current"), entry.get("recorded")
            if not isinstance(current, str) or not isinstance(recorded, str) or current != recorded:
                problems.append(f"{name}: current differs from recorded in the audit's own freshness block")
            if name in live:
                live_hash = _sha256(paths.root / live[name])
                if live_hash is None:
                    problems.append(f"{live[name]} is missing, so the hash of {name} cannot be recomputed")
                elif live_hash != recorded:
                    problems.append(f"{live[name]} hashes to {live_hash[:12]}, not the {str(recorded)[:12]} the audit recorded (changed after the audit)")
            elif group == "inputs" and name == "Audit.lean":
                if hashlib.sha256(AUDIT_LEAN_TEXT.encode()).hexdigest() != recorded:
                    problems.append("Audit.lean: the recorded hash is not that of the generated text")
    return problems


def pin_problems(paths: Paths, results: dict) -> list[str]:
    """results.json's Lean and Mathlib pins against the pins committed in lean/."""
    problems = []
    rev, version = results.get("mathlib_rev"), results.get("lean_version")
    pin_rel = "lean/captures/source-pin.txt"
    pin = tool = None
    try:
        for line in (paths.root / pin_rel).read_text(encoding="utf-8").splitlines():
            if line.startswith("pin: ") and pin is None:
                pin = line[5:].strip()
            if line.startswith("lean_toolchain: ") and tool is None:
                tool = line[16:].strip()
    except OSError as err:
        problems.append(f"pin check: {pin_rel} is unreadable: {err}")
    if pin is not None and rev != pin:
        problems.append(f"pin check: results.json's mathlib_rev {rev!r} is not the pin {pin!r} in {pin_rel}")
    if tool is not None and version != tool:
        problems.append(f"pin check: results.json's lean_version is not the lean_toolchain in {pin_rel}")
    manifest, cause = read_json(paths, paths.root / "lean/lake-manifest.json")
    if manifest is None:
        problems.append(f"pin check: {cause}")
    else:
        revs = [p.get("rev") for p in manifest.get("packages", []) if isinstance(p, dict) and p.get("name") == "mathlib"]
        if revs != [rev]:
            problems.append(f"pin check: lean/lake-manifest.json's mathlib rev {revs!r} is not results.json's {rev!r}")
    try:
        chain = (paths.root / "lean/lean-toolchain").read_text(encoding="utf-8").strip()
    except OSError as err:
        problems.append(f"pin check: lean/lean-toolchain is unreadable: {err}")
    else:
        number = chain.rsplit(":v", 1)[-1] if ":v" in chain else None
        if number is None or not isinstance(version, str) or f"(version {number}," not in version:
            problems.append(f"pin check: lean/lean-toolchain {chain!r} does not match results.json's lean_version")
    return problems


def _load_formal(paths: Paths) -> dict:
    results, cause_a = read_json(paths, paths.results)
    report, cause_b = read_json(paths, paths.report)
    return {
        "results": results,
        "cause_a": cause_a,
        "report": report,
        "cause_b": cause_b,
        "pins": pin_problems(paths, results) if results is not None else [],
        # route (b) is read once, as the audit status: a formal row is established only if this is
        "audit": audit_status(paths),
    }


def _dict_rows(record) -> list[dict]:
    """The dict entries of a record's `declarations` list, whatever else is there (nothing if it is not a list)."""
    rows = record.get("declarations") if isinstance(record, dict) else None
    return [d for d in rows if isinstance(d, dict)] if isinstance(rows, list) else []


def _declaration_row(paths: Paths, name: str, ev: dict) -> dict:
    """One declaration's formal status, from route (a) and route (b) records, each route named."""
    routes = {"a": "missing", "b": "missing"}
    failures: list[str] = []
    no_results: list[str] = []
    file_ = None
    # route (a)
    if ev["results"] is None:
        failures.append(f"route (a): {ev['cause_a']}")
    else:
        entry = next((d for d in ev["results"].get("declarations", []) if d.get("name") == name), None)
        if entry is None:
            failures.append(f"route (a): no record for {name} in {paths.rel(paths.results)}")
        else:
            file_ = entry.get("file")
            routes["a"], cause = _route_a(entry, paths.rel(paths.results))
            if cause:
                (no_results if _kind(routes["a"]) == "no result" else failures).append(cause)
        failures.extend(f"route (a): {p}" for p in ev["pins"])
    # route (b) is the audit status's verdict and nothing else: one implementation of its preconditions (route_b_verdict)
    scope = None
    p2_note = None
    audit = ev["audit"]
    if ev["report"] is None:
        failures.append(f"route (b): {ev['cause_b']}")
    else:
        report = ev["report"]
        rows_b = report.get("declarations") if isinstance(report.get("declarations"), list) else []
        entry = next((d for d in rows_b if isinstance(d, dict) and d.get("name") == name), None)
        if entry is None:
            failures.append(f"route (b): no row for {name} in {paths.rel(paths.report)}")
        else:
            scope = entry.get("scope")
            if isinstance(entry.get("p2_note"), str) and entry["p2_note"].strip():
                p2_note = {**labels.read_label(paths.rel(paths.report), "p2_note", entry["p2_note"]), "declaration": name}
            routes["b"] = "accepted" if audit["state"] == labels.ESTABLISHED else "no result" if audit["state"] == labels.NO_RESULT else "rejected"
        if audit["state"] != labels.ESTABLISHED:
            (no_results if audit["state"] == labels.NO_RESULT else failures).append(f"route (b): {audit['cause']}")
        # the file route (a) checked this declaration from must be a file the audit hashed
        sources = (report.get("freshness") or {}).get("sources") if isinstance(report.get("freshness"), dict) else None
        hashed = set(sources) if isinstance(sources, dict) else set()
        if file_ is not None and pathlib.PurePosixPath(file_).name not in hashed:
            failures.append(f"route (b): {name} was checked from {file_}, which the audit did not hash")
    # the claim wording the results record carries for this declaration
    claim_label = None
    claim_cause = None
    if ev["results"] is not None:
        for i, claim in enumerate(ev["results"].get("claims", [])):
            if claim.get("evidence") == name:
                if claim.get("status") == labels.REFUTED:
                    claim_label = labels.read_label(paths.rel(paths.results), f"claims[{i}].status", claim["status"])
                else:
                    claim_cause = f"{name}: the record words its claim {claim.get('status')!r}, not {labels.REFUTED!r}"
    if claim_cause:
        failures.append(claim_cause)
    if name in labels.REFUTATION_DECLARATIONS and claim_label is None and not claim_cause:
        failures.append(f"{name} needs a claim entry in results.json worded {labels.REFUTED!r}; there is none")
    if claim_label is not None and name not in labels.REFUTATION_DECLARATIONS:
        failures.append(f"{name}: a claim entry words it {labels.REFUTED!r}, but it is not a refutation declaration")
    state = labels.NOT_ESTABLISHED if failures else (labels.NO_RESULT if no_results else labels.ESTABLISHED)
    if state == labels.ESTABLISHED:
        text = claim_label["text"] if claim_label else labels.CHECKED
    else:
        text = state
    cause = "; ".join(dict.fromkeys(failures + no_results)) or None
    row = {
        "name": name,
        "file": file_,
        "routes": routes,
        "state": state,
        "text": text,
        "cause": cause,
        "route_names": {r: labels.ROUTE_NAMES[r] for r in ("a", "b")},
    }
    row["labels"] = _row_labels(scope)
    row["p2_note"] = p2_note
    if claim_label:
        row["claim_label"] = claim_label
    return row


def _row_labels(scope) -> list[dict]:
    """The labels that scope one audit row: route (b) for all, plus the one its scope earns."""
    out = [{"source": None, "field": "route_b", "text": labels.ROUTE_B}]
    if scope in labels.SCOPE_LABELS:
        field, text = labels.SCOPE_LABELS[scope]
        out.append({"source": None, "field": field, "text": text})
    return out


def declaration_formal(paths: Paths, name: str) -> dict:
    """One named declaration's own formal status (U5's intent loop reads the corrected claim's this way)."""
    return _declaration_row(paths, name, _load_formal(paths))


def _corrected_lean():
    """The reconstruction's pure generator (reconstruct/corrected_lean.py): the same code the driver ran, so freshness is a regeneration."""
    recon = str(SPIKE / "reconstruct")
    if recon not in sys.path:
        sys.path.insert(0, recon)
    import corrected_lean

    return corrected_lean


def binding_problems(paths: Paths, claim: dict) -> list[str]:
    """Why the corrected claim's record is NOT bound to its declaration by a fresh, accepted Lean check (empty: it is). Each problem
    names the failed condition. Host code only: the binding record is read, the live record is re-hashed and the Lean text regenerated."""
    rel = paths.rel(paths.corrected_binding)
    binding, cause = read_json(paths, paths.corrected_binding)
    if binding is None:
        return [f"binding: {cause} (run.sh corrected makes it)"]
    cl = _corrected_lean()
    problems: list[str] = []
    if binding.get("record_type") != cl.RECORD_TYPE:
        problems.append(f"binding: record_type is {binding.get('record_type')!r}")
    inp = binding.get("input") if isinstance(binding.get("input"), dict) else {}
    # the live record: the binding must name THIS record
    live_rel = paths.rel(paths.cancellation_record)
    try:
        live_bytes = paths.cancellation_record.read_bytes()
        live = json.loads(live_bytes)
    except (OSError, ValueError) as err:
        live_bytes, live = None, None
        problems.append(f"binding: the corrected-claim record {live_rel} is unreadable ({type(err).__name__})")
    if live is not None:
        if not isinstance(live, dict) or live.get("record_sha256") != _record_hash(live):
            problems.append(f"binding: {live_rel}: record_sha256 is not the hash of the record")
        elif inp.get("record_sha256") != live["record_sha256"]:
            problems.append("binding is stale: its record hash is not the live corrected-claim record's (the record changed after the check)")
        if inp.get("record_file_sha256") != hashlib.sha256(live_bytes).hexdigest():
            problems.append("binding is stale: its record file hash is not the live corrected-claim record file's")
    # the declaration and the claim shown
    if binding.get("declaration") != claim["declaration"] or inp.get("declaration") != claim["declaration"]:
        problems.append(
            f"binding is for the declaration {binding.get('declaration')!r} (record: {inp.get('declaration')!r}), not the claim's {claim['declaration']!r}"
        )
    if inp.get("claim_id") != claim["claim_id"] or inp.get("claim_version") != claim["claim_version"]:
        problems.append(
            f"binding is for the claim {inp.get('claim_id')!r} version {inp.get('claim_version')!r}, not the one shown "
            f"({claim['claim_id']!r} version {claim['claim_version']!r})"
        )
    # the generated Lean text is what a fresh regeneration from the live record gives
    if isinstance(live, dict):
        try:
            text, statement = cl.generate(live)
        except cl.Refused as err:
            problems.append(f"binding: the live record no longer compiles ({err.name}: {err.detail})")
        else:
            if binding.get("generated_file_sha256") != cl.sha256_text(text):
                problems.append("binding is stale: its generated Lean hash is not a fresh regeneration from the live record's")
            if binding.get("generated_statement") != statement:
                problems.append("binding: its generated statement is not a fresh regeneration from the live record's")
    source = binding.get("claims_source") if isinstance(binding.get("claims_source"), dict) else {}
    claims_now = _sha256(paths.root / cl.CLAIMS_REL)
    if source.get("path") != cl.CLAIMS_REL or claims_now is None or source.get("sha256") != claims_now:
        problems.append(f"binding is stale: the claim file {cl.CLAIMS_REL} is not the one the check compiled")
    # Lean's result
    if binding.get("result") != "accepted":
        problems.append(f"the Lean check's result is {binding.get('result')!r}, not 'accepted'")
    if not _is_int(binding.get("exit_code"), 0):
        problems.append(f"the Lean check's exit_code is {binding.get('exit_code')!r}, not the integer 0")
    if not _is_int(binding.get("axioms_exit_code"), 0):
        problems.append(f"the axiom inventory's exit code is {binding.get('axioms_exit_code')!r}, not the integer 0")
    theorems = binding.get("theorems") if isinstance(binding.get("theorems"), list) else []
    named = [t.get("name") for t in theorems if isinstance(t, dict)]
    if sorted(map(str, named)) != sorted(cl.THEOREMS):
        problems.append(f"the binding's theorems are {named!r}, not {list(cl.THEOREMS)!r}")
    for t in theorems:
        if not isinstance(t, dict):
            continue
        bad = []
        if t.get("result") != "accepted":
            bad.append(f"result {t.get('result')!r}")
        if t.get("route") != "a":
            bad.append(f"route {t.get('route')!r}")
        if not _is_int(t.get("exit_code"), 0) or not _is_int(t.get("axioms_exit_code"), 0):
            bad.append("an exit code that is not the integer 0")
        if not isinstance(t.get("axioms"), list) or not set(t["axioms"]) <= ALLOWED_AXIOMS:
            bad.append("axioms outside the allowlist")
        if bad:
            problems.append(f"binding theorem {t.get('name')}: " + ", ".join(bad))
    # the tool and the image
    if binding.get("version_problem") is not None:
        problems.append(f"binding: version check: {binding.get('version_problem')}")
    lean_v, rev = binding.get("lean_version"), binding.get("mathlib_rev")
    if not isinstance(lean_v, str) or not isinstance(rev, str):
        problems.append("binding names no Lean version or Mathlib revision")
    else:
        problems.extend(p.replace("results.json's", "corrected.json's") for p in pin_problems(paths, {"mathlib_rev": rev, "lean_version": lean_v}))
    digest = binding.get("image_digest")
    if not (isinstance(digest, str) and digest.startswith("sha256:") and len(digest) == 71):
        problems.append(f"binding names no image digest ({digest!r})")
    if binding.get("caveat") != cl.CAVEAT:
        problems.append("binding carries no caveat, or not the one this check is labelled with")
    return problems


def corrected_formal(paths: Paths, claim: dict) -> dict:
    """The corrected claim's formal status. `established` only if (1) its declaration is established, as `declaration_formal` says,
    (2) the binding record (reconstruct/out/corrected.json: the record's statement, compiled and checked by Lean against the
    declaration, route (a)) exists and is fresh and accepted with exit code 0, and (3) it is for the claim shown. Otherwise
    `not established`, its cause naming what failed. So "checked by Lean" means Lean checked the statement the record states."""
    row = declaration_formal(paths, claim["declaration"])
    problems = binding_problems(paths, claim)
    rel = paths.rel(paths.corrected_binding)
    binding, _ = read_json(paths, paths.corrected_binding)
    row = dict(row)
    row["binding"] = {
        "source": rel,
        "bound": not problems,
        "problems": problems,
        "route": "a",
        "statement": binding.get("generated_statement") if binding else None,
        "result": binding.get("result") if binding else None,
        "exit_code": binding.get("exit_code") if binding else None,
        "lean_version": binding.get("lean_version") if binding else None,
        "generated_file_sha256": binding.get("generated_file_sha256") if binding else None,
        "caveat": binding.get("caveat") if binding else None,
    }
    if problems and row["state"] == labels.ESTABLISHED:
        row["state"] = labels.NOT_ESTABLISHED
        row["text"] = labels.NOT_ESTABLISHED
        row["cause"] = "the record's statement is not bound to its declaration by a Lean check: " + "; ".join(problems)
    elif not problems and isinstance(binding, dict) and isinstance(binding.get("caveat"), str):
        row["labels"] = [*row.get("labels", []), labels.read_label(rel, "caveat", binding["caveat"])]
    return row


def formal_status(paths: Paths) -> dict:
    ev = _load_formal(paths)
    # The declarations route (a) ran on are the named ones. Without that record the audit's rows name them (each then reads
    # "not established": route (a) is missing). The audit also replays the round trip's theorems; those belong to that status.
    source = ev["results"] if ev["results"] is not None else ev["report"]
    names = [d["name"] for d in _dict_rows(source) if "name" in d]
    label_list = []
    if ev["results"] is not None and isinstance(ev["results"].get("caveat"), str):
        label_list.append(labels.read_label(paths.rel(paths.results), "caveat", ev["results"]["caveat"]))
    seen = set()
    for d in _dict_rows(ev["report"]):
        note = d.get("p2_note")
        if isinstance(note, str) and note not in seen:
            seen.add(note)
            label_list.append(labels.read_label(paths.rel(paths.report), "p2_note", note))
    rows = [_declaration_row(paths, n, ev) for n in names]
    for row in rows:
        if "claim_label" in row:
            label_list.append(row["claim_label"])
    if not rows:
        causes = [c for c in (ev["cause_a"], ev["cause_b"]) if c] or ["no declaration records"]
        return _status("formal", labels.NOT_ESTABLISHED, labels.NOT_ESTABLISHED, cause="; ".join(causes), label_list=label_list, declarations=[])
    failures = [r["cause"] for r in rows if r["state"] == labels.NOT_ESTABLISHED]
    no_results = [r["cause"] for r in rows if r["state"] == labels.NO_RESULT]
    ok = (
        "each declaration is checked on route (a) and route (b), with the route named on its row; "
        "the unrestricted cancellation reads " + labels.REFUTED
    )
    return _failed("formal", failures, no_results, label_list=label_list, ok_text=ok, declarations=rows)


# ---- export audit ----------------------------------------------------------------------------------------------------


REPLAY_TOOLS = ("leanchecker", "leanchecker-paranoid", "lean4lean")


def _is_int(value, expected) -> bool:
    return type(value) is int and value == expected


def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def route_b_verdict(paths: Paths, report) -> dict:
    """The ONLY implementation of route (b)'s preconditions. `state` is established / not established / no result and
    `cause` names every failing precondition. The audit status reads this; a formal row reads the audit status.

    Established only if: the audit's top level passed and names route b; exactly the three replay tools appear, each once,
    each ran on the hash-verified export, accepted it and exited 0; the audit export is present, exited 0 and is hash-verified
    on the host; the audit's own route_b_replay is accepted, it did not consult the comparator, and the export holds
    declarations; the audit is fresh (recomputed on the host); and every declaration entry is a row that is a member of the
    export, within the axiom allowlist, structurally equal to its source type, route b, and accepted (the replay is
    all-or-nothing, so one bad row fails every row)."""
    failures: list[str] = []
    no_results: list[str] = []
    tool_rows: list[dict] = []
    if not isinstance(report, dict):
        return {"state": labels.NOT_ESTABLISHED, "cause": "the audit record is not a JSON object", "failures": ["not an object"], "no_results": [], "tools": []}
    result = report.get("result")
    if result != "pass":
        (no_results if _kind(result) == "no result" else failures).append(f"the audit result is {result!r}")
    if report.get("route") != "b":
        failures.append(f"the audit record names route {report.get('route')!r}, not 'b'")
    # the replay tools: exactly the three named, each once
    tools = report.get("tools")
    if not isinstance(tools, list):
        failures.append("the audit record lists no replay tools")
        tools = []
    names = [t.get("tool") if isinstance(t, dict) else None for t in tools]
    for expected in REPLAY_TOOLS:
        if names.count(expected) != 1:
            failures.append(f"replay tool {expected} appears {names.count(expected)} times, once expected")
    for n in names:
        if n not in REPLAY_TOOLS:
            failures.append(f"unknown replay tool {n!r}")
    for i, t in enumerate(tools):
        if not isinstance(t, dict):
            failures.append(f"replay tool entry {i} is not a record")
            continue
        name = t.get("tool")
        tool_rows.append(
            {k: t.get(k) for k in ("tool", "version", "command", "exit_code", "result", "cause", "report_file", "report_sha256", "binary_sha256")}
        )
        kind = _kind(t.get("result"))
        if kind == "no result":
            no_results.append(f"replay {name}: {t.get('result')}" + (f" ({t.get('cause')})" if t.get("cause") else ""))
        elif kind != "accepted":
            failures.append(f"replay {name}: {t.get('result')!r}")
        else:
            if t.get("ran") is not True or t.get("hash_verified") is not True:
                failures.append(f"replay {name}: did not run on the verified export")
            if not _is_int(t.get("exit_code"), 0):
                failures.append(f"replay {name}: exit code {t.get('exit_code')!r}")
            if not (_text(t.get("report_sha256")) and _text(t.get("version")) and _text(t.get("command"))):
                failures.append(f"replay {name}: version, command or report missing")
    # the export
    exports = report.get("exports")
    if not isinstance(exports, dict) or not isinstance(exports.get("audit"), dict):
        failures.append("no record of the audit export")
    for label, e in (exports.items() if isinstance(exports, dict) else ()):
        if not isinstance(e, dict):
            continue
        if not _is_int(e.get("exit_code"), 0):
            failures.append(f"export {label}: exit code {e.get('exit_code')!r}")
        if e.get("hash_verified") is not True or not _text(e.get("sha256")) or e.get("sha256") != e.get("sha256_host"):
            failures.append(f"export {label}: hash not verified on the host")
    fs = report.get("formal_status") if isinstance(report.get("formal_status"), dict) else {}
    if fs.get("comparator_consulted") is not False:
        failures.append("the audit record does not say the comparator was left out")
    if fs.get("route_b_replay") != "accepted":
        failures.append(f"route_b_replay is {fs.get('route_b_replay')!r}")
    count = report.get("export_declarations")
    if type(count) is not int or count <= 0:
        failures.append("the export holds no declarations")
    failures.extend(freshness_problems(paths, report))
    # every declaration row
    rows = report.get("declarations")
    if not isinstance(rows, list) or not rows:
        failures.append("no declaration rows")
        rows = []
    for i, d in enumerate(rows):
        if not isinstance(d, dict):
            failures.append(f"declaration entry {i} is not a row")
            continue
        n = d.get("name")
        if d.get("route") != "b":
            failures.append(f"{n}: the row names route {d.get('route')!r}")
        if d.get("member") is not True:
            failures.append(f"{n} is not a member of the export")
        if d.get("axioms_within_allowlist") is not True:
            failures.append(f"{n}: axioms outside the allowlist")
        structural = d.get("structural_type")
        if not isinstance(structural, dict) or structural.get("result") != "equal":
            failures.append(f"{n}: structural type check is not equal")
        if d.get("result") != "accepted":
            reasons = [r for r in (d.get("reasons") if isinstance(d.get("reasons"), list) else []) if isinstance(r, str)]
            text = f"{n}: {d.get('result')!r}" + (f" ({'; '.join(reasons)})" if reasons else "")
            (no_results if _kind(d.get("result")) == "no result" or any("no result" in r for r in reasons) else failures).append(text)
    state = labels.NOT_ESTABLISHED if failures else (labels.NO_RESULT if no_results else labels.ESTABLISHED)
    cause = "; ".join(dict.fromkeys(failures + no_results)) or None
    return {"state": state, "cause": cause, "failures": failures, "no_results": no_results, "tools": tool_rows}


def audit_status(paths: Paths) -> dict:
    report, cause = read_json(paths, paths.report)
    rel = paths.rel(paths.report)
    if report is None:
        return _failed("audit", [cause], [])
    failures: list[str] = []
    no_results: list[str] = []
    label_list = []
    for field in ("caveat", "replay_semantics"):
        if isinstance(report.get(field), str) and report[field].strip():
            label_list.append(labels.read_label(rel, field, report[field]))
        else:
            failures.append(f"{rel} carries no {field}")
    verdict = route_b_verdict(paths, report)
    failures.extend(verdict["failures"])
    no_results.extend(verdict["no_results"])
    tool_rows = verdict["tools"]
    exports = report.get("exports") if isinstance(report.get("exports"), dict) else {}
    export_rows = [
        {"label": label, "sha256": e.get("sha256"), "bytes": e.get("bytes"), "exit_code": e.get("exit_code"), "command": e.get("command"), "hash_verified": e.get("hash_verified")}
        for label, e in exports.items()
        if isinstance(e, dict)
    ]
    membership = {
        d.get("name"): {
            "member": d.get("member"),
            "kind": d.get("kind"),
            "axioms": d.get("axioms"),
            "axioms_within_allowlist": d.get("axioms_within_allowlist"),
            "closure_size": d.get("closure_size"),
            "result": d.get("result"),
        }
        for d in _dict_rows(report)
    }
    details = {
        "export_sha256": exports["audit"].get("sha256") if isinstance(exports.get("audit"), dict) else None,
        "exports": export_rows,
        "tools": tool_rows,
        "membership": membership,
        "rows": [
            {"name": d.get("name"), "scope": d.get("scope"), "result": d.get("result"), "labels": _row_labels(d.get("scope"))}
            for d in _dict_rows(report)
        ],
        "allowed_axioms": report.get("allowed_axioms"),
        "scope": report.get("scope"),
    }
    ok = "passed: the whole export was replayed by three checkers and every named declaration is a member"
    return _failed("audit", failures, no_results, label_list=label_list, details=details, ok_text=ok)


# ---- reflection round trip checked -----------------------------------------------------------------------------------


def roundtrip_status(paths: Paths) -> dict:
    record, cause = read_json(paths, paths.roundtrip)
    rel = paths.rel(paths.roundtrip)
    if record is None:
        return _failed("roundtrip", [cause], [])
    failures: list[str] = []
    no_results: list[str] = []
    label_list = []
    if isinstance(record.get("caveat"), str) and record["caveat"].strip():
        label_list.append(labels.read_label(rel, "caveat", record["caveat"]))
    else:
        failures.append(f"{rel} carries no caveat")
    if record.get("record_type") != "glassbox.roundtrip":
        failures.append(f"record_type is {record.get('record_type')!r}")
    overall = record.get("overall")
    if overall != "pass":
        (no_results if _kind(overall) == "no result" else failures).append(f"overall is {overall!r}")
    if record.get("version_problem") is not None:
        failures.append(f"version check: {record.get('version_problem')}")
    if record.get("refused_files"):
        failures.append(f"refused files: {record.get('refused_files')}")
    if (record.get("imported_side_check") or {}).get("ok") is not True:
        failures.append("the imported-side check is not ok")
    theorems = record.get("theorems") if isinstance(record.get("theorems"), list) else []
    if not theorems:
        failures.append("no theorem rows")
    rows = []
    for t in theorems:
        rows.append({"name": t.get("name"), "route": t.get("route"), "result": t.get("result"), "axioms": t.get("axioms"), "exit_code": t.get("exit_code")})
        kind = _kind(t.get("result"))
        if kind == "no result":
            no_results.append(f"{t.get('name')}: {t.get('result')}")
        elif kind != "accepted":
            failures.append(f"{t.get('name')}: {t.get('result')!r}")
        elif t.get("route") != "a":
            failures.append(f"{t.get('name')}: route {t.get('route')!r}, route (a) expected")
    named = record.get("generated_file_sha256")
    actual = _sha256(paths.roundtrip_lean)
    if not named:
        failures.append("generated_file_sha256 is missing")
    elif actual is None:
        failures.append(f"{paths.rel(paths.roundtrip_lean)} is missing, so generated_file_sha256 cannot be checked")
    elif actual != named:
        failures.append(f"{paths.rel(paths.roundtrip_lean)} does not match generated_file_sha256 (changed after the check)")
    # bound to the CURRENT reflection record of the declaration it checks
    reflection, rcause = read_json(paths, paths.reflection)
    inp = record.get("input") if isinstance(record.get("input"), dict) else {}
    if reflection is None:
        failures.append(f"the current reflection record: {rcause}")
    else:
        if reflection.get("record_sha256") != _record_hash(reflection):
            failures.append(f"{paths.rel(paths.reflection)}: record_sha256 is not the hash of the record")
        if inp.get("declaration") != reflection.get("declaration"):
            failures.append(f"input.declaration {inp.get('declaration')!r} is not the current reflection's {reflection.get('declaration')!r}")
        if inp.get("reflection_id") != reflection.get("reflection_id"):
            failures.append(f"input.reflection_id {inp.get('reflection_id')!r} is not the current reflection's {reflection.get('reflection_id')!r}")
        if inp.get("record_sha256") != reflection.get("record_sha256"):
            failures.append("input.record_sha256 is not the current reflection record's record_sha256")
    details = {
        "theorems": rows,
        "generated_statement": record.get("generated_statement"),
        "reflection_id": (record.get("input") or {}).get("reflection_id"),
        "generated_file_sha256": named,
        "limit": labels.U3_THEOREMS,
    }
    ok = "checked by Lean (route a) for this one generated instance"
    return _failed("roundtrip", failures, no_results, label_list=label_list, details=details, ok_text=ok)


# ---- simulation agreement --------------------------------------------------------------------------------------------


def _fraction(text):
    try:
        return Fraction(str(text))
    except (ValueError, ZeroDivisionError):
        return None


def simulation_status(paths: Paths) -> dict:
    record, cause = read_json(paths, paths.rows)
    rel = paths.rel(paths.rows)
    if record is None:
        return _failed("simulation", [cause], [])
    failures: list[str] = []
    label_list = []
    if record.get("evidence_note") == labels.SIMULATION:
        label_list.append(labels.read_label(rel, "evidence_note", record["evidence_note"]))
    else:
        failures.append(f"{rel}: evidence_note is missing or not the reviewed wording (labels.SIMULATION)")
    if record.get("schema") != ROWS_SCHEMA:
        failures.append(f"schema is {record.get('schema')!r}")
    rows = record.get("rows") if isinstance(record.get("rows"), list) else []
    if not rows:
        failures.append("no rows")
    computed = dict.fromkeys(COUNT_KEYS, 0)
    for r in rows:
        x, lhs, rhs = _fraction(r.get("input")), _fraction(r.get("lhs")), _fraction(r.get("rhs"))
        if None in (x, lhs, rhs) or not isinstance(r.get("theorem_agrees"), bool) or not isinstance(r.get("expectation_agrees"), bool):
            failures.append(f"row {r.get('sample_id')}: not an exact row")
            continue
        if r["theorem_agrees"] != (lhs == rhs):
            failures.append(f"row {r['sample_id']}: theorem_agrees contradicts left = right")
        if r["expectation_agrees"] != (lhs == x):
            failures.append(f"row {r['sample_id']}: expectation_agrees contradicts left = input")
        computed["rows"] += 1
        computed["theorem_agreements"] += int(r["theorem_agrees"])
        computed["expectation_agreements"] += int(r["expectation_agrees"])
        if x < 0:
            computed["negative_inputs"] += 1
            computed["negative_inputs_failing_cancellation"] += int(not r["expectation_agrees"])
        else:
            computed["nonnegative_inputs"] += 1
            computed["nonnegative_inputs_satisfying_cancellation"] += int(r["expectation_agrees"])
    recorded = record.get("counts") if isinstance(record.get("counts"), dict) else {}
    for k in COUNT_KEYS:
        if recorded.get(k) != computed[k]:
            failures.append(f"counts disagree with the rows: {k} recorded {recorded.get(k)!r}, rows give {computed[k]}")
    n = computed["rows"]
    if n and computed["theorem_agreements"] != n:
        failures.append(f"{n - computed['theorem_agreements']} of {n} sample points disagree with the theorem")
    details = {
        "population": record.get("population"),
        "theorem_agreements": {"agree": computed["theorem_agreements"], "of": n},
        "expectation_agreements": {"agree": computed["expectation_agreements"], "of": n},
        "negative_inputs_failing_expectation": {"count": computed["negative_inputs_failing_cancellation"], "of": computed["negative_inputs"]},
        "counts": computed,
        "scope": labels.SIMULATION,
    }
    ok = (
        f"agreement on this grid ({record.get('population')}): {computed['theorem_agreements']} of {n} points agree with the "
        f"theorem, {computed['expectation_agreements']} of {n} with the initial expectation (the two are separate comparisons)"
    )
    return _failed("simulation", failures, [], label_list=label_list, details=details, ok_text=ok)


# ---- user intent confirmed -------------------------------------------------------------------------------------------


_INTENT_LABELS = [
    {"source": None, "field": "identity_check", "text": labels.IDENTITY_CHECK},
    {"source": None, "field": "confirm_action", "text": labels.CONFIRM_ACTION},
]


def intent_status(paths: Paths, claim: dict | None = None) -> dict:
    """From the confirmation store and the current claim. `claim` overrides the current claim (for a planted change)."""
    from intent import choices, store

    files = evidence_files("intent")
    try:
        if claim is None:
            claim = choices.current_claim(paths, paths.store)
    except Exception as err:  # the claim's own record is missing, refused by the loader, or malformed
        return _status("intent", labels.NOT_ESTABLISHED, labels.NOT_ESTABLISHED, cause=f"the current claim cannot be loaded: {type(err).__name__}: {err}", files=files)
    if claim.get("record"):
        files = files + [claim["record"]] if claim["record"] not in files else files
    try:
        role = store.designated_role(paths.designated)
    except store.ConfirmationRefused as err:
        return _status("intent", labels.NOT_ESTABLISHED, labels.NOT_ESTABLISHED, cause=f"the designated role cannot be read: {err}", files=files)
    confirmations, revisions, problems = store.load_history(paths.store, role=role)
    if problems:
        return _status(
            "intent", labels.NOT_ESTABLISHED, labels.NOT_ESTABLISHED, cause="the store cannot be trusted: " + "; ".join(problems),
            files=files, label_list=_INTENT_LABELS,
        )
    state = store.confirmation_state(confirmations, claim, paths.root)
    return _status(
        "intent",
        state["state"],
        state["text"],
        files=files,
        label_list=_INTENT_LABELS,
        details={"claim": {k: claim[k] for k in ("claim_id", "claim_version", "reflection") if k in claim}, "revisions": len(revisions)},
        history=state["history"],
        confirmed=state["confirmed"],
    )


# ---- route (c): displayed, never read by a status ----------------------------------------------------------------------


def comparator_note(paths: Paths) -> dict:
    record, cause = read_json(paths, paths.comparator)
    results = []
    if record is not None:
        for a in record.get("attempts", []) if isinstance(record.get("attempts"), list) else []:
            results.append({"id": a.get("id"), "route": a.get("route"), "result": a.get("result"), "exit_code": a.get("exit_code"), "formal_checked": False})
    return {
        "evidence_only": True,
        "formal_checked": False,  # whatever the record says: route (c) is evidence only
        "note": labels.ROUTE_C,
        "file": paths.rel(paths.comparator),
        "results": results,
        "cause": cause,
    }


# ---- running a checker safely --------------------------------------------------------------------------------------------


def no_result(key: str, cause: str) -> dict:
    return _status(key, labels.NO_RESULT, labels.NO_RESULT, cause=cause, label_list=_const_labels(key))


def run_checker(key: str, fn, paths: Paths, timeout: float) -> dict:
    """Run one status checker; a crash, a timeout or a malformed result is `no result` with the cause, never a success."""
    box: dict = {}

    def target():
        try:
            box["value"] = fn(paths)
        except BaseException as err:  # any crash of the checker
            box["error"] = err

    worker = threading.Thread(target=target, daemon=True)
    worker.start()
    worker.join(timeout)
    if worker.is_alive():
        return no_result(key, f"the checker timed out after {timeout:g} s")
    if "error" in box:
        err = box["error"]
        return no_result(key, f"the checker crashed: {type(err).__name__}: {err}")
    value = box.get("value")
    if not isinstance(value, dict) or value.get("state") not in STATES or "text" not in value:
        return no_result(key, "the checker returned a malformed result")
    value.setdefault("key", key)
    value.setdefault("title", labels.STATUS_TITLES[key])
    return value


CHECKERS = {
    "formal": formal_status,
    "audit": audit_status,
    "roundtrip": roundtrip_status,
    "simulation": simulation_status,
    "intent": intent_status,
}


def compute_all(paths: Paths, checkers: dict | None = None, timeout: float = 120.0) -> list[dict]:
    """The five statuses, in order. `checkers` replaces named checkers (for a planted crash or timeout)."""
    table = dict(CHECKERS)
    table.update(checkers or {})
    return [run_checker(key, table[key], paths, timeout) for key in labels.STATUS_KEYS]
