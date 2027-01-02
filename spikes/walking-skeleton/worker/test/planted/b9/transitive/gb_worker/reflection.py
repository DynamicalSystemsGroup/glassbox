"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that imports only a helper; the helper imports projection (a transitive path)."""

from .helper import shape


def reflect(export, declaration):
    return shape(declaration)
