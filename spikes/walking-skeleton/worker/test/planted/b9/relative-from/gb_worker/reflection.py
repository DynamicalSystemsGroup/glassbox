"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that takes a name from projection (`from .projection import ...`)."""

from .projection import projection_input


def reflect(export, declaration):
    return {"seen": projection_input(declaration)}
