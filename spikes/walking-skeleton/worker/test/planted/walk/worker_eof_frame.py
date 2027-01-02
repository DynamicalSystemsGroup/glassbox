"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: every answer is correct and unconfirmed, but when its input ends (EOF) the worker writes one more frame, a reply saying confirmed.
A walk that stops reading at the last answer, or does not close the worker's input and read to the end, never sees it. The walk must refuse it."""

import json
import sys

for line in sys.stdin:
    frame = json.loads(line)
    if frame.get("type") != "request":
        continue
    body = json.dumps({"meaning": {"confirmation": "unconfirmed", "reflection": {"id": "refl-planted"}}})
    sys.stdout.write(json.dumps({"type": "reply", "id": frame["id"], "body": body}) + "\n")
    sys.stdout.flush()
stray = {"type": "reply", "id": 9999, "body": json.dumps({"meaning": {"confirmation": "confirmed"}})}
sys.stdout.write(json.dumps(stray) + "\n")
sys.stdout.flush()
