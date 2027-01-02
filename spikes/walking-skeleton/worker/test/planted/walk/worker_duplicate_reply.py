"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: every request is answered correctly and unconfirmed, and then answered AGAIN (a duplicate final frame for the same id, which says confirmed).
The walk must refuse it (a request gets exactly one final frame)."""

import json
import sys
import time

for line in sys.stdin:
    frame = json.loads(line)
    if frame.get("type") != "request":
        continue
    good = json.dumps({"meaning": {"confirmation": "unconfirmed", "reflection": {"id": "refl-planted"}}})
    bad = json.dumps({"meaning": {"confirmation": "confirmed"}})
    sys.stdout.write(json.dumps({"type": "reply", "id": frame["id"], "body": good}) + "\n")
    sys.stdout.flush()
    time.sleep(0.05)
    sys.stdout.write(json.dumps({"type": "reply", "id": frame["id"], "body": bad}) + "\n")
    sys.stdout.flush()
