"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that itself imports only `.export_reader`; the package __init__ is what reaches projection."""

from .export_reader import Export


def reflect(export, declaration):
    return Export(export)
