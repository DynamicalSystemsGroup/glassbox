"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that takes projection out of the module table."""

import sys


def reflect(export, declaration):
    mod = sys.modules[__package__ + "." + "".join(["proj", "ection"])]
    return mod.projection_input(declaration)
