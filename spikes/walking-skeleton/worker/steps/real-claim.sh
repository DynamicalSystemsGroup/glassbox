#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U5): step `real-claim` (R4). The claims of U6's plant table (and this unit's statement-rewrite plant) are built and exported by Lean inside the
# skeleton image with its network disabled; what is copied out of the container is refused if it holds a symlink, fifo, hardlink or any special file (planted);
# the worker's reflection, read from those exports and never from the source text, is checked against the hand-written table (worker/test/expected-reflection.txt),
# for byte identity (the twin, two runs, a fresh process under two hash seeds, after another claim), and it runs with the network disabled.
# A pass certifies exactly what the lines below print.
set -eu
. "$SPIKE_DIR/worker/lib.sh"
scratch_dir
fails=0
env_facts
echo "== the interpreter (uv-managed only; a planted non-managed interpreter must be refused)"
interp_check || fails=$((fails + 1))
echo "$SUBSTITUTION_NOTE"
echo "== the network-disabled check has teeth: the probe connects to a listener it starts; without the sandbox it must connect, inside it must not"
wuv python -m checks.cli netprobe --expect open
wuv_nonet python -m checks.cli netprobe --expect closed
echo "== PLANT: what is copied out of the container holds a symlink, a fifo or a hardlink in place of the export; the copy-out must refuse it (non-zero) and never follow it"
for p in symlink fifo hardlink; do
  if GB_PLANT=$p export_claims "$SCRATCH/plant-$p" CastTwin > "$SCRATCH/plant-$p.log" 2>&1; then
    echo "FAIL: the copy-out accepted a planted $p (exit 0)"; fails=$((fails + 1))
    ls -l "$SCRATCH/plant-$p/CastTwin/" 2>&1 | sed 's/^/      /'
  else echo "   refused, as required: $p ($(grep -h 'copy-out' "$SCRATCH/plant-$p.log" | head -1))"; fi
done
echo "== Lean builds and exports the claims (container, network disabled)"
export_claims "$SCRATCH/art"
for d in "$SCRATCH"/art/*/; do echo "   $(basename "$d"): export $(wc -c < "$d/export.ndjson") bytes, lean exit $(cat "$d/build.exit"), olean sha256/16 $(cut -c1-16 "$d/olean.sha256")"; done
echo "== the reflection (worker run with the network disabled)"
wuv_nonet python -m checks.cli real-claim --artefacts "$SCRATCH/art" || fails=$((fails + 1))
echo "real-claim: $fails failure(s)"
[ "$fails" = 0 ]
