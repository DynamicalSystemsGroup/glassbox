"""THROWAWAY SPIKE (S0/WP23-U5): `run.sh intent`. Prints the five statuses from the current records and writes intent/out/status.json.

Host code only, no container: status.json is a trusted output, so nothing that runs artefact code writes it, and it goes
through safeio (a symlink, directory or hard link at the name, or a symlinked output directory, is refused). The store is only
READ here: this target never writes a confirmation or a revision. Exit 0 when the statuses were computed and status.json was
written (a status that reads "not established" is a result, not a failure); non-zero when the write was refused.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (_SPIKE, _SPIKE.joinpath("reflect")):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from intent import choices, labels, safeio, status, store  # noqa: E402

SCHEMA = "s0-wp23-status-1"


def _dump(obj) -> bytes:
    return (json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def _choices(paths: status.Paths) -> dict:
    out = {}
    for name in choices.CHOICES:
        try:
            out[name] = choices.choose(paths, name)
        except Exception as err:  # a record is missing or refused: the choice reads "not established" with its cause
            out[name] = {"choice": name, "state": labels.NOT_ESTABLISHED, "cause": f"{type(err).__name__}: {err}"}
    return out


def build_document(paths: status.Paths, timeout: float) -> dict:
    try:
        role = store.designated_role(paths.designated)
    except store.ConfirmationRefused as err:
        role = None
        role_cause = str(err)
    else:
        role_cause = None
    return {
        "schema": SCHEMA,
        "statuses": status.compute_all(paths, timeout=timeout),
        "route_c": status.comparator_note(paths),
        "designated_role": role,
        "designated_role_cause": role_cause,
        "identity_check": labels.IDENTITY_CHECK,
        "confirm_action": labels.CONFIRM_ACTION,
        "selection_key": choices.SELECTION_KEY,
        "choices": _choices(paths),
    }


def render(doc: dict) -> str:
    lines = []
    for s in doc["statuses"]:
        lines.append(f"{s['title']:<38} {s['state']}")
        lines.append(f"    {s['text']}")
        if s.get("cause"):
            lines.append(f"    cause: {s['cause']}")
        for row in s.get("declarations", []):
            routes = ", ".join(f"route ({r}) {v}" for r, v in row["routes"].items())
            lines.append(f"      {row['name']}: {row['text']} [{routes}]")
        for row in s.get("details", {}).get("rows", []):
            lines.append(f"      row {row['name']} ({row['scope']}): " + ", ".join(x["field"] for x in row["labels"]))
        for lab in s.get("labels", []):
            if lab["source"] is None:  # the reviewers' constants, verbatim
                lines.append(f"    label [{lab['field']}]: {lab['text']}")
    lines.append(f"route (c) label: {doc['route_c']['note']}")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="print the five statuses and write status.json")
    parser.add_argument("--root", default=str(_SPIKE), help="the spike root holding the records (default: this spike)")
    parser.add_argument("--out-dir", default=None, help="where status.json goes (default: <root>/intent/out)")
    parser.add_argument("--no-write", action="store_true", help="print only")
    parser.add_argument("--timeout", type=float, default=120.0, help="seconds each status checker may take")
    args = parser.parse_args(argv)
    paths = status.Paths.under(pathlib.Path(args.root).resolve())
    doc = build_document(paths, args.timeout)
    print(render(doc))
    if args.no_write:
        return 0
    out_dir = pathlib.Path(args.out_dir) if args.out_dir else paths.out_dir
    data = _dump(doc)
    try:
        safeio.write_file(out_dir, "status.json", data)
    except safeio.UnsafeWrite as err:
        print(f"intent: status.json was not written: {err}", file=sys.stderr)
        return 1
    if (pathlib.Path(out_dir) / "status.json").read_bytes() != data:
        print("intent: status.json does not read back as written", file=sys.stderr)
        return 1
    print(f"wrote {pathlib.Path(out_dir) / 'status.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
