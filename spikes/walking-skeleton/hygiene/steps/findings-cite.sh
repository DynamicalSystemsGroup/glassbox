#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U7): step `findings-cite` (R7, R8). Every numbered finding of docs/design/skeleton-findings.md cites an existing entry
# of LOG.md; the planted findings (one citing nothing, one citing an absent entry, a document with no findings, and the LD1 finding with
# each of R8's three sentences removed in turn) must each make the check report them; then the real document is checked. A pass
# certifies: every finding cites at least one entry that exists, and the finding tagged LD1-library says that `blocked` holds only for
# the pinned v4.37.0, is not a proof, and that the separate process is the default. It does not certify that a cited entry supports the
# finding: a reviewer reads that. Host only; reads the repository. Bash 3.2 compatible.
set -eu
export UV_PYTHON_PREFERENCE=only-managed
echo "== findings-cite: the planted inputs"
uv run --offline --project "$REPO_ROOT" python -I "$SPIKE_DIR/hygiene/hygiene_plants.py"
echo "== findings-cite: the findings"
uv run --offline --project "$REPO_ROOT" python -I "$SPIKE_DIR/hygiene/hygiene_check.py" findings-cite
