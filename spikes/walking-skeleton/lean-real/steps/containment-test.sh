#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U6): step `containment-test`. Shows the containment checks of `library-process` can fail: the step, in its test mode, is run
# once per PLANTED breach (a socket opened, a write outside the container's scratch directory, a write into the repository mount, an extra mount) and
# must exit NON-ZERO each time; and once with no plant, where it must exit 0. Exits non-zero when a planted breach is not noticed.
# It removes what the plants create, by exact name: the file the host-write plant makes, and the volume of the extra-mount plant.
set -u
step="$SPIKE_DIR/lean-real/steps/library-process.sh"
fails=0
cleanup() {
  rm -f "$SPIKE_DIR/results/u6-planted-host-write.txt"
  docker volume rm glassbox-u6-extra > /dev/null 2>&1 || true
}
trap cleanup EXIT
docker volume create glassbox-u6-extra > /dev/null
for plant in socket write-outside host-write extra-mount; do
  echo "=== containment-test: planted breach '$plant' (the step must exit non-zero)"
  LP_TEST=containment LP_PLANT="$plant" LP_BOUND=600 bash "$step"
  rc=$?
  cleanup; docker volume create glassbox-u6-extra > /dev/null
  if [ "$rc" = 0 ]; then echo "FAIL: the planted breach '$plant' was not noticed (step exit 0)"; fails=$((fails + 1)); else echo "ok: '$plant' noticed (step exit $rc)"; fi
done
echo "=== containment-test: no plant (the step must exit 0)"
LP_TEST=containment LP_PLANT="" LP_BOUND=600 bash "$step"
rc=$?
if [ "$rc" != 0 ]; then echo "FAIL: the step exited $rc with no plant"; fails=$((fails + 1)); else echo "ok: no plant, step exit 0"; fi
echo "containment-test: $fails failure(s)"
[ "$fails" = 0 ]
