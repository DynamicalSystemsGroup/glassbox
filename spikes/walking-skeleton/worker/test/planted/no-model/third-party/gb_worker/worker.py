"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that imports a package the list of model clients does not name (a client the list's author did not know)."""

import json

import somenewmodelclient


def handle(artefact):
    return json.dumps({"drafted": somenewmodelclient.__name__})
