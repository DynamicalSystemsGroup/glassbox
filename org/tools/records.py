"""The organisation's records tool: `uv run org/tools/records.py check` (S0/WP2a). The work is in recordslib/."""

import sys

from recordslib.cli import main

if __name__ == "__main__":
    sys.exit(main())
