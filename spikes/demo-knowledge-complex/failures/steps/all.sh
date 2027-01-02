#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U7): `run.sh all` (R14's verification). Reruns every command LOG.md cites, in the order it cites them:
# env, build, semweb, lean, bridge, audit, status, views (only if the target exists), failures, hygiene. Each command's own output
# passes through; each is followed by `run.sh <target>: rc=N`; the run stops at the first non-zero exit with that exit code. A
# required target that does not exist is the dispatcher's own refusal (rc 2), not a skip. Bash 3.2 compatible.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
count=0
for t in env build semweb lean bridge audit status views failures hygiene; do
  if [ "$t" = views ]; then
    have=""
    for f in "$SPIKE_DIR"/*/steps/views.sh; do [ -e "$f" ] && have=$f; done
    if [ -z "$have" ]; then echo "run.sh views: not present, skipped"; continue; fi
  fi
  echo "== run.sh $t"
  bash "$SPIKE_DIR/run.sh" "$t"
  rc=$?
  echo "run.sh $t: rc=$rc"
  count=$((count + 1))
  if [ "$rc" -ne 0 ]; then
    echo "all: stopped at run.sh $t (rc=$rc) after $count command(s)"
    echo "all: run.sh $t exited non-zero (rc=$rc); the output of run.sh $t above says why"
    exit "$rc"
  fi
done
echo "all: $count command(s), every rc 0"
