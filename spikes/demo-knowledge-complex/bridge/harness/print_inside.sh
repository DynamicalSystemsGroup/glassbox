#!/bin/sh
# THROWAWAY SPIKE (S0/WP25-U3): runs INSIDE the container started by bridge/leanprint.py (POSIX sh). The repository's lean/ is
# mounted read-only at /work/lean, this script and the harness read-only at /in, the Mathlib volume read-only at /cache; the
# only writable place is /out, this container's own scratch. It compiles the definitions and the data module, then evaluates
# the harness, and records each step's exit code. The verdict is read by the host after this container has exited.
set -u
LIMIT=${KC_LEAN_TIMEOUT:-300}
B=/out/build
mkdir -p "$B/KC/Data"
: > /out/status.tsv
lrc=0
( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env lean --root=/work/lean -o "$B/KC/Cx.olean" /work/lean/KC/Cx.lean ) > /out/lean-Cx.txt 2>&1
lrc=$?
if [ "$lrc" -eq 0 ]; then
  ( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env lean --root=/work/lean -o "$B/KC/Data/$KC_MODULE.olean" "/work/lean/KC/Data/$KC_MODULE.lean" ) > /out/lean-data.txt 2>&1
  lrc=$?
fi
printf 'lean\t%s\n' "$lrc" >> /out/status.tsv
[ "$lrc" -eq 0 ] || exit 0
( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env lean --json /in/Print.lean ) > /out/print.jsonl 2>&1
printf 'print\t%s\n' "$?" >> /out/status.tsv
exit 0
