"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: a reflection module that imports projection by its full dotted name. `run.sh b9-separation` must fail on it."""

import gb_worker.projection


def reflect(export, declaration):
    return {"seen": gb_worker.projection.projection_input(declaration)}
