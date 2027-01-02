#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U10): `run.sh corrected` (finding F2). Compiles the corrected-claim record (reflect/out/cancellation.json) with
# the restricted compiler, has Lean check by route (a) that the generated statement is the type of the declaration `cancellation`, and
# writes reconstruct/out/corrected.json (the binding record the corrected claim's formal status reads). Two containers at most, each
# --rm, --network none, the volume read-only, its own scratch directory the only writable mount; the host copies out named files and
# writes every trusted output through safeio. Exit: 0 accepted; 1 rejected; 3 refused; 4 unsupported; 5 no result; 7 unsafe output.
# Extra arguments go to corrected.py (--root, --timeout). Never builds or fetches Mathlib.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export SPIKE_DIR
export IMAGE=${IMAGE:-glassbox-skeleton} CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}
export UV_PYTHON_PREFERENCE=only-managed
unset PYTHONDONTWRITEBYTECODE
mkdir -p "$SPIKE_DIR/reconstruct/out"
exec uv run --offline --project "$SPIKE_DIR" python -I "${CORRECTED_PY:-$SPIKE_DIR/reconstruct/corrected.py}" "$@"
