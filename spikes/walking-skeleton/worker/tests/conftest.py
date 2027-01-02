"""THROWAWAY SPIKE (S0/WP7-U5): the worker's host-runnable tests (no docker, no network, no uv inside them). They use the repository's own pytest; the worker itself stays standard-library only
and has no test dependency. The worker's directory goes on sys.path so `gb_worker` and `checks` import as they do under `python -m`."""

import sys
from pathlib import Path

WORKER = Path(__file__).resolve().parent.parent
if str(WORKER) not in sys.path:
    sys.path.insert(0, str(WORKER))
