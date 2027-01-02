#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U5): step `real-claim` (R4). The claims of U6's plant table are built and exported by Lean inside the skeleton image with its network
# disabled; the worker's reflection, read from those exports and never from the source text, is checked against the hand-written table
# (worker/test/expected-reflection.txt), for byte identity (the twin, two runs, a fresh process under two hash seeds, after another claim), and it runs with the
# network disabled. A pass certifies exactly what the "checks" lines below print.
set -eu
. "$SPIKE_DIR/worker/lib.sh"
scratch_dir
env_facts
echo "== the network-disabled check has teeth: the probe connects to a listener it starts; without the sandbox it must connect, inside it must not"
wuv python -m checks.cli netprobe --expect open
wuv_nonet python -m checks.cli netprobe --expect closed
echo "== Lean builds and exports the claims (container, network disabled)"
export_claims "$SCRATCH/art"
for d in "$SCRATCH"/art/*/; do echo "   $(basename "$d"): export $(wc -c < "$d/export.ndjson") bytes, lean exit $(cat "$d/build.exit"), olean sha256/16 $(cut -c1-16 "$d/olean.sha256")"; done
echo "== the reflection (worker run with the network disabled)"
wuv_nonet python -m checks.cli real-claim --artefacts "$SCRATCH/art"
echo "real-claim: ok"
