"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that imports a model client. `run.sh no-model` must fail on it."""

import json

import openai


def handle(artefact):
    return json.dumps({"drafted": openai.__name__})
