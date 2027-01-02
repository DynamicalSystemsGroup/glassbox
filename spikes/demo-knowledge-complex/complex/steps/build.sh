#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U1): `run.sh build` (R2). Builds the clean complex with the library, writes canonical Turtle
# and its SHA-256, then makes the planted defects from it by named edits. Output: $COMPLEX_OUT (default complex/out).
# Python only through the spike's own locked project: uv run --frozen --offline. Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
OUT=${COMPLEX_OUT:-$SPIKE_DIR/complex/out}
export UV_PYTHON_PREFERENCE=only-managed
PY="uv run --frozen --offline --project $SPIKE_DIR python"
$PY "$SPIKE_DIR/complex/build_complex.py" "$OUT"
$PY "$SPIKE_DIR/complex/make_defects.py" "$OUT/clean.ttl" "$OUT"
echo "build: wrote $OUT"
