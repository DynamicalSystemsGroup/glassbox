"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: the reflection imports a SUBPACKAGE (a directory with an __init__.py), and that package's __init__ imports projection."""

from . import sub


def reflect(export, declaration):
    return sub, export, declaration
