"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that speaks the server's frames and carries the unconfirmed field on its first reply but omits it on
every later one (so a check that reads only the first reply passes it). `run.sh unconfirmed-walk` aimed at this worker must exit non-zero."""

import json
import sys

n = 0
for line in sys.stdin:
    frame = json.loads(line)
    if frame.get("type") != "request":
        continue
    n += 1
    meaning = {"reflection": {"id": f"refl-planted-{n}"}}
    if n == 1:
        meaning["confirmation"] = "unconfirmed"
    sys.stdout.write(json.dumps({"type": "reply", "id": frame["id"], "body": json.dumps({"meaning": meaning})}) + "\n")
    sys.stdout.flush()
