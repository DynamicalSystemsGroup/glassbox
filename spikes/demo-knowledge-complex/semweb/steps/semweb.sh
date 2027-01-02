#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U1): `run.sh semweb` (R3, R4). Reads the complex written by `run.sh build`
# ($COMPLEX_OUT, default complex/out) and writes the SHACL, SPARQL, OWL RL and API-versus-raw records to $SEMWEB_OUT
# (default semweb/out). Python only through the spike's own locked project. Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
CX=${COMPLEX_OUT:-$SPIKE_DIR/complex/out}
OUT=${SEMWEB_OUT:-$SPIKE_DIR/semweb/out}
export UV_PYTHON_PREFERENCE=only-managed
exec uv run --frozen --offline --project "$SPIKE_DIR" python "$SPIKE_DIR/semweb/run_semweb.py" "$CX" "$OUT"
