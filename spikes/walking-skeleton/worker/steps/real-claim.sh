#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U5): step `real-claim` (R4). The claims of U6's plant table and this unit's own plants are built and exported by Lean inside the skeleton image with its network disabled
# and the repository mounted read-only. What is copied out of the container is unpacked by `checks/safe_untar.py`, which refuses (with a printed reason) a symlink, hardlink, fifo, device node, unsafe or
# colliding name; each container plant must be refused for ITS reason, and the tar-level plants (no container) are run too. The worker's reflection, read from the exports and never from the source text,
# is checked against the hand-written table (worker/test/expected-reflection.txt), for byte identity (the twin, two runs, a fresh process under two hash seeds, after another claim); the command that
# does so runs under the network-denying sandbox. A pass certifies exactly what the lines below print. The reflection of the local-instance plant is a KNOWN BLIND SPOT (recorded as such in the table).
set -eu
. "$SPIKE_DIR/worker/lib.sh"
scratch_dir
fails=0
env_facts
echo "== the interpreter (uv-managed only; a planted non-managed interpreter must be refused)"
interp_check || fails=$((fails + 1))
echo "$SUBSTITUTION_NOTE"
echo "== the network-disabled check has teeth: the probe connects to a listener it starts; without the sandbox it must connect, inside it must not"
wuv python -m checks.cli netprobe --expect reachable
wuv_nonet python -m checks.cli netprobe --expect blocked
echo "== PLANTS at the tar level (no container): absolute name, .., device node, duplicate, collisions, a directory that becomes a symlink, symlink, hardlink, fifo; the hand-built exports (shadowing name, newline in a binder, a user's own Real, casts in argument positions)"
wuv python -m checks.cli plants || fails=$((fails + 1))
echo "== PLANTS from the container: the export holds a symlink, a fifo or a hardlink in place of a file; the copy-out must refuse it FOR THAT REASON (a docker failure or a timeout is not a refusal)"
for p in symlink fifo hardlink; do
  must_refuse "container output with a $p" "copy-out: refused $p" env GB_PLANT=$p bash -c '. "$1"; export_claims "$2" CastTwin' _ "$W/lib.sh" "$SCRATCH/plant-$p" || fails=$((fails + 1))
done
echo "== Lean builds and exports the claims (container, network disabled, repository read-only)"
export_claims "$SCRATCH/art" || { echo "FAIL: the export"; exit 1; }
for d in "$SCRATCH"/art/*/; do
  echo "   $(basename "$d"): export $(wc -c < "$d/export.ndjson") bytes, lean exit $(cat "$d/build.exit"), olean sha256/16 $(cut -c1-16 "$d/olean.sha256")"
  if [ "$(cat "$d/build.exit")" != 0 ]; then echo "FAIL: lean exited $(cat "$d/build.exit") on $(basename "$d")"; fails=$((fails + 1)); fi
done
echo "== U4's emitter, unchanged, on the statement-rewrite claim (what the emitter says about it; the status is printed, not read)"
container_run "$SCRATCH/emit.txt" "glassbox-worker-emit-$$" bash /work/spikes/walking-skeleton/worker/inside/emit-macro.sh && cat "$SCRATCH/emit.txt" || { echo "FAIL: the emitter run"; fails=$((fails + 1)); }
echo "== the reflection (worker run with the network disabled)"
wuv_nonet python -m checks.cli real-claim --artefacts "$SCRATCH/art" || fails=$((fails + 1))
echo "real-claim: $fails failure(s)"
[ "$fails" = 0 ]
