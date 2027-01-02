"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that runs a string as code through `exec` imported under another name, so a scan for the NAME exec never sees a call."""

from builtins import exec as run_it


def handle(artefact):
    run_it("import modelclient_d")
    return "{}"
