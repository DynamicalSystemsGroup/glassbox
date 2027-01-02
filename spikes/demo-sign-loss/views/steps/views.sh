#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U6): `run.sh views` (R5, R18). Regenerates views/index.html and views/out/open.json from the committed,
# validated records: the five statuses (intent/status.py), U4's outputs (validated with explore/provenance.py first) and the
# reviewers' labels (intent/labels.py). Host code only: no container runs here, because both outputs are trusted (only host code
# writes them; a symlink or hard link at an output name is refused). Extra arguments go to run_views.py (--page-dir, --out-dir,
# --timeout). Exit 0 only if both files were written and read back byte for byte. Bash 3.2 compatible.
set -eu
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
export UV_PYTHON_PREFERENCE=only-managed
unset PYTHONDONTWRITEBYTECODE
exec uv run --offline --project "$SPIKE_DIR" python -I "$SPIKE_DIR/views/run_views.py" "$@"
