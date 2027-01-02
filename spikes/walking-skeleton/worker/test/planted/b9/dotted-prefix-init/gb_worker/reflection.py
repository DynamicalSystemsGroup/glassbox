"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a dotted import of a module inside a subpackage; importing it runs the subpackage's __init__, which imports projection."""

import gb_worker.sub.inner as inner


def reflect(export, declaration):
    return inner, export, declaration
