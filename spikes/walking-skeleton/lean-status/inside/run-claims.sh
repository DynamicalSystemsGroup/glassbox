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
rm -f "$OUT"/*.json "$OUT"/*.err "$OUT"/*.rc "$OUT"/*.secs 2> /dev/null
export LEAN_PATH=$(cd /cache/project && lake env printenv LEAN_PATH)

if [ ! -f "$D/Emit.lean" ]; then echo "run-claims: the emitter is missing: $D/Emit.lean"; exit 1; fi

table=$(grep -v '^#' "$D/test/expected.txt" | awk -F'\t' -v g="$group" '$1 == g')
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
done <<< "$table"
wait

fails=0
while IFS=$'\t' read -r g file decl flags status floor export contains; do
  rc=$(cat "$OUT/$file.rc" 2> /dev/null || echo "?")
  echo "== $file ($decl): emitter exit $rc, $(cat "$OUT/$file.secs" 2> /dev/null || echo "?") s"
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
  for pair in "PlantPartial plant_partial proved partial_def 1" "PlantSorry plant_sorry open sorry 0"; do
    set -- $pair
    lean --run "$D/test/WeakEmit.lean" "$D/claims/$1.lean" "$2" > "$OUT/weak-$1.json" 2> "$OUT/weak-$1.err"
    lean --run "$D/test/Expect.lean" "$OUT/weak-$1.json" "$3" "$4" "*" "-" > "$OUT/weak-$1.verdict"
    got=$?
    cat "$OUT/weak-$1.verdict" | sed "s/^/   weak emitter on $1: /"
    if [ "$got" != "$5" ]; then echo "FAIL: the #print-axioms-only emitter on $1 gave oracle exit $got, expected $5"; fails=$((fails + 1)); fi
  done
fi

echo "run-claims $group: $fails failure(s)"
[ "$fails" = 0 ]
