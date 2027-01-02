#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U5): step `no-model` (R4, B3). A search of the worker's imports, declared dependencies and locked packages: everything must be the standard library, no
# string may be run as code, and no standard-library module that can reach the network or start a program may be imported (a list of module names, not vendor names). Each planted worker is
# refused FOR THE REASON in its expect.txt (a missing plant directory or fewer than 7 plants fails the step). A pass certifies what the search reads: the worker's Python imports (written and
# by constant import string), the use of exec/eval/compile/dynamic loading, and its pyproject.toml and uv.lock. It does not certify what a permitted module does at run time.
set -eu
. "$SPIKE_DIR/worker/lib.sh"
fails=0
echo "== the interpreter (uv-managed only; a planted non-managed interpreter must be refused)"
interp_check || fails=$((fails + 1))
echo "== the lock is current and names only the worker"
uv lock --check --offline --project "$W" || { echo "FAIL: uv.lock is not current"; fails=$((fails + 1)); }
echo "== the worker"
wuv python -m checks.cli no-model "$W" || { echo "FAIL: the worker names a model client or something beyond the standard library"; fails=$((fails + 1)); }
echo "== each planted worker must be refused, for its own reason"
count=0
for d in "$W"/test/planted/no-model/*/; do
  [ -d "$d" ] || continue
  d=${d%/}
  if [ ! -f "$d/expect.txt" ]; then echo "FAIL: planted worker $(basename "$d") has no expect.txt"; fails=$((fails + 1)); continue; fi
  IFS= read -r want < "$d/expect.txt"
  count=$((count + 1))
  must_refuse "worker $(basename "$d")" "$want" wuv python -m checks.cli no-model "$d" || fails=$((fails + 1))
done
plant_count_check no-model "$count" 7 || fails=$((fails + 1))
echo "no-model: $fails failure(s)"
[ "$fails" = 0 ]
