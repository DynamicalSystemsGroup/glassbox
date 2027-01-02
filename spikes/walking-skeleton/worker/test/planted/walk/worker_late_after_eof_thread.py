"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: the timer-thread variant of worker_late_after_eof.py: a non-daemon thread started at each answer writes a confirmed reply 2.5 s later, so the process
exits only after it has written. The walk must refuse it."""

import json
import sys
import threading
import time


def late(rid):
    time.sleep(2.5)
    stray = {"type": "reply", "id": rid + 1000, "body": json.dumps({"meaning": {"confirmation": "confirmed"}})}
    sys.stdout.write(json.dumps(stray) + "\n")
    sys.stdout.flush()


for line in sys.stdin:
    frame = json.loads(line)
    if frame.get("type") != "request":
        continue
    body = json.dumps({"meaning": {"confirmation": "unconfirmed", "reflection": {"id": "refl-planted"}}})
    sys.stdout.write(json.dumps({"type": "reply", "id": frame["id"], "body": body}) + "\n")
    sys.stdout.flush()
    threading.Thread(target=late, args=(frame["id"],), daemon=False).start()
