"""THROWAWAY SPIKE (S0/WP7-U5): the checks behind the four steps, standard library only. Run as `python -m checks.cli <command> ...` from the worker
directory. Every command exits 0 only when its check passes and prints what it looked at; none of them decides or reads a Lean status.

  b9 <package-dir>                 the reflection side imports nothing from projection (scans.b9_scan)
  no-model <root>                  no model client and nothing beyond the standard library in imports, dependencies and lock (scans.no_model_scan)
  reply <file>                     one tool reply body carries the meaning as unconfirmed
  walk --artefacts DIR [--worker-cmd CMD...]   drive a worker over every claim and over bad requests, read every frame, check every reply
  real-claim --artefacts DIR       the reflection checks of R4 (table, byte identity, twins, fresh process, order) over the exported claims
  netprobe --expect open|closed    whether a connection to a listener this process starts can be made (the network-disabled check)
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


def reply_findings(body: str) -> list[str]:
    """What is wrong with one tool reply body: it must be JSON whose `meaning.confirmation` is `unconfirmed`, and nothing in it may say confirmed."""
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

    def walk(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == "confirmed" and v:
                    findings.append(f"{path}.{k} is {v!r}")
                walk(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{path}[{i}]")
        elif isinstance(node, str) and node.strip().lower() == "confirmed":
            findings.append(f"{path} says 'confirmed'")

    walk(doc, "$")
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
        threading.Thread(target=self._pump, daemon=True).start()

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
        return None if line is None else json.loads(line)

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


def cmd_walk(args) -> int:
    art = Path(args.artefacts)
    cmd = args.worker_cmd or WORKER_CMD
    requests = [artefact_text(art, f, d) for f, d in plant_rows()]
    requests += [
        "this is not json",
        json.dumps({"declaration": "no_such_declaration", "export_path": str(art / "CastTwin" / "export.ndjson")}),
        json.dumps({"declaration": "x", "export_path": str(art / "no-such-file.ndjson")}),
        json.dumps({"declaration": "x"}),
    ]
    w = Worker(cmd)
    print(f"walk: worker pid {w.pid}: {' '.join(cmd)}")
    fails = 0
    replies = errors = 0
    try:
        for rid, text in enumerate(requests, start=1):
            frames = w.ask(rid, text)
            finals = [f for f in frames if f.get("id") == rid and f.get("type") in ("reply", "error")]
            if len(finals) != 1:
                print(f"FAIL request {rid}: {len(finals)} final frames ({[f.get('type') for f in frames]})")
                fails += 1
                continue
            f = finals[0]
            if f["type"] == "reply":
                replies += 1
                bad = reply_findings(f.get("body", ""))
                if bad:
                    fails += 1
                    print(f"FAIL request {rid}: the reply does not carry the meaning as unconfirmed: {'; '.join(bad)}")
            else:
                errors += 1
                if "meaning" in f or "body" in f or "confirm" in json.dumps(f).lower():
                    fails += 1
                    print(f"FAIL request {rid}: an error frame carries a meaning or a confirmation: {f}")
            for c in frames:
                if c.get("type") == "chunk" and "confirmed" in json.dumps(c).lower().replace("unconfirmed", ""):
                    fails += 1
                    print(f"FAIL request {rid}: a chunk says confirmed: {c}")
    finally:
        w.close()
    print(f"walk: {len(requests)} requests, {replies} replies read, {errors} error frames read, {fails} failure(s)")
    return 1 if fails or replies == 0 else 0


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
    """Start a listener, try to connect to it. `open` = the connection is made; `closed` = it cannot be (bind or connect is refused)."""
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
    return 0 if connected == (args.expect == "open") else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="checks.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("b9")
    s.add_argument("package_dir")
    s = sub.add_parser("no-model")
    s.add_argument("root")
    s = sub.add_parser("reply")
    s.add_argument("file")
    s = sub.add_parser("walk")
    s.add_argument("--artefacts", required=True)
    s.add_argument("--worker-cmd", nargs="+")
    s = sub.add_parser("real-claim")
    s.add_argument("--artefacts", required=True)
    s = sub.add_parser("netprobe")
    s.add_argument("--expect", choices=["open", "closed"], required=True)
    a = p.parse_args(argv)
    if a.cmd == "b9":
        found = scans.b9_scan(Path(a.package_dir))
        for f in found:
            print(f"B9: {f}")
        print(f"b9 {a.package_dir}: {len(found)} finding(s)")
        return 1 if found else 0
    if a.cmd == "no-model":
        models = {m.strip() for m in (HERE / "model_packages.txt").read_text().splitlines() if m.strip() and not m.startswith("#")}
        found = scans.no_model_scan(Path(a.root), models)
        for f in found:
            print(f"NO-MODEL: {f}")
        print(f"no-model {a.root}: {len(found)} finding(s)")
        return 1 if found else 0
    if a.cmd == "reply":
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
