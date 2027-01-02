#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U3c): `run.sh hygiene [BASE]` (R13). Exits 0 on the clean tree; otherwise prints a named
# `HYGIENE-FAIL <name>: ...` for each problem and exits 1: outside-zone (a tracked path outside spikes/demo-knowledge-complex/
# in `git diff --name-only BASE..HEAD`), src-path, big-file (over 1 MB), container-running / container-stopped (a glassbox-wp25-env-,
# glassbox-kc-lean- or glassbox-kc-print- container left), host-path and vendor-name (text scans: hints, never the guarantee),
# launch-unchecked (a static text check that each docker launch goes through the mount policy: a hint). BASE defaults to the
# merge-base with origin/dev. Tests point REPO_ROOT at a scratch repository. Bash 3.2 compatible.
set -u
STEPS=$(cd "$(dirname "$0")" && pwd)
SPIKE_DIR=${SPIKE_DIR:-$(cd "$STEPS/../.." && pwd)}
REPO_ROOT=${REPO_ROOT:-$(cd "$SPIKE_DIR/../.." && pwd)}
export REPO_ROOT
export UV_PYTHON_PREFERENCE=only-managed
exec uv run --frozen --offline --project "$SPIKE_DIR" python -I "$STEPS/../scan.py" "$@"
