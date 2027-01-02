"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that reads a module out of a namespace dictionary."""


def reflect(export, declaration):
    ns = vars(__import__("builtins"))
    return ns["".join(["proj", "ection"])]
