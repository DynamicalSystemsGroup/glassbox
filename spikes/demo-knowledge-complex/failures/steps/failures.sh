#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U7): `run.sh failures` (R12). The nine domain failure tests in one runner, each with its defect, its
# expected observation and its observed result, each red with the defect injected into a scratch copy and green without it, and a
# tenth planted case that is not injected. Row 6 runs a real Lean print in a container (after waiting while any glassbox-kc-
# container runs). Exit 0 only if rows 1 to 9 are caught and the tenth shows `not triggered`. Python only through the spike's own
# locked project. Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export UV_PYTHON_PREFERENCE=only-managed
cd "$SPIKE_DIR"
exec uv run --frozen --offline --project "$SPIKE_DIR" python -m failures.runner
