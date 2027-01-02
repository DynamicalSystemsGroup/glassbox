"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that answers EVERY request with an error frame (so no real claim gets a reply). `run.sh unconfirmed-walk` aimed at it must exit non-zero."""

import json
import sys

for line in sys.stdin:
    frame = json.loads(line)
    if frame.get("type") == "request":
        sys.stdout.write(json.dumps({"type": "error", "id": frame["id"], "cause": "bad-request"}) + "\n")
        sys.stdout.flush()
