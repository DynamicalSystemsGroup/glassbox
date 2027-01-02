#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U5): step `unconfirmed-walk` (R4, R-42). The worker is driven over every claim of U6's plant table (built and exported in the container,
# network disabled) and over four bad requests; every frame it writes is read, and every reply body must carry `meaning.confirmation` = `unconfirmed` (no Confirm exists in
# this package) while an error frame carries no meaning. Shown failing on planted replies and on a planted worker that omits the field after its first reply.
# A pass certifies the worker's replies in this walk; the server's own envelope (the REPL's reply text beside it) is not walked here.
set -eu
. "$SPIKE_DIR/worker/lib.sh"
scratch_dir
fails=0
env_facts
echo "== the interpreter (uv-managed only; a planted non-managed interpreter must be refused)"
interp_check || fails=$((fails + 1))
echo "$SUBSTITUTION_NOTE"
echo "== the checker refuses each planted reply body, and passes the control"
wuv python -m checks.cli reply "$W/test/planted/walk/reply-ok.json" || { echo "FAIL: the control reply was refused"; fails=$((fails + 1)); }
for f in omits-field no-meaning says-confirmed hidden-confirmed; do
  if wuv python -m checks.cli reply "$W/test/planted/walk/reply-$f.json"; then echo "FAIL: the planted reply $f passed"; fails=$((fails + 1)); else echo "   refused, as required: $f"; fi
done
echo "== Lean builds and exports the claims (container, network disabled)"
export_claims "$SCRATCH/art"
echo "== the planted worker (unconfirmed on its first reply only) must fail the walk"
if wuv python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_omits_second.py"; then
  echo "FAIL: the planted worker passed the walk"; fails=$((fails + 1))
else echo "   refused, as required"; fi
echo "== the worker: every claim, then the bad requests"
wuv python -m checks.cli walk --artefacts "$SCRATCH/art" || { echo "FAIL: the worker's walk"; fails=$((fails + 1)); }
echo "unconfirmed-walk: $fails failure(s)"
[ "$fails" = 0 ]
