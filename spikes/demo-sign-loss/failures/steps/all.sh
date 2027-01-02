#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U8): `run.sh all` (R21). Reruns the pipeline targets in order: env, lean, lean-negative, reflect, roundtrip,
# audit, explore, intent, views, failures, hygiene. It does not stop at a failure (so one log shows every target), prints one line
# per target with its exit code and seconds, and exits 0 only if every target exited 0. One Lean-heavy target at a time (they run one
# after the other). The comparator trial is not in the list. Each target regenerates its own outputs in the tree; the PM commits them.
# Bash 3.2 compatible.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
ORDER="env lean lean-negative reflect roundtrip corrected audit explore intent views failures hygiene"
summary=""
failed=0
for target in $ORDER; do
  echo "=== run.sh $target"
  start=$(date +%s)
  bash "$SPIKE_DIR/run.sh" "$target"
  rc=$?
  secs=$(( $(date +%s) - start ))
  echo "=== run.sh $target: exit $rc (${secs} s)"
  summary="$summary
  $target: exit $rc (${secs} s)"
  [ "$rc" -eq 0 ] || failed=$((failed + 1))
done
echo "=== run.sh all: summary$summary"
if [ "$failed" -eq 0 ]; then echo "run.sh all: every target exited 0"; exit 0; fi
echo "run.sh all: $failed target(s) did not exit 0"
exit 1
