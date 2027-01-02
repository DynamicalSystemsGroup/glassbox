#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U4): `run.sh explore` (R9, R10). Regenerates explore/out/ (rows.json, curve.svg, curve.json,
# gap-histogram.svg, gap-histogram.json) from the loaded, guarded reflection record reflect/out/reflection.json and the committed
# pin lean/captures/source-pin.txt, then validates the outputs against them. Host code only: no container runs here,
# because explore/out/ is a trusted output (only host code writes it; a symlink or hard link at an output name is refused).
# Extra arguments go to run_explore.py (--out-dir, --record, --pin). Exit 0 only if every output was written and validated.
# Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export UV_PYTHON_PREFERENCE=only-managed
unset PYTHONDONTWRITEBYTECODE
exec uv run --offline --project "$SPIKE_DIR" python -I "$SPIKE_DIR/explore/run_explore.py" "$@"
