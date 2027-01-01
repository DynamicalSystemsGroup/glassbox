#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U4): runs INSIDE the container. For each claim of a group in test/expected.txt it runs the Lean emitter
# (Emit.lean) on the claim file, then the test oracle (test/Expect.lean) compares the emitter's reply with the expected outcome.
# The Mathlib cache volume is used read-only: only its LEAN_PATH is read (a claim that imports Plausible finds it there).
# usage: run-claims.sh smoke|planted
set -u
group=${1:?usage: run-claims.sh smoke|planted}
D=/work/spikes/walking-skeleton/lean-status
OUT=/work/spikes/walking-skeleton/results/lean-status
mkdir -p "$OUT"
export LEAN_PATH=$(cd /cache/project && lake env printenv LEAN_PATH)

if [ ! -f "$D/Emit.lean" ]; then echo "run-claims: the emitter is missing: $D/Emit.lean"; exit 1; fi

# `planted` also runs the `hole` rows: known trust holes and limits, each expecting what the emitter DOES, labelled as such below.
table=$(grep -v '^#' "$D/test/expected.txt" | awk -F'\t' -v g="$group" '$1 == g || (g == "planted" && $1 == "hole")')
[ -n "$table" ] || { echo "run-claims: no claims for group $group"; exit 1; }

# Run the emitters in parallel: each one is its own Lean process (the export route takes about a minute and a half alone).
while IFS=$'\t' read -r g file decl flags status floor export contains; do
  (
    start=$(date +%s)
    args=(); [ "$flags" != "-" ] && args+=("$flags")
    lean --run "$D/Emit.lean" "${args[@]}" "$D/claims/$file.lean" "$decl" > "$OUT/$file.json" 2> "$OUT/$file.err"
    echo $? > "$OUT/$file.rc"
    echo $(( $(date +%s) - start )) > "$OUT/$file.secs"
  ) &
  while [ "$(jobs -r | wc -l)" -ge 4 ]; do sleep 1; done   # at most 4 at a time: the route is CPU bound and the host has 4 cores
done <<< "$table"
wait

fails=0
while IFS=$'\t' read -r g file decl flags status floor export contains; do
  rc=$(cat "$OUT/$file.rc" 2> /dev/null || echo "?")
  echo "== $file ($decl): emitter exit $rc, $(cat "$OUT/$file.secs" 2> /dev/null || echo "?") s"
  if [ "$g" = hole ]; then echo "   KNOWN TRUST HOLE / LIMIT row: the expectation below is what the emitter does, NOT a pass of the trust model"; fi
  if [ "$rc" != 0 ]; then echo "FAIL: the emitter exited $rc"; head -c 600 "$OUT/$file.err"; fails=$((fails + 1)); continue; fi
  if lean --run "$D/test/Expect.lean" "$OUT/$file.json" "$status" "$floor" "$export" "$contains"; then :; else fails=$((fails + 1)); fi
  for field in status floor_items export_check; do
    h=$(lean --run "$D/test/Expect.lean" --field "$OUT/$file.json" "$field" | sha256sum | cut -c1-16)
    echo "   field $field sha256/16: $h"
  done
done <<< "$table"

if [ "$group" = planted ]; then
  # The swap test: the same claims through an emitter that runs only `#print axioms`. It must NOT meet the partial def expectation
  # (the extra check is what names that floor item), and it must still meet the sorry one (it is a fair stand-in, not a broken one).
  # The swap check is SPECIFIC: the oracle's verdict must say the floor items are `-` and expected `partial_def` (a crashing emitter
  # also makes the oracle exit 1, but with another message, and must not satisfy it). Prints the verdict; returns 0 when it holds.
  # usage: swap_check <emitter.lean> <tag> <claim> <decl> <status> <kind> <expected exit of the oracle> <required text or ->
  swap_check() {
    lean --run "$D/test/$1" "$D/claims/$3.lean" "$4" > "$OUT/$2-$3.json" 2> "$OUT/$2-$3.err"
    lean --run "$D/test/Expect.lean" "$OUT/$2-$3.json" "$5" "$6" "*" "-" > "$OUT/$2-$3.verdict" 2>&1
    got=$?
    sed "s/^/   $2 on $3: /" "$OUT/$2-$3.verdict"
    [ "$got" = "$7" ] || return 1
    [ "$8" = "-" ] || grep -q -F -- "$8" "$OUT/$2-$3.verdict"
  }
  if swap_check WeakEmit.lean weak PlantPartial plant_partial proved partial_def 1 "floor items are -, expected partial_def"; then :; else
    echo "FAIL: the #print-axioms-only emitter on PlantPartial did not give the specific mismatch"; fails=$((fails + 1)); fi
  if swap_check WeakEmit.lean weak PlantSorry plant_sorry open sorry 0 "-"; then :; else
    echo "FAIL: the #print-axioms-only emitter on PlantSorry should have matched"; fails=$((fails + 1)); fi
  # The mutation that kills a vacuous swap check: an emitter that only crashes must NOT satisfy the specific check.
  if swap_check WeakCrash.lean crashmutant PlantPartial plant_partial proved partial_def 1 "floor items are -, expected partial_def"; then
    echo "FAIL: the swap check is vacuous: a crashing emitter satisfied it"; fails=$((fails + 1))
  else echo "   the swap check rejects a crashing emitter, as required"; fi

  # The export presence read must see a `def` (review P4): export a definition and list the declarations the emitter reads from it.
  if lean --run "$D/Emit.lean" --make-export "$D/claims/NotAClaim.lean" "$OUT/presence.ndjson" > "$OUT/presence.out" 2>&1 \
     && lean --run "$D/Emit.lean" --list-export "$OUT/presence.ndjson" > "$OUT/presence.list" 2>&1 \
     && grep -qx 'a9' "$OUT/presence.list"; then echo "   export presence read sees the def a9"
  else echo "FAIL: the export presence read does not list the def a9"; head -c 300 "$OUT/presence.out" "$OUT/presence.list"; fails=$((fails + 1)); fi
  rm -f "$OUT/presence.ndjson"
fi

echo "run-claims $group: $fails failure(s)"
[ "$fails" = 0 ]
