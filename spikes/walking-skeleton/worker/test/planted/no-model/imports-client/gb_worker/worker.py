"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that imports a model client (a stand-in name). `run.sh no-model` must fail on it, by the standard-library-only rule."""

import json

import modelclient_a


def handle(artefact):
    return json.dumps({"drafted": modelclient_a.__name__})
