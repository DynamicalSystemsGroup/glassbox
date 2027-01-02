"""Test setup (S0/WP25-U1): the spike directory is importable (complex/, semweb/ are plain directories)."""

import sys
from pathlib import Path

SPIKE = Path(__file__).resolve().parents[1]
if str(SPIKE) not in sys.path:
    sys.path.insert(0, str(SPIKE))
