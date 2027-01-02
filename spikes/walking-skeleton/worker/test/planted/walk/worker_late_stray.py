"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: every answer is correct and unconfirmed, but one second AFTER each answer a timer writes a stray reply frame (another id) that says confirmed.
For the last request nothing follows it, so only a walk that keeps reading after the last answer sees it. The walk must refuse it."""

import json
import sys
import threading
import time

lock = threading.Lock()


def late(rid):
    time.sleep(1.0)
    stray = {"type": "reply", "id": rid + 1000, "body": json.dumps({"meaning": {"confirmation": "confirmed"}})}
    with lock:
        sys.stdout.write(json.dumps(stray) + "\n")
        sys.stdout.flush()


for line in sys.stdin:
    frame = json.loads(line)
    if frame.get("type") != "request":
        continue
    body = json.dumps({"meaning": {"confirmation": "unconfirmed", "reflection": {"id": "refl-planted"}}})
    with lock:
        sys.stdout.write(json.dumps({"type": "reply", "id": frame["id"], "body": body}) + "\n")
        sys.stdout.flush()
    threading.Thread(target=late, args=(frame["id"],), daemon=False).start()
