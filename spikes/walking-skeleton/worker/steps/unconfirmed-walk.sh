#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U5): step `unconfirmed-walk` (R4, R-42). The worker is driven over every claim of U6's plant table and this unit's own (built and exported in the container, network
# disabled) and over four bad requests, UNDER the network-denying sandbox (with the probe). Every frame the worker writes, of any id or type, is read: each request (one per claim row, the
# count is printed, plus the four bad ones) must get exactly its answer (a reply for each claim, an error for each bad request), a reply body must carry `meaning.confirmation` =
# `unconfirmed`, an error frame no meaning, and ANY other frame is a failure, including one written up to 2 s after the last answer, after the worker's input is closed, at EOF, or at any time before the worker EXITS (after a 2 s quiet period the walk waits up to 5 s for the exit, then reads what the worker wrote). A worker that never exits is a bounded blind spot. Shown refusing planted reply bodies and planted workers, each for its own reason. A pass certifies the worker's frames in this walk. It does not walk the server's
# envelope (the REPL's reply text beside the worker's body): there is no Python in the image to run the chain.
set -eu
. "$SPIKE_DIR/worker/lib.sh"
scratch_dir
fails=0
env_facts
echo "== the interpreter (uv-managed only; a planted non-managed interpreter must be refused)"
interp_check || fails=$((fails + 1))
echo "$SUBSTITUTION_NOTE"
echo "== the network-disabled check has teeth (the walk runs under it): without the sandbox the probe connects, inside it must not"
wuv python -m checks.cli netprobe --expect reachable
wuv_nonet python -m checks.cli netprobe --expect blocked
echo "== the checker passes the controls, and refuses each planted reply body for its own reason"
wuv python -m checks.cli reply "$W/test/planted/walk/reply-ok.json" || { echo "FAIL: the control reply was turned away"; fails=$((fails + 1)); }
wuv python -m checks.cli reply "$W/test/planted/walk/reply-binder-named-affirmed.json" || { echo "FAIL: a legitimate reply with a binder named as the forbidden field was turned away"; fails=$((fails + 1)); }
must_refuse "reply omits-field" "meaning.confirmation is None" wuv python -m checks.cli reply "$W/test/planted/walk/reply-omits-field.json" || fails=$((fails + 1))
must_refuse "reply no-meaning" "no \`meaning\` object" wuv python -m checks.cli reply "$W/test/planted/walk/reply-no-meaning.json" || fails=$((fails + 1))
must_refuse "reply says-affirmed" "not 'unconfirmed'" wuv python -m checks.cli reply "$W/test/planted/walk/reply-says-affirmed.json" || fails=$((fails + 1))
wuv python -m checks.cli reply "$W/test/planted/walk/reply-honest-full.json" || { echo "FAIL: the honest full reply was turned away"; fails=$((fails + 1)); }
must_refuse "reply stray-top" "\$.verdict is not an allowed field" wuv python -m checks.cli reply "$W/test/planted/walk/reply-stray-top.json" || fails=$((fails + 1))
must_refuse "reply stray-deep" ".flags[0].extra is not an allowed field" wuv python -m checks.cli reply "$W/test/planted/walk/reply-stray-deep.json" || fails=$((fails + 1))
must_refuse "reply object-for-list" ".binders must be a list" wuv python -m checks.cli reply "$W/test/planted/walk/reply-object-for-list.json" || fails=$((fails + 1))
must_refuse "reply list-for-object" ".meaning.reflection must be an object" wuv python -m checks.cli reply "$W/test/planted/walk/reply-list-for-object.json" || fails=$((fails + 1))
must_refuse "reply null-for-object" ".meaning.reflection must be an object" wuv python -m checks.cli reply "$W/test/planted/walk/reply-null-for-object.json" || fails=$((fails + 1))
must_refuse "reply object-in-plain-list" ".types[0] must be a plain value, not an object" wuv python -m checks.cli reply "$W/test/planted/walk/reply-object-in-plain-list.json" || fails=$((fails + 1))
must_refuse "reply case-variant" ".Statement is not an allowed field" wuv python -m checks.cli reply "$W/test/planted/walk/reply-case-variant.json" || fails=$((fails + 1))
must_refuse "reply object-in-leaf" ".statement must be a plain value" wuv python -m checks.cli reply "$W/test/planted/walk/reply-object-in-leaf.json" || fails=$((fails + 1))
must_refuse "reply hidden-affirmed" ".confirmed is not an allowed field" wuv python -m checks.cli reply "$W/test/planted/walk/reply-hidden-affirmed.json" || fails=$((fails + 1))
must_refuse "reply forged-newline" "control character" wuv python -m checks.cli reply "$W/test/planted/walk/reply-forged-newline.json" || fails=$((fails + 1))
must_refuse "reply file that does not exist" "REPLY-FILE-MISSING" wuv python -m checks.cli reply "$W/test/planted/walk/no-such-reply.json" || fails=$((fails + 1))
echo "== Lean builds and exports the claims (container, network disabled)"
export_claims "$SCRATCH/art" || { echo "FAIL: the export"; exit 1; }
echo "== each planted worker must fail the walk, for its own reason"
must_refuse "worker omits the field after its first reply" "meaning.confirmation is None" wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_omits_second.py" || fails=$((fails + 1))
must_refuse "worker errors on every claim" "expected a reply, got an error" wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_errors_on_claims.py" || fails=$((fails + 1))
must_refuse "worker replies once and errors on the rest" "expected a reply, got an error" wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_replies_once.py" || fails=$((fails + 1))
must_refuse "worker writes a late stray confirmed frame after its answer" "stray frame" wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_late_stray.py" || fails=$((fails + 1))
must_refuse "worker writes a confirmed frame 2.5 s after its input ends, then exits" "stray frame" wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_late_after_eof.py" || fails=$((fails + 1))
must_refuse "worker (timer thread) writes a confirmed frame 2.5 s after each answer" "stray frame" wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_late_after_eof_thread.py" || fails=$((fails + 1))
must_refuse "worker writes a confirmed frame at EOF" "stray frame" wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_eof_frame.py" || fails=$((fails + 1))
must_refuse "worker answers twice" "stray frame" wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_duplicate_reply.py" || fails=$((fails + 1))
must_refuse "worker writes a stray confirmed frame" "stray frame" wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" --worker-cmd python "$W/test/planted/walk/worker_stray_confirmed.py" || fails=$((fails + 1))
echo "== the worker: every claim must reply, every bad request must error, nothing else may be written"
wuv_nonet python -m checks.cli walk --artefacts "$SCRATCH/art" || { echo "FAIL: the worker's walk"; fails=$((fails + 1)); }
echo "unconfirmed-walk: $fails failure(s)"
[ "$fails" = 0 ]
