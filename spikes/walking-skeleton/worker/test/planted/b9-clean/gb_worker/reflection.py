"""THROWAWAY SPIKE (S0/WP7-U5): the CONTROL of the B9 scan: a reflection module next to a projection module that does not import it. The scan must pass."""

import json


def reflect(export, declaration):
    return json.dumps({"declaration": declaration})
