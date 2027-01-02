"""THROWAWAY SPIKE (S0/WP7-U5), PLANTED: `import gb_worker` and then attribute access to a sibling module (it works at run time once any module has imported projection)."""

import gb_worker


def reflect(export, declaration):
    return gb_worker.projection.projection_input(declaration)
