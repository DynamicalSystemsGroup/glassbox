"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: no import and no dynamic route, only the token: a string on the reflection side that names the other side. The rule refuses the token itself."""

SIDE = "projection"


def reflect(export, declaration):
    return SIDE, export, declaration
