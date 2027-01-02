#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U7): step `rows-planted` (R5). The planted files of check_rows.py: each is a copy of the real rows file, landed.yaml
# or LOG.md with one thing broken, made in a scratch directory, and the checker must exit non-zero with the named message (a missing LD, a
# verdict outside the list, a 1.0 version, a row without the scope field, a holds row with no command, a holds row for view-integrity without
# the accepted header, a holds row whose log entry has another command or a non-zero exit, a holds LD3 row, a malformed landed.yaml, a B13
# row reading holds for an unplanted case, and more); the unbroken copy must pass. Host only; the scratch directory is removed at the end.
# Bash 3.2 compatible.
set -eu
export UV_PYTHON_PREFERENCE=only-managed
scratch=$(mktemp -d "${TMPDIR:-/tmp}/glassbox-rows-plants.XXXXXX")
cleanup() { rm -rf "$scratch"; }
trap cleanup EXIT
uv run --offline --project "$REPO_ROOT" python -I "$SPIKE_DIR/hygiene/rows_plants.py" "$REPO_ROOT" "$scratch/plants"
