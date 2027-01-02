#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U5): step `no-model` (R4, B3). A search of the worker's imports, declared dependencies and locked packages for a model client; it also
# refuses every import or dependency beyond the standard library: that one rule is the check (no list of client names is kept). Shown failing on four planted workers.
# A pass certifies what the search reads: the worker's Python imports (written and by import string) and its pyproject.toml and uv.lock; not what a
# standard-library module could be made to do at run time.
set -eu
. "$SPIKE_DIR/worker/lib.sh"
fails=0
echo "== the interpreter (uv-managed only; a planted non-managed interpreter must be refused)"
interp_check || fails=$((fails + 1))
echo "== the lock is current and names only the worker"
uv lock --check --offline --project "$W" || { echo "FAIL: uv.lock is not current"; fails=$((fails + 1)); }
echo "== the worker"
wuv python -m checks.cli no-model "$W" || { echo "FAIL: the worker names a model client or something beyond the standard library"; fails=$((fails + 1)); }
echo "== each planted worker must fail"
for d in "$W"/test/planted/no-model/*/; do
  if wuv python -m checks.cli no-model "${d%/}"; then echo "FAIL: the planted worker $(basename "$d") passed"; fails=$((fails + 1)); else echo "   refused, as required: $(basename "$d")"; fi
done
echo "no-model: $fails failure(s)"
[ "$fails" = 0 ]
