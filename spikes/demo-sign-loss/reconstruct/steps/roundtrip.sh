#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U3): `run.sh roundtrip` (R11, R12). Reads U2's reflection record, generates reconstruct/out/Roundtrip.lean
# with the restricted compiler, checks it in the image (route (a), one container, --rm, --network none, the volume read-only,
# reconstruct/ mounted read-only with the out directory the one writable mount) and writes reconstruct/out/roundtrip.json.
# Exit: 0 only if every theorem is accepted with axioms inside the allowlist and the imported side resolves to the constant.
# Extra arguments go to roundtrip.py (--record, --sidecar, --out-dir, --lean-file, --timeout). Never builds or fetches Mathlib.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export SPIKE_DIR
export IMAGE=${IMAGE:-glassbox-skeleton} CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}
export UV_PYTHON_PREFERENCE=only-managed
unset PYTHONDONTWRITEBYTECODE
mkdir -p "$SPIKE_DIR/reconstruct/out"
exec uv run --offline --project "$SPIKE_DIR" python -I "${ROUNDTRIP_PY:-$SPIKE_DIR/reconstruct/roundtrip.py}" "$@"
