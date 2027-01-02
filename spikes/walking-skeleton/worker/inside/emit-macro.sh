#!/bin/bash
# THROWAWAY SPIKE (S0/WP7-U5): runs INSIDE the container (network disabled, repository read-only). Runs U4's emitter UNCHANGED (lean-status/Emit.lean, by path, --skip-export: the route is not the point)
# on this unit's statement-rewrite claim (claims/PlantMacroRewrite.lean), and prints the emitter's `status` and `floor_items` fields as it wrote them. Nothing here reads or decides a status:
# it shows what the emitter said about a claim whose statement was rewritten by a macro in the file.
set -u
export LEAN_PATH=$(cd /cache/project && lake env printenv LEAN_PATH)
out=$(lean --run /work/spikes/walking-skeleton/lean-status/Emit.lean --skip-export /work/spikes/walking-skeleton/worker/claims/PlantMacroRewrite.lean rewritten); rc=$?
echo "emit-macro: emitter exit $rc"
printf '%s\n' "$out" | grep -o '"status":{[^}]*}'
printf '%s\n' "$out" | grep -o '"floor_items":\[[^]]*\]'
printf '%s\n' "$out" | grep -o '"label":"[^"]*"' | head -1
