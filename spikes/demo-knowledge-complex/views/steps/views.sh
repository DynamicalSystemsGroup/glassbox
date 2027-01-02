#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U6): `run.sh views` (R11). Generates views/index.html, the single self-contained three-worlds page,
# from the records on disk. No container, no network. Python only through the spike's own locked project. Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export UV_PYTHON_PREFERENCE=only-managed
cd "$SPIKE_DIR"
exec uv run --frozen --offline --project "$SPIKE_DIR" python -m views.build_views "$SPIKE_DIR"
