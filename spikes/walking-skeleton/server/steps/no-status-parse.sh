#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U2): `run.sh no-status-parse`. R2: no Rust, Python or glue-script source compares, matches or parses a
# status value. Runs INSIDE the glassbox-skeleton container (GNU grep there): the scan over the real tree must be clean, then
# the planted files (made in a scratch directory at run time, from server/planted/cases.txt) must each be flagged or passed as
# their row says. Exit 0 only if both hold.
set -eu
exec docker run --rm --init --name "glassbox-no-status-parse-$$" \
  -v "$CACHE_VOLUME:/cache:ro" -v "$REPO_ROOT:/work:ro" -w /work \
  "$IMAGE" bash /work/spikes/walking-skeleton/server/inside/no-status-parse.sh
