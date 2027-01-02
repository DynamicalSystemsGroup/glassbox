#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U6): runs INSIDE the container. For each row of test/expected.txt (the real claim and the planted claims of R4) it runs
# U4's emitter (lean-status/Emit.lean, by path, unchanged) on the claim file, then U4's oracle (lean-status/test/Expect.lean, by path) compares
# the reply with the row. It also checks the cast twin: the two replies' `label` fields are byte-identical.
# usage: run-plants.sh
set -u
U=/work/spikes/walking-skeleton/lean-status
D=/work/spikes/walking-skeleton/lean-real
OUT=/tmp/u6-plants
rm -rf "$OUT"; mkdir -p "$OUT"
export LEAN_PATH=$(cd /cache/project && lake env printenv LEAN_PATH)

table=$(grep -v '^#' "$D/test/expected.txt" | grep -v '^$')
fails=0
while IFS=$'\t' read -r g file decl flags status floor export contains; do
  key="$file.$decl"
  if [ ! -f "$D/claims/$file.lean" ]; then echo "== $file ($decl): FAIL: claim file claims/$file.lean is missing"; fails=$((fails + 1)); continue; fi
  args=(); [ "$flags" != "-" ] && args+=("$flags")
  s=$(date +%s)
  lean --run "$U/Emit.lean" "${args[@]}" "$D/claims/$file.lean" "$decl" > "$OUT/$key.json" 2> "$OUT/$key.err"
  rc=$?
  echo "== $file ($decl): emitter exit $rc, $(( $(date +%s) - s )) s"
  if [ "$rc" != 0 ]; then echo "FAIL: the emitter exited $rc"; head -c 600 "$OUT/$key.err"; fails=$((fails + 1)); continue; fi
  if lean --run "$U/test/Expect.lean" "$OUT/$key.json" "$status" "$floor" "$export" "$contains"; then :; else
    fails=$((fails + 1)); head -c 1500 "$OUT/$key.json"; echo; fi
done <<< "$table"

# The cast twin: the same artefact, so the `label` field (statement, status, audit) must be byte-identical.
if [ -f "$OUT/CastTwin.cast_explicit.json" ] && [ -f "$OUT/CastTwin.cast_implicit.json" ]; then
  a=$(lean --run "$U/test/Expect.lean" --field "$OUT/CastTwin.cast_explicit.json" label | sha256sum | cut -c1-16)
  b=$(lean --run "$U/test/Expect.lean" --field "$OUT/CastTwin.cast_implicit.json" label | sha256sum | cut -c1-16)
  echo "   cast twin label sha256/16: explicit $a, implicit $b"
  if [ "$a" = "$b" ]; then echo "   the two labels are byte-identical"; else echo "FAIL: the cast twin labels differ"; fails=$((fails + 1)); fi
else echo "FAIL: the cast twin replies are missing"; fails=$((fails + 1)); fi

echo "run-plants: $fails failure(s)"
[ "$fails" = 0 ]
