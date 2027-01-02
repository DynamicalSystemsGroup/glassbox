"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: no import, only an ATTRIBUTE that is the other side's (an object's projection_input)."""


def reflect(export, declaration):
    return export.projection_input(declaration)
