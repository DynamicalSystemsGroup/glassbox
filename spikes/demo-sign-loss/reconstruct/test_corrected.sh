#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U10): the Lean-backed plants of the corrected-claim check (finding F2). Each plant builds a temporary root
# (reconstruct/.build/plant-*, removed at the end; the real tree is never written), runs `corrected.py --root ROOT` for real (two
# containers, route (a)) and reads the corrected claim's formal status from that root. Expected:
#   good             exit 0, binding `accepted`, formal `established`
#   drop-hypothesis  exit 1, binding `rejected` (Lean refuses both theorems), formal `not established`   (the F2 record)
#   flip-relation    exit 1, binding `rejected`, formal `not established`                                 (sqrt(x**2) = -x)
# One Lean-heavy process at a time (corrected.py waits for an idle machine). Bash 3.2 compatible. Exit 0 only if every row passes.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/.." && pwd)}
export SPIKE_DIR IMAGE=${IMAGE:-glassbox-skeleton} CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}
export UV_PYTHON_PREFERENCE=only-managed
unset PYTHONDONTWRITEBYTECODE
PY() { uv run --offline --project "$SPIKE_DIR" python -I "$@"; }
BUILD="$SPIKE_DIR/reconstruct/.build"
mkdir -p "$BUILD"
fail=0
pass=0
ok() { pass=$((pass + 1)); echo "PASS $1"; }
bad() { fail=$((fail + 1)); echo "FAIL $1"; }
before=$(cd "$SPIKE_DIR/reconstruct/out" && find . -type f -print0 | sort -z | xargs -0 shasum -a 256 | shasum -a 256)

state_of() {  # ROOT -> the corrected claim's formal state and cause
  PY -c '
import sys
sys.path[:0] = [sys.argv[1], sys.argv[1] + "/reflect"]
from intent import choices, status
row = choices.choose(status.Paths.under(sys.argv[2]), "cancellation")["formal"]
print(row["state"] + " | " + str(row.get("cause"))[:240])
' "$SPIKE_DIR" "$1"
}

run_plant() {  # KIND EXPECT_EXIT EXPECT_RESULT EXPECT_STATE
  kind=$1; want_rc=$2; want_result=$3; want_state=$4
  root=$(mktemp -d "$BUILD/plant-XXXXXX")
  PY "$SPIKE_DIR/reconstruct/tests/make_corrected_plants.py" "$kind" "$root"
  PY "$SPIKE_DIR/reconstruct/corrected.py" --root "$root" > "$root/run.log" 2>&1
  rc=$?
  echo "--- plant $kind: exit $rc"
  sed 's/^/    /' "$root/run.log"
  [ "$rc" = "$want_rc" ] && ok "$kind: exit $want_rc" || bad "$kind: exit $rc, expected $want_rc"
  result=$(PY -c 'import json,sys; print(json.load(open(sys.argv[1]))["result"])' "$root/reconstruct/out/corrected.json" 2>&1)
  [ "$result" = "$want_result" ] && ok "$kind: binding result '$result'" || bad "$kind: binding result '$result', expected '$want_result'"
  st=$(state_of "$root")
  echo "    formal: $st"
  case "$st" in "$want_state"*) ok "$kind: corrected claim reads '$want_state'" ;; *) bad "$kind: corrected claim reads '$st', expected '$want_state'" ;; esac
  rm -rf "$root"
}

run_plant good 0 accepted established
run_plant drop-hypothesis 1 rejected "not established"
run_plant flip-relation 1 rejected "not established"

after=$(cd "$SPIKE_DIR/reconstruct/out" && find . -type f -print0 | sort -z | xargs -0 shasum -a 256 | shasum -a 256)
[ "$before" = "$after" ] && ok "the real reconstruct/out is byte-identical after the plants" || bad "the real reconstruct/out changed"
left=$(find "$BUILD" -maxdepth 1 -name 'plant-*' -o -maxdepth 1 -name 'stage-*' | wc -l | tr -d ' ')
[ "$left" = "0" ] && ok "no plant root or scratch directory left behind" || bad "$left plant or scratch directories left behind"
echo "corrected plants: $pass pass, $fail fail"
[ "$fail" -eq 0 ] && { echo ALL PASS; exit 0; }
exit 1
