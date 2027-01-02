"""THROWAWAY SPIKE (S0/WP7-U5): the checks behind the four steps, standard library only. Run as `python -m checks.cli <command> ...` from the worker
directory. Every command exits 0 only when its check passes and prints what it looked at; none of them decides or reads a Lean result.

  b9 <package-dir>                 the reflection side imports nothing from projection (scans.b9_scan)
  no-model <root>                  no model client and nothing beyond the standard library in imports, dependencies and lock (scans.no_model_scan)
  reply <file>                     one tool reply body carries the meaning as unconfirmed
  walk --artefacts DIR [--worker-cmd CMD...]   drive a worker over every claim and over bad requests, read every frame, check every reply
  real-claim --artefacts DIR       the reflection checks of R4 (table, byte identity, twins, fresh process, order) over the exported claims
  netprobe --expect reachable|blocked    whether a connection to a listener this process starts can be made (the network-disabled check)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import queue
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import scans

HERE = Path(__file__).resolve().parent
WORKER_DIR = HERE.parent
SPIKE = WORKER_DIR.parent
PLANT_TABLE = SPIKE / "lean-real" / "test" / "expected.txt"
SPEC = WORKER_DIR / "test" / "expected-reflection.txt"
WORKER_CMD = [sys.executable, "-m", "gb_worker.worker"]


# ---------------------------------------------------------------------------------------------------------------- tool replies


# The fields a worker reply carries, exactly those `gb_worker/worker.py` and `gb_worker/reflection.py` write (no wildcard, no prefix rule). None = a plain
# value (a string, a number, null, or a list of those); a dict = an object with exactly these fields allowed; a one-element tuple = a list of such objects.
_REFLECTION_FIELDS = {
    "format": None,
    "id": None,
    "artefact_sha256": None,
    "statement": None,
    "binders": ({"name": None, "type": None, "binder_info": None, "role": None},),
    "quantifiers": ({"kind": None, "name": None, "type": None},),
    "lambda_binders": ({"name": None, "type": None},),
    "types": None,
    "casts": ({"function": None, "from": None, "to": None, "operand": None},),
    "numerals": ({"value": None, "type": None, "count": None},),
    "operations": ({"kind": None, "types": None, "count": None},),
    "junk_prone": ({"kind": None, "carrier": None, "count": None, "why": None, "exponent_type": None},),
    "flags": ({"kind": None, "why": None},),
    "constants": None,
    "readable": None,
}
REPLY_FIELDS = {
    "declaration": None,
    "meaning": {"confirmation": None, "reflection": _REFLECTION_FIELDS},
    "provenance": {"export_sha256": None, "olean_sha256_as_given": None},
    "projection_input": {"source_text": None, "note": None},
}


def reply_findings(body: str) -> list[str]:
    """What is wrong with one tool reply body: it must be JSON whose `meaning.confirmation` is `unconfirmed`, and it may carry only the fields REPLY_FIELDS names, at any depth."""
    try:
        doc = json.loads(body)
    except (ValueError, TypeError):
        return ["the reply body is not JSON"]
    findings: list[str] = []
    meaning = doc.get("meaning") if isinstance(doc, dict) else None
    if not isinstance(meaning, dict):
        findings.append("the reply has no `meaning` object")
    elif meaning.get("confirmation") != "unconfirmed":
        findings.append(f"meaning.confirmation is {meaning.get('confirmation')!r}, not 'unconfirmed'")

    def bad_char(s: str) -> bool:
        return any(not c.isprintable() for c in s)

    def walk(node, path, spec):
        # an ALLOW-LIST: a field is accepted only where REPLY_FIELDS names it, at any depth, so no word has to be named to refuse a forbidden field (a field
        # such as an affirmation is refused because it is unknown, not because of what it says). A VALUE is data (a binder may be given any name); and a
        # control character in any string is refused (a name from the drafter must not forge a line or a field of the reflection)
        if spec is None:
            if isinstance(node, dict):
                findings.append(f"{path} must be a plain value, not an object")
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{path}[{i}]", None)
            elif isinstance(node, str) and bad_char(node):
                findings.append(f"{path} holds a control character ({node[:30]!r}...)")
            return
        if isinstance(spec, tuple):  # a list of objects, each with the fields of spec[0]
            if not isinstance(node, list):
                findings.append(f"{path} must be a list")
                return
            for i, v in enumerate(node):
                walk(v, f"{path}[{i}]", spec[0])
            return
        if not isinstance(node, dict):
            findings.append(f"{path} must be an object")
            return
        for k, v in node.items():
            if bad_char(k):
                findings.append(f"{path} has a key with a control character")
            if k not in spec:
                findings.append(f"{path}.{k} is not an allowed field")
                continue
            walk(v, f"{path}.{k}", spec[k])

    walk(doc, "$", REPLY_FIELDS)
    return findings


# ---------------------------------------------------------------------------------------------------------------- driving a worker


class Worker:
    """A worker process speaking the server's frames (one JSON object per line). It is started by this process and killed by its pid."""

    def __init__(self, cmd, env_extra=None):
        env = dict(os.environ)
        env.update(env_extra or {})
        self.proc = subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=WORKER_DIR, env=env, text=True, bufsize=1
        )
        self.pid = self.proc.pid
        self.lines: queue.Queue = queue.Queue()
        self.pump = threading.Thread(target=self._pump, daemon=True)
        self.pump.start()

    def _pump(self):
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def send(self, frame: dict):
        self.proc.stdin.write(json.dumps(frame) + "\n")
        self.proc.stdin.flush()

    def frame(self, timeout: float):
        """The next frame, or None at a timeout or end of output."""
        try:
            line = self.lines.get(timeout=timeout)
        except queue.Empty:
            return None
        if line is None:
            return None
        try:
            return json.loads(line)
        except ValueError:
            return {"type": "unparsable", "raw": line[:80]}

    def ask(self, rid: int, artefact: str, timeout: float = 240.0) -> list[dict]:
        """Send one request and read every frame up to and including its reply or error."""
        try:
            self.send({"type": "request", "id": rid, "artefact": artefact})
        except BrokenPipeError:
            return []
        frames = []
        deadline = time.time() + timeout
        while time.time() < deadline:
            f = self.frame(max(0.1, deadline - time.time()))
            if f is None:
                break
            frames.append(f)
            if f.get("id") == rid and f.get("type") in ("reply", "error"):
                break
        return frames

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()
            self.proc.wait()
        self.pump.join(timeout=2)  # the pump ends at EOF: everything the worker wrote before it exited is then in `lines`

    def leftovers(self) -> list[dict]:
        """Every frame still unread (after close(): what the worker wrote after the walk stopped reading, up to its exit)."""
        out = []
        while True:
            try:
                line = self.lines.get_nowait()
            except queue.Empty:
                return out
            if line is not None:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    out.append({"type": "unparsable", "raw": line[:80]})


