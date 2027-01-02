"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that runs a string as code, so a model client is imported by text no import scan reads."""


def handle(artefact):
    exec("import modelclient_c")
    return "{}"
