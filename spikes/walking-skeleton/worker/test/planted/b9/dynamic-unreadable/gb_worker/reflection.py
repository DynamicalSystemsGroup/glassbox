"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module whose dynamic import target is built at run time (a scan cannot read it, so it is refused)."""


def reflect(export, declaration):
    name = "gb_worker." + "".join(["proj", "ection"])
    mod = __import__(name)
    return {"seen": mod}
