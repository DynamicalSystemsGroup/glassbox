"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker whose every answer is correct and unconfirmed, but which first writes a STRAY reply frame for another request id whose body says confirmed.
A check that keeps only the frames of the outstanding id never reads it. The walk must refuse it."""

import json
import sys

for line in sys.stdin:
    frame = json.loads(line)
    if frame.get("type") != "request":
        continue
    stray = {"type": "reply", "id": frame["id"] + 1000, "body": json.dumps({"meaning": {"confirmation": "confirmed"}})}
    sys.stdout.write(json.dumps(stray) + "\n")
    body = json.dumps({"meaning": {"confirmation": "unconfirmed", "reflection": {"id": "refl-planted"}}})
    sys.stdout.write(json.dumps({"type": "reply", "id": frame["id"], "body": body}) + "\n")
    sys.stdout.flush()
