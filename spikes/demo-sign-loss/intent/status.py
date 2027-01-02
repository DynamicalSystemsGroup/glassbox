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
    """'accepted' | 'no result' | 'rejected' | 'unknown' for a result word in the Lean-side records."""
    if result == "accepted":
        return "accepted"
    if isinstance(result, str) and result.startswith("no result"):
        return "no result"
    if result in ("rejected", "not accepted"):
        return "rejected"
    return "unknown"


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
        if entry.get("exit_code") != 0:
            bad.append(f"exit_code is {entry.get('exit_code')!r}")
        if not set(entry.get("axioms", [])) <= ALLOWED_AXIOMS:
            bad.append("axioms outside the allowlist")
        if bad:
            return "rejected", f"route (a): {entry.get('name')}: accepted but " + ", ".join(bad) + f" in {rel}"
        return "accepted", None
    if kind == "no result":
        return str(result), f"route (a): {entry.get('name')}: {result}"
    return str(result), f"route (a): {entry.get('name')} is {result!r} in {rel}"


def _route_b(entry, report) -> tuple[str, str | None]:
    result = entry.get("result")
    kind = _kind(result)
    name = entry.get("name")
    reasons = entry.get("reasons") or []
    if kind == "accepted":
        bad = []
        if entry.get("member") is not True:
            bad.append("not a member of the export")
        if entry.get("axioms_within_allowlist") is not True:
            bad.append("axioms outside the allowlist")
        if (entry.get("structural_type") or {}).get("result") != "equal":
            bad.append("structural type check is not equal")
        if bad:
            return "rejected", f"route (b): {name}: accepted but " + ", ".join(bad)
        return "accepted", None
    if any("no result" in r for r in reasons) or kind == "no result":
        return "no result", f"route (b): {name}: no result ({'; '.join(reasons) or result})"
    return str(result), f"route (b): {name} is {result!r}" + (f" ({'; '.join(reasons)})" if reasons else "")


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
        for name in live:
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
        "fresh": freshness_problems(paths, report) if report is not None else [],
    }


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
    # route (b): only rows of a fresh audit that did not consult the comparator count
    scope = None
    if ev["report"] is None:
        failures.append(f"route (b): {ev['cause_b']}")
    else:
        report = ev["report"]
        entry = next((d for d in report.get("declarations", []) if d.get("name") == name), None)
        if entry is None:
            failures.append(f"route (b): no row for {name} in {paths.rel(paths.report)}")
        else:
            scope = entry.get("scope")
            routes["b"], cause = _route_b(entry, report)
            if cause:
                (no_results if routes["b"] == "no result" else failures).append(cause)
            # the row's own guards (not left to the audit status): host-recomputed freshness, the comparator, the route
            failures.extend(f"route (b): {p}" for p in ev["fresh"])
            if (report.get("formal_status") or {}).get("comparator_consulted") is not False:
                failures.append("route (b): the audit record does not say the comparator was left out")
            if entry.get("route") != "b":
                failures.append(f"route (b): {name}'s row names route {entry.get('route')!r}")
        # the file route (a) checked this declaration from must be a file the audit hashed
        hashed = set(((report.get("freshness") or {}).get("sources") or {}))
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


