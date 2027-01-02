"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: every answer is correct and unconfirmed, but 2.5 s AFTER its input ends (longer than the walk's quiet period) the worker writes a reply saying
confirmed, and only then exits. A walk that stops reading after a quiet period and merely waits for the process to exit never reads it. The walk must refuse it."""

import json
import sys
import time

for line in sys.stdin:
    frame = json.loads(line)
    if frame.get("type") != "request":
        continue
    body = json.dumps({"meaning": {"confirmation": "unconfirmed", "reflection": {"id": "refl-planted"}}})
    sys.stdout.write(json.dumps({"type": "reply", "id": frame["id"], "body": body}) + "\n")
    sys.stdout.flush()
time.sleep(2.5)
stray = {"type": "reply", "id": 9999, "body": json.dumps({"meaning": {"confirmation": "confirmed"}})}
sys.stdout.write(json.dumps(stray) + "\n")
sys.stdout.flush()
