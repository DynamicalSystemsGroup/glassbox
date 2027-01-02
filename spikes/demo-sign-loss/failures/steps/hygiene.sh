#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U8): `run.sh hygiene` (R20). The package stays inside spikes/demo-sign-loss/ and the repository's rules:
# the branch's own diff (main-side paths brought by the merges of origin/main excluded by combined diff and cross-checked), no src/
# path, no container left, every container, image and volume named glassbox- (the image glassbox-skeleton and the volume
# glassbox-skeleton-mathlib excepted and listed), no file over 1 MB, no secret, host path, personal name, email address or AI
# attribution in a file, no scratch left. Host only; it only reads. Exit 0 only if every check passes. Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export UV_PYTHON_PREFERENCE=only-managed
unset PYTHONDONTWRITEBYTECODE
exec uv run --offline --project "$SPIKE_DIR" python -I "$SPIKE_DIR/failures/hygiene.py" "$@"
