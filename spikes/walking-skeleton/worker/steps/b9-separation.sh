#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U5): step `b9-separation` (R4, B9). The worker's reflection side imports nothing from projection by the routes the scan reads, and is shown
# refusing each planted reflection module, FOR THE REASON written in the plant's expect.txt (a refusal for another reason, a missing plant directory or fewer than 20 plants, or an empty expected text, fails
# the step). A pass certifies: no import path from `reflection.py` or the package `__init__.py` reaches `projection` (written imports, relative imports, subpackage directories, a loader imported under another name, a star import, the package root),
# no `projection` token in a name, attribute or string on the reflection side, and no use of the routes the scan cannot read (`getattr`, `vars`, `sys.modules`, `import_module`, `__import__`,
# `exec`, `eval`, `compile`, ...). It does NOT certify: data flow (both modules live in one process), a module file read as text and run, or any route not in that list. A scan is not a boundary.
set -eu
. "$SPIKE_DIR/worker/lib.sh"
fails=0
echo "== the interpreter (uv-managed only; a planted non-managed interpreter must be refused)"
interp_check || fails=$((fails + 1))
echo "== the worker's own reflection side"
wuv python -m checks.cli b9 "$W/gb_worker" || { echo "FAIL: the worker's reflection side reaches projection"; fails=$((fails + 1)); }
echo "== the control (a reflection module that does not import projection) must pass"
wuv python -m checks.cli b9 "$W/test/planted/b9-clean/gb_worker" || { echo "FAIL: the control was turned away"; fails=$((fails + 1)); }
echo "== each planted reflection module that reaches projection must be refused, for its own reason"
count=0
for d in "$W"/test/planted/b9/*/gb_worker; do
  [ -d "$d" ] || continue
  case_dir=$(dirname "$d")
  if [ ! -f "$case_dir/expect.txt" ]; then echo "FAIL: planted case $(basename "$case_dir") has no expect.txt"; fails=$((fails + 1)); continue; fi
  want=$(head -n 1 "$case_dir/expect.txt")  # an empty first line is refused by must_refuse
  count=$((count + 1))
  must_refuse "b9 case $(basename "$case_dir")" "$want" wuv python -m checks.cli b9 "$d" || fails=$((fails + 1))
done
plant_count_check b9 "$count" 20 || fails=$((fails + 1))
echo "b9-separation: $fails failure(s)"
[ "$fails" = 0 ]
