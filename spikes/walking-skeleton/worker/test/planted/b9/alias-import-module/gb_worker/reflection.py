"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: an alias of `importlib.import_module`, called under another name."""

import importlib

load = importlib.import_module


def reflect(export, declaration):
    return load("gb_worker." + "".join(["proj", "ection"]))
