"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a worker that opens a socket itself."""

import socket


def handle(artefact):
    s = socket.create_connection(("model.invalid", 443))
    s.close()
    return "{}"
