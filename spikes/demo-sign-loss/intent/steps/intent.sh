#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U5): `run.sh intent` (R15, R16, R17). Prints the five statuses from the current records and writes
# the host-generated intent/out/status.json for the interface. Host code only: no container runs here, because status.json is a
# trusted output (a symlink or hard link at the name is refused). It only READS the confirmation store; it never writes a
# confirmation. Extra arguments go to run_intent.py (--root, --out-dir, --no-write, --timeout). Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export UV_PYTHON_PREFERENCE=only-managed
unset PYTHONDONTWRITEBYTECODE
exec uv run --offline --project "$SPIKE_DIR" python -I "$SPIKE_DIR/intent/run_intent.py" "$@"
