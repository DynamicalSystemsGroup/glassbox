"""`run.sh status` (S0/WP25-U4): collect the one verdict record, write it, print the four statuses derived from it.

Usage: python -m status.run_status [ROOT] [--shapes REL]. ROOT defaults to the spike directory; the record goes to
ROOT/status/out/verdict.json. Exit 0 when the record was computed (a status that is not established is information, not
a failure of this step); the statuses are not stored beside the record.
"""

import argparse
import json
import sys
from pathlib import Path

from status import trust, verdict

LABEL = {
    "formal": "formal claim checked",
    "replay": "export replay",
    "shape": "shape conformance",
    "same": "same complex",
}


def line(st: dict) -> str:
    route = f" (route {st['route']})" if st["route"] else ""
    out = f"{LABEL[st['key']]}: {st['word']}{route}"
    for part in (st["cause"], st["note"], st["caveat"]):
        if part:
            out += f" [{part}]"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--shapes", default=None)
    args = ap.parse_args(argv)
    paths = verdict.Paths(root=Path(args.root), shapes=args.shapes)
    record = verdict.collect(paths)
    out = Path(args.root) / "status" / "out" / "verdict.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8"
    )
    statuses = verdict.statuses_from(json.loads(out.read_text(encoding="utf-8")), paths)
    for key in verdict.KEYS:
        print(line(statuses[key]))
    problems = trust.problems(record["trust"])
    for p in problems:
        print(f"trust problem: {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
