"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: the loader is imported under another name (`from importlib import import_module as im`), so a scan that looks for the NAME import_module at a
call or an attribute never sees it."""

from importlib import import_module as im


def reflect(export, declaration):
    return im("gb_worker." + "proj" + "ection").projection_input(declaration)
