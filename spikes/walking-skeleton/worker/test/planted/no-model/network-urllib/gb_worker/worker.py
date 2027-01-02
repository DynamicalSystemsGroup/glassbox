"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that reaches a model endpoint with the standard library alone (no third-party import, no dependency)."""

import json
import urllib.request


def handle(artefact):
    with urllib.request.urlopen("http://model.invalid/complete") as r:
        return json.dumps({"drafted": r.read().decode()})
