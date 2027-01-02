#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U6): step `containment-test`. Shows the containment checks of `library-process` can fail: the step, in its test mode, is run
# once per PLANTED breach and must exit NON-ZERO each time; and once with no plant, where it must exit 0. Exits non-zero when a planted breach is not noticed.
# Plants: socket (a connection to the sentinel), write-outside (a file outside the scratch directory), host-write (a file in the repository mount), extra-mount
# (a volume mounted besides the two allowed), symlink (a symlink to a host path left in the output), fifo (a FIFO left in the output), results-symlink
# (the results file is a symlink to a host file that the step must not write through).
# It removes what the plants create, by exact name.
set -u
step="$SPIKE_DIR/lean-real/steps/library-process.sh"
res="$SPIKE_DIR/results"
# the symlink of the results-symlink plant is relative, so that it resolves both on the host and in the container (/work is the same tree)
target="$res/u6-results-target.txt"
victim="$res/u6-victim.txt"
fails=0
cleanup() {
  # the temp-link plant plants library-process.json.tmp.1 .. .4000 (symlinks made by this test's plant); removed by that name family
  rm -f "$res"/library-process.json.tmp.* "$victim"
  rm -f "$res/u6-planted-host-write.txt" "$res/u6-planted-link" "$res/u6-planted-fifo" "$res/library-process.json" "$res/u6-results-target.txt"
  docker volume rm glassbox-u6-extra > /dev/null 2>&1 || true
}
trap 'cleanup' EXIT
cleanup
for plant in socket write-outside host-write extra-mount symlink fifo results-symlink temp-link temp-link-old; do
  echo "=== containment-test: planted breach '$plant' (the step must exit non-zero)"
  docker volume create glassbox-u6-extra > /dev/null
  echo "untouched" > "$target"
  echo "untouched" > "$victim"
  if [ "$plant" = results-symlink ]; then ln -s u6-results-target.txt "$res/library-process.json"; fi
  LP_TEST=containment LP_PLANT="$plant" LP_BOUND=600 bash "$step"
  rc=$?
  if [ "$plant" = results-symlink ] && [ "$(cat "$target")" != "untouched" ]; then
    echo "FAIL: the step wrote THROUGH the symlink to the host file ($(cat "$target"))"; fails=$((fails + 1))
  fi
  if [ "$plant" = temp-link ] && [ "$(cat "$victim")" != "untouched" ]; then
    echo "FAIL: the results write followed a symlink planted at its temporary name: the victim file now reads: $(head -c 60 "$victim")"; fails=$((fails + 1))
  fi
  # the power of the plant: against the OLD copy-out, run in the container with the pid raised above 4500, the victim MUST be overwritten; a plant that
  # leaves it untouched there would also leave it untouched against the fixed code, for no reason (it could pass vacuously)
  if [ "$plant" = temp-link-old ] && [ "$(cat "$victim")" = "untouched" ]; then
    echo "FAIL: the temp-link plant did NOT overwrite the victim through the OLD copy-out (pid above 4500): the plant is vacuous"; fails=$((fails + 1))
  fi
  cleanup
  if [ "$rc" = 0 ]; then echo "FAIL: the planted breach '$plant' was not noticed (step exit 0)"; fails=$((fails + 1)); else echo "ok: '$plant' noticed (step exit $rc)"; fi
done
echo "=== containment-test: no plant (the step must exit 0)"
LP_TEST=containment LP_PLANT="" LP_BOUND=600 bash "$step"
rc=$?
if [ "$rc" != 0 ]; then echo "FAIL: the step exited $rc with no plant"; fails=$((fails + 1)); else echo "ok: no plant, step exit 0"; fi
echo "containment-test: $fails failure(s)"
[ "$fails" = 0 ]
