#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U5): step `b9-separation` (R4, B9). The worker's reflection side imports nothing from projection, by any written form; it is shown failing
# on every planted reflection module that does (and passing a control that does not). A pass certifies that no static import path from reflection.py reaches
# projection.py in the worker package; it does not certify that no other channel exists (a scan is not a boundary).
set -eu
. "$SPIKE_DIR/worker/lib.sh"
fails=0
echo "== the interpreter (uv-managed only; a planted non-managed interpreter must be refused)"
interp_check || fails=$((fails + 1))
echo "== the worker's own reflection side"
wuv python -m checks.cli b9 "$W/gb_worker" || { echo "FAIL: the worker's reflection side reaches projection"; fails=$((fails + 1)); }
echo "== the control (a reflection module that does not import projection) must pass"
wuv python -m checks.cli b9 "$W/test/planted/b9-clean/gb_worker" || { echo "FAIL: the control was refused"; fails=$((fails + 1)); }
echo "== each planted reflection module that reaches projection must fail"
for d in "$W"/test/planted/b9/*/gb_worker; do
  if wuv python -m checks.cli b9 "$d"; then echo "FAIL: the planted case $(basename "$(dirname "$d")") passed"; fails=$((fails + 1)); else echo "   refused, as required: $(basename "$(dirname "$d")")"; fi
done
echo "b9-separation: $fails failure(s)"
[ "$fails" = 0 ]
