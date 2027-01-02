"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that loads a model client by an import string."""

import importlib
import json


def handle(artefact):
    client = importlib.import_module("anthropic")
    return json.dumps({"drafted": client.__name__})
