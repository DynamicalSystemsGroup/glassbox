#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U8): `run.sh failures` (R19). The nine injected defects of recipe section 9 in one runner: for each, the
# clean control (green) and the defect injected on a copy in a scratch directory outside the repository (red, `caught`), and a tenth
# planted case that injects nothing and must read `not triggered`. Exits 0 only if all nine are caught and the tenth is not triggered.
# Rows 1 and 4 run Lean in a container (the existing image, the volume read-only, the network off), one at a time, after the load
# average is at or below 25; everything else is host Python. Extra arguments go to failures/run_failures.py (--ignore N, --rows a,b,
# --no-lean, --work DIR). Only a complete run writes failures/out/. Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export IMAGE=${IMAGE:-glassbox-skeleton} CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}
export UV_PYTHON_PREFERENCE=only-managed
unset PYTHONDONTWRITEBYTECODE
exec uv run --offline --project "$SPIKE_DIR" python -I "$SPIKE_DIR/failures/run_failures.py" "$@"
