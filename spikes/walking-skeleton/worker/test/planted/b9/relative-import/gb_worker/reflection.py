"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that imports projection relatively (`from . import projection`)."""

from . import projection


def reflect(export, declaration):
    return {"seen": projection.projection_input(declaration)}
