"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker whose source imports nothing, but whose project depends on (and locks) a model client."""

import json


def handle(artefact):
    return json.dumps({"artefact": artefact})
