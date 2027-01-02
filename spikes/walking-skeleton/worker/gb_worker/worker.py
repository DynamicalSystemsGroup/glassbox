"""THROWAWAY SPIKE (S0/WP7-U5): the supervised worker that U2's server talks to. Newline-delimited JSON on stdin and stdout, each frame carrying the server's request id:
  in   {"type":"request","id":N,"artefact":TEXT}   and   {"type":"cancel","id":N}
  out  {"type":"reply","id":N,"body":TEXT}   {"type":"error","id":N,"cause":LABEL}   (and, unused here, {"type":"chunk","id":N,"text":TEXT})
The `artefact` text is a JSON object: {"declaration": NAME, "export_path": PATH | "export": TEXT, "olean_sha256": optional, "source_text": optional}. The reply body is JSON:
{"declaration", "meaning": {"confirmation": "unconfirmed", "reflection": {...}}, "provenance": {...}, ["projection_input": {...}]}. Every reply carries the meaning as
UNCONFIRMED (R-42): no Confirm exists in this package. The worker decides no status and reads no status. Errors carry a fixed cause label and no meaning.
"""

from __future__ import annotations

import json
import sys
import threading
from pathlib import Path

from . import projection, reflection
from .export_reader import Export, ExportError


class BadRequest(Exception):
    def __init__(self, cause: str):
        super().__init__(cause)
        self.cause = cause


def build_reply_body(artefact_text: str) -> str:
    try:
        req = json.loads(artefact_text)
    except ValueError as e:
        raise BadRequest("bad-request") from e
    decl = req.get("declaration") if isinstance(req, dict) else None
    if not (isinstance(decl, str) or (isinstance(decl, list) and decl and all(isinstance(p, str) for p in decl))):
        raise BadRequest("bad-request")
    if "export" in req and isinstance(req["export"], str):
        data = req["export"].encode("utf-8")
    elif isinstance(req.get("export_path"), str):
        try:
            data = Path(req["export_path"]).read_bytes()
        except OSError as e:
            raise BadRequest("no-artefact") from e
    else:
        raise BadRequest("no-artefact")
    try:
        x = Export(data)
        refl = reflection.reflect_export(x, decl)
    except ExportError as e:
        cause = "no-declaration" if "is not in the export" in str(e) else "ambiguous-declaration" if "is ambiguous" in str(e) else "unreadable-export"
        raise BadRequest(cause) from e
    except (KeyError, ValueError, IndexError, TypeError, RecursionError) as e:
        raise BadRequest("unreadable-export") from e
    body = {
        "declaration": decl,
        "meaning": {"confirmation": "unconfirmed", "reflection": refl},
        "provenance": {"export_sha256": x.sha256, "olean_sha256_as_given": req.get("olean_sha256")},
    }
    if isinstance(req.get("source_text"), str):
        body["projection_input"] = projection.projection_input(req["source_text"])
    return reflection.canonical(body).decode("utf-8")


def main() -> None:
    out_lock = threading.Lock()
    cancelled: set[int] = set()

    def send(frame: dict) -> None:
        with out_lock:
            sys.stdout.write(json.dumps(frame) + "\n")
            sys.stdout.flush()

    def serve(rid: int, artefact: str) -> None:
        try:
            body = build_reply_body(artefact)
        except BadRequest as e:
            if rid not in cancelled:
                send({"type": "error", "id": rid, "cause": e.cause})
            return
        except Exception:  # noqa: BLE001 - every request gets a frame: an unforeseen failure is an error frame with a fixed cause, never silence
            if rid not in cancelled:
                send({"type": "error", "id": rid, "cause": "internal-error"})
            return
        if rid not in cancelled:
            send({"type": "reply", "id": rid, "body": body})

    for line in sys.stdin:
        try:
            frame = json.loads(line)
            rid = frame["id"]
            kind = frame["type"]
        except (ValueError, KeyError, TypeError):
            continue
        if kind == "cancel":
            cancelled.add(rid)
        elif kind == "request":
            threading.Thread(target=serve, args=(rid, frame.get("artefact", ""))).start()


if __name__ == "__main__":
    main()
