"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that loads projection by an import string."""

import importlib


def reflect(export, declaration):
    mod = importlib.import_module("gb_worker.projection")
    return {"seen": mod.projection_input(declaration)}
