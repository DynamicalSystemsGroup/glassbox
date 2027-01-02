#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U4): `run.sh status` (R8, R9). Collects the one verdict record from the evidence files that exist
# (shape record, Lean capture, bridge record, and audit/report.json once U5 writes it), writes status/out/verdict.json, and
# prints the four statuses computed from it. No container is started. Python only through the spike's own locked project.
# Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export UV_PYTHON_PREFERENCE=only-managed
cd "$SPIKE_DIR"
exec uv run --frozen --offline --project "$SPIKE_DIR" python -m status.run_status "$SPIKE_DIR"
