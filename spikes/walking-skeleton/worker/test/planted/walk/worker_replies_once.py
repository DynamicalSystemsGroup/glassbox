"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that carries the unconfirmed field on its FIRST reply and answers every later request with an error. The walk must refuse it."""

import json
import sys

n = 0
for line in sys.stdin:
    frame = json.loads(line)
    if frame.get("type") != "request":
        continue
    n += 1
    if n == 1:
        body = json.dumps({"meaning": {"confirmation": "unconfirmed", "reflection": {"id": "refl-planted"}}})
        out = {"type": "reply", "id": frame["id"], "body": body}
    else:
        out = {"type": "error", "id": frame["id"], "cause": "bad-request"}
    sys.stdout.write(json.dumps(out) + "\n")
    sys.stdout.flush()