def plant_rows() -> list[tuple[str, str]]:
    """(claim file, declaration) for every row of U6's plant table, in its order."""
    rows = []
    for line in PLANT_TABLE.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        cols = line.split("\t")
        rows.append((cols[1], cols[2]))
    for line in (WORKER_DIR / "test" / "extra-claims.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        cols = line.split("\t")
        rows.append((cols[0], cols[1]))
    return rows


def artefact_text(art: Path, file: str, decl: str) -> str:
    d = art / file
    return json.dumps(
        {"declaration": decl, "export_path": str(d / "export.ndjson"), "olean_sha256": (d / "olean.sha256").read_text().strip()}, sort_keys=True
    )


def walk(cmd, requests, drain: float = 0.3, timeout: float = 240.0, linger: float = 2.0) -> tuple[list[str], int, int]:
    """Drive a worker over `requests` (text, expected kind `reply` or `error`), one at a time, and read EVERY frame it writes, of any id or type. Each request must get exactly one final
    frame for its own id, of the expected kind; any other frame (another id, a second final frame, an unparsable line, a chunk) and any frame that arrives in the `drain` seconds after
    a final frame is a `stray frame` failure. After the last request the worker's input is closed and its output is read to EOF, or until `linger` seconds pass quietly (a worker that
    stays alive and silent after EOF is waited for that long and no longer): a frame read then is a stray frame too. A reply body must carry the meaning as unconfirmed; an error frame carries no meaning. Returns (failures, replies read, errors read)."""
    w = Worker(cmd)
    print(f"walk: worker pid {w.pid}: {' '.join(cmd)}")
    fails: list[str] = []
    replies = errors = 0
    try:
        for rid, (text, expect) in enumerate(requests, start=1):
            try:
                w.send({"type": "request", "id": rid, "artefact": text})
            except BrokenPipeError:
                fails.append(f"request {rid}: the worker is gone (broken pipe)")
                continue
            final = None
            deadline = time.time() + timeout
            while final is None:
                f = w.frame(max(0.05, deadline - time.time()))
                if f is None:
                    break
                if f.get("id") == rid and f.get("type") in ("reply", "error"):
                    final = f
                else:
                    fails.append(f"request {rid}: stray frame before its answer: {json.dumps(f)[:120]}")
            if final is None:
                fails.append(f"request {rid}: no answer (timeout or the worker's output ended)")
                continue
            while True:
                f = w.frame(drain)
                if f is None:
                    break
                fails.append(f"request {rid}: stray frame after its answer: {json.dumps(f)[:120]}")
            if final["type"] == "reply":
                replies += 1
                if expect != "reply":
                    fails.append(f"request {rid}: expected an error, got a reply")
                bad = reply_findings(final.get("body", ""))
                if bad:
                    fails.append(f"request {rid}: the reply does not carry the meaning as unconfirmed: {'; '.join(bad)}")
            else:
                errors += 1
                if expect != "error":
                    fails.append(f"request {rid}: expected a reply, got an error ({final.get('cause')!r})")
                if "meaning" in final or "body" in final or "confirm" in json.dumps(final).lower():
                    fails.append(f"request {rid}: an error frame carries a meaning or a confirmation: {final}")
        # after the last request: close the worker's input and keep reading until its output ends (EOF) or `linger` seconds pass with nothing more; anything read is a stray frame
        try:
            w.proc.stdin.close()
        except OSError:
            pass
        end = time.time() + linger
        while time.time() < end:
            f = w.frame(max(0.05, end - time.time()))
            if f is None:
                break
            fails.append(f"after the last request: stray frame {json.dumps(f)[:120]}")
    finally:
        w.close()
        # close() waited for the process to exit (or killed it after 5 s) and joined the pump: read to the end what it wrote meanwhile (a worker that never exits is a bounded blind spot)
        for f in w.leftovers():
            fails.append(f"after the last request: stray frame {json.dumps(f)[:120]}")
    return fails, replies, errors


def cmd_walk(args) -> int:
    art = Path(args.artefacts)
    cmd = args.worker_cmd or WORKER_CMD
    rows = plant_rows()
    if len(rows) < 10:
        print(f"FAIL: only {len(rows)} claim rows to walk, at least 10 required")
        return 1
    requests = [(artefact_text(art, f, d), "reply") for f, d in rows]
    requests += [
        ("this is not json", "error"),
        (json.dumps({"declaration": "no_such_declaration", "export_path": str(art / "CastTwin" / "export.ndjson")}), "error"),
        (json.dumps({"declaration": "x", "export_path": str(art / "no-such-file.ndjson")}), "error"),
        (json.dumps({"declaration": "x"}), "error"),
    ]
    fails, replies, errors = walk(cmd, requests)
    for f in fails:
        print(f"FAIL {f}")
    print(
        f"walk: {len(requests)} requests, {replies} replies and {errors} error frames read (every frame of any id or type read, {0.3}s drained after each answer), "
        f"{len(fails)} failure(s)"
    )
    return 1 if fails or replies < len(rows) else 0


# ---------------------------------------------------------------------------------------------------------------- the reflection checks


def render_quantifiers(refl: dict) -> str:
    return " ; ".join(f"{q['kind']} {q['name']} : {q['type']}" for q in refl["quantifiers"])


def spec_rows() -> dict[str, list[list[str]]]:
    by: dict[str, list[list[str]]] = {}
    for line in SPEC.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        cols = line.split("\t")
        by.setdefault(cols[0], []).append(cols[1:])
    return by


def spec_findings(refl: dict, rows: list[list[str]]) -> list[str]:
    out: list[str] = []
    want_flags = sorted(r[1] for r in rows if r[0] == "flag")
    got_flags = sorted(f["kind"] for f in refl["flags"])
    if want_flags != got_flags:
        out.append(f"flags: expected {want_flags}, got {got_flags}")
    for check, *a in rows:
        if check == "flag":
            continue
        if check == "statement":
            if refl["statement"] != a[0]:
                out.append(f"statement: expected [{a[0]}], got [{refl['statement']}]")
        elif check == "constant_absent":
            if a[0] in refl["constants"]:
                out.append(f"constant {a[0]} is listed but must not be")
        elif check == "no_quantifiers":
            if refl["quantifiers"]:
                out.append(f"quantifiers listed but none expected: {render_quantifiers(refl)}")
        elif check == "quantifiers":
            got = render_quantifiers(refl)
            if got != a[0]:
                out.append(f"quantifiers: expected [{a[0]}], got [{got}]")
        elif check == "types_include":
            if a[0] not in refl["types"]:
                out.append(f"types: {a[0]} missing from {refl['types']}")
        elif check == "binder":
            if not any(b["name"] == a[0] and b["type"] == a[1] for b in refl["binders"]):
                out.append(f"binder {a[0]} : {a[1]} missing from {refl['binders']}")
        elif check == "cast_count":
            n = sum(1 for c in refl["casts"] if c["from"] == a[0] and c["to"] == a[1])
            if n != int(a[2]):
                out.append(f"casts {a[0]} to {a[1]}: expected {a[2]}, got {n}")
        elif check == "cast_of":
            n = sum(1 for c in refl["casts"] if c["operand"] == a[0])
            if n != int(a[1]):
                out.append(f"casts of {a[0]}: expected {a[1]}, got {n}")
        elif check == "numeral":
            if not any(x["value"] == a[0] and x["type"] == a[1] for x in refl["numerals"]):
                out.append(f"numeral {a[0]} : {a[1]} missing from {refl['numerals']}")
        elif check == "constant":
            if a[0] not in refl["constants"]:
                out.append(f"constant {a[0]} missing")
        elif check == "junk":
            if not any(j["kind"] == a[0] and j["carrier"] == a[1] for j in refl["junk_prone"]):
                out.append(f"junk-prone {a[0]} on {a[1]} not flagged: {refl['junk_prone']}")
        elif check == "no_junk":
            if refl["junk_prone"]:
                out.append(f"something is flagged junk-prone that should not be: {refl['junk_prone']}")
        elif check == "operation":
            if not any(o["kind"] == a[0] and o["types"] == a[1:] for o in refl["operations"]):
                out.append(f"operation {a[0]} {a[1:]} not listed: {refl['operations']}")
        else:
            out.append(f"unknown check {check!r} in the table")
    return out


def cmd_real_claim(args) -> int:
    from gb_worker import reflection, worker

    art = Path(args.artefacts)
    spec = spec_rows()
    fails = 0
    bodies: dict[str, bytes] = {}
    print("== reflection of every claim of the plant table, against the hand-written table (test/expected-reflection.txt)")
    for file, decl in plant_rows():
        export = (art / file / "export.ndjson").read_bytes()
        refl = reflection.reflect(export, decl)
        bodies[decl] = reflection.canonical(refl)
        bad = spec_findings(refl, spec.get(decl, [["__missing__"]]))
        print(f"   {decl}: {len(spec.get(decl, []))} facts, {len(refl['casts'])} casts, {len(refl['junk_prone'])} junk-prone: {'MATCH' if not bad else 'FAIL'}")
        for b in bad:
            print(f"      FAIL {decl}: {b}")
        fails += len(bad)
        if not refl["readable"]:
            fails += 1
            print(f"      FAIL {decl}: no readable form")
    print("== the twin: the explicit cast and the implicit coercion (one artefact, two declarations) give byte-identical reflections")
    if bodies["cast_explicit"] == bodies["cast_implicit"]:
        print(f"   identical ({len(bodies['cast_explicit'])} bytes, sha256/16 {hashlib.sha256(bodies['cast_explicit']).hexdigest()[:16]})")
    else:
        fails += 1
        print("   FAIL: the twin reflections differ")
    print("== determinism of the derivative claim: two runs, after another claim, and in fresh processes with different hash seeds")
    export = (art / "RealDerivSq" / "export.ndjson").read_bytes()
    first = reflection.canonical(reflection.reflect(export, "real_deriv_sq"))
    shown = reflection.reflect(export, "real_deriv_sq")
    print(f"   real_deriv_sq: id {shown['id']}, export sha256 {shown['artefact_sha256'][:16]}; readable form:")
    for line in shown["readable"]:
        print(f"      | {line}")
    second = reflection.canonical(reflection.reflect(export, "real_deriv_sq"))
    other = (art / "RealSumCasts" / "export.ndjson").read_bytes()
    reflection.reflect(other, "real_sum_casts")
    third = reflection.canonical(reflection.reflect(export, "real_deriv_sq"))
    if first == second == third:
        print(f"   two runs and a run after another claim: identical ({len(first)} bytes)")
    else:
        fails += 1
        print("   FAIL: the in-process runs differ")
    expected_body = json.loads(worker.build_reply_body(artefact_text(art, "RealDerivSq", "real_deriv_sq")))["meaning"]["reflection"]
    if reflection.canonical(expected_body) != first:
        fails += 1
        print("   FAIL: the worker's reply does not hold the reflection the module gives")
    fresh = []
    for seed in ("0", "12345"):
        w = Worker(WORKER_CMD, {"PYTHONHASHSEED": seed})
        try:
            frames = w.ask(1, artefact_text(art, "RealDerivSq", "real_deriv_sq"))
            fr = [f for f in frames if f.get("type") == "reply"]
            if len(fr) != 1:
                fails += 1
                print(f"   FAIL: fresh process (seed {seed}, pid {w.pid}) gave {frames}")
                continue
            fresh.append(reflection.canonical(json.loads(fr[0]["body"])["meaning"]["reflection"]))
            print(f"   fresh worker process pid {w.pid}, PYTHONHASHSEED={seed}: {len(fresh[-1])} bytes")
        finally:
            w.close()
    if len(fresh) == 2 and fresh[0] == fresh[1] == first:
        print("   the reflection of a fresh process is byte-identical to this process's, whatever the hash seed")
    else:
        fails += 1
        print("   FAIL: a fresh process gave different bytes")
    print(f"real-claim: {fails} failure(s)")
    return 1 if fails else 0


def cmd_netprobe(args) -> int:
    """Start a listener, try to connect to it. `reachable` = the connection is made; `blocked` = it cannot be (bind or connect is refused)."""
    connected = False
    try:
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        c = socket.create_connection(("127.0.0.1", port), timeout=3)
        c.close()
        srv.close()
        connected = True
    except OSError as e:
        print(f"netprobe: {type(e).__name__}: {e}")
    print(f"netprobe: connection {'made' if connected else 'refused'}; expected {args.expect}")
    return 0 if connected == (args.expect == "reachable") else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="checks.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("b9")
    s.add_argument("package_dir")
    s = sub.add_parser("no-model")
    s.add_argument("root")
    sub.add_parser("plants")
    s = sub.add_parser("reply")
    s.add_argument("file")
    s = sub.add_parser("walk")
    s.add_argument("--artefacts", required=True)
    s.add_argument("--worker-cmd", nargs="+")
    s = sub.add_parser("real-claim")
    s.add_argument("--artefacts", required=True)
    s = sub.add_parser("netprobe")
    s.add_argument("--expect", choices=["reachable", "blocked"], required=True)
    a = p.parse_args(argv)
    if a.cmd == "b9":
        found = scans.b9_scan(Path(a.package_dir))
        for f in found:
            print(f"B9: {f}")
        print(f"b9 {a.package_dir}: {len(found)} finding(s)")
        return 1 if found else 0
    if a.cmd == "no-model":
        found = scans.no_model_scan(Path(a.root))
        for f in found:
            print(f"NO-MODEL: {f}")
        print(f"no-model {a.root}: {len(found)} finding(s)")
        return 1 if found else 0
    if a.cmd == "plants":
        import tempfile

        from . import plants

        with tempfile.TemporaryDirectory(prefix="glassbox-u5-plants.") as tmp:
            found = plants.run_all(Path(tmp))
        for f in found:
            print(f"PLANT: {f}")
        print(f"plants: {len(plants.UNTAR_REFUSALS)} tar plants and the reader plants, {len(found)} failure(s)")
        return 1 if found else 0
    if a.cmd == "reply":
        if not Path(a.file).is_file():
            print(f"REPLY-FILE-MISSING: {a.file}")
            return 3
        found = reply_findings(Path(a.file).read_text(encoding="utf-8"))
        for f in found:
            print(f"REPLY: {f}")
        print(f"reply {a.file}: {len(found)} finding(s)")
        return 1 if found else 0
    if a.cmd == "walk":
        return cmd_walk(a)
    if a.cmd == "real-claim":
        return cmd_real_claim(a)
    return cmd_netprobe(a)


if __name__ == "__main__":
    sys.exit(main())
