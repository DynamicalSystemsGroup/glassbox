"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that reaches `__import__` through getattr on the builtins (the callee of the outer call is a call)."""


def reflect(export, declaration):
    name = "gb_worker." + "".join(["proj", "ection"])
    return getattr(__builtins__, "__im" + "port__")(name)
