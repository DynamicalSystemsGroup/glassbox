#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U7): step `rows` (R5). The rows files of docs/design/skeleton-checks/rows/ and landed.yaml through check_rows.py,
# exactly as R5 words the command. A pass certifies that each rows file is well formed, that each `holds` row cites a run that LOG.md
# records with the same command, date and exit status 0, that every required decision has a row, and that landed.yaml is well formed
# (an empty list is the honest state today and proves nothing beyond "none listed"). The rows are findings, never evidence that a
# trust property holds in the product. Host only; reads the repository. Bash 3.2 compatible.
set -eu
export UV_PYTHON_PREFERENCE=only-managed
CHECKS="$REPO_ROOT/docs/design/skeleton-checks"
echo "== rows: check_rows.py over the rows files"
uv run --offline --project "$REPO_ROOT" "$CHECKS/check_rows.py" "$CHECKS"/rows/*.rows.yaml
echo "== rows: check_rows.py --landed-form landed.yaml"
uv run --offline --project "$REPO_ROOT" "$CHECKS/check_rows.py" --landed-form "$CHECKS/landed.yaml"