def formal_status(paths: Paths) -> dict:
    ev = _load_formal(paths)
    # The declarations route (a) ran on are the named ones. Without that record the audit's rows name them (each then reads
    # "not established": route (a) is missing). The audit also replays the round trip's theorems; those belong to that status.
    source = ev["results"] if ev["results"] is not None else ev["report"]
    names = [d["name"] for d in (source or {}).get("declarations", []) if isinstance(d, dict) and "name" in d]
    label_list = []
    if ev["results"] is not None and isinstance(ev["results"].get("caveat"), str):
        label_list.append(labels.read_label(paths.rel(paths.results), "caveat", ev["results"]["caveat"]))
    seen = set()
    for d in (ev["report"] or {}).get("declarations", []):
        note = d.get("p2_note") if isinstance(d, dict) else None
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
    if report.get("route") != "b":
        failures.append(f"the audit record names route {report.get('route')!r}, not 'b'")
    result = report.get("result")
    if result != "pass":
        (no_results if _kind(result) == "no result" else failures).append(f"the audit result is {result!r}")
    failures.extend(freshness_problems(paths, report))
    fs = report.get("formal_status") or {}
    if fs.get("comparator_consulted") is not False:
        failures.append("the audit record does not say the comparator was left out")
    if fs.get("route_b_replay") != "accepted":
        failures.append(f"route_b_replay is {fs.get('route_b_replay')!r}")
    if not isinstance(report.get("export_declarations"), int) or report["export_declarations"] <= 0:
        failures.append("the export holds no declarations")
    exports = report.get("exports") if isinstance(report.get("exports"), dict) else {}
    if not isinstance(exports.get("audit"), dict):
        failures.append("no record of the audit export")
    export_rows = []
    for label, e in exports.items():
        if not isinstance(e, dict):
            continue
        export_rows.append(
            {"label": label, "sha256": e.get("sha256"), "bytes": e.get("bytes"), "exit_code": e.get("exit_code"), "command": e.get("command"), "hash_verified": e.get("hash_verified")}
        )
        if e.get("exit_code") != 0:
            failures.append(f"export {label}: exit code {e.get('exit_code')!r}")
        if e.get("hash_verified") is not True or not e.get("sha256") or e.get("sha256") != e.get("sha256_host"):
            failures.append(f"export {label}: hash not verified on the host")
    tool_rows = []
    tools = report.get("tools") if isinstance(report.get("tools"), list) else []
    if len(tools) < 3:
        failures.append(f"{len(tools)} replay tools recorded, three expected")
    for t in tools:
        name = t.get("tool")
        tool_rows.append(
            {
                "tool": name,
                "version": t.get("version"),
                "command": t.get("command"),
                "exit_code": t.get("exit_code"),
                "result": t.get("result"),
                "cause": t.get("cause"),
                "report_file": t.get("report_file"),
                "report_sha256": t.get("report_sha256"),
                "binary_sha256": t.get("binary_sha256"),
            }
        )
        kind = _kind(t.get("result"))
        if kind == "no result":
            no_results.append(f"replay {name}: {t.get('result')}" + (f" ({t.get('cause')})" if t.get("cause") else ""))
        elif kind != "accepted":
            failures.append(f"replay {name}: {t.get('result')!r}")
        else:
            if t.get("ran") is not True or t.get("hash_verified") is not True:
                failures.append(f"replay {name}: did not run on the verified export")
            if t.get("exit_code") != 0:
                failures.append(f"replay {name}: exit code {t.get('exit_code')!r}")
            if not t.get("report_sha256") or not t.get("version") or not t.get("command"):
                failures.append(f"replay {name}: version, command or report missing")
    membership = {}
    for d in report.get("declarations", []) if isinstance(report.get("declarations"), list) else []:
        membership[d.get("name")] = {
            "member": d.get("member"),
            "kind": d.get("kind"),
            "axioms": d.get("axioms"),
            "axioms_within_allowlist": d.get("axioms_within_allowlist"),
            "closure_size": d.get("closure_size"),
            "result": d.get("result"),
        }
        if d.get("member") is not True:
            failures.append(f"{d.get('name')} is not a member of the export")
        if d.get("axioms_within_allowlist") is not True:
            failures.append(f"{d.get('name')}: axioms outside the allowlist")
        if d.get("result") != "accepted":
            (no_results if any("no result" in r for r in d.get("reasons", [])) else failures).append(
                f"{d.get('name')}: {d.get('result')!r} ({'; '.join(d.get('reasons', []))})"
            )
    if not membership:
        failures.append("no declaration rows")
    details = {
        "export_sha256": (exports.get("audit") or {}).get("sha256"),
        "exports": export_rows,
        "tools": tool_rows,
        "membership": membership,
        "rows": [
            {"name": d.get("name"), "scope": d.get("scope"), "result": d.get("result"), "labels": _row_labels(d.get("scope"))}
            for d in report.get("declarations", [])
            if isinstance(d, dict)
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
    state = store.confirmation_state(confirmations, claim)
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
