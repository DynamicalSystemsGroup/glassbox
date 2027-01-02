"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that imports projection with `from gb_worker import projection`."""

from gb_worker import projection


def reflect(export, declaration):
    return {"seen": projection.projection_input(declaration)}
