#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U3): `run.sh bridge` (R6, R7). Emits lean/KC/Data/{Clean,OpenTriangle,Degenerate}.lean from the
# Turtle written by `run.sh build`, checks agreement with Lean's own print (one container at a time), and checks the cases the
# emitter does not support. Python only through the spike's own locked project. Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export UV_PYTHON_PREFERENCE=only-managed
cd "$SPIKE_DIR"
exec uv run --frozen --offline --project "$SPIKE_DIR" python -m bridge.run_bridge
