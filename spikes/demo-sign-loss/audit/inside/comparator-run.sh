#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U7, route (c) and the direct trial): runs INSIDE a fresh container, POSIX sh. Mounts: the volume (read-only),
# the challenge export (/work/c) and the solution export (/work/s), both read-only, /work/project (a copy of the lake project files and
# the comparator config: Lake's working directory) and one writable directory, /work/out. Runs ONE command, exactly once, time-boxed.
#   lake       `lake comparator --config comparator.json --challenge-from-export ... --solution-from-export ... --json`: no
#              sandbox-disabling option. Without `bwrap` it is expected to stop before judging anything.
#   con-leche  `con-leche --compare CHALLENGE SOLUTION`: a direct trial, NOT route (c) and not a product claim.
# Writes out/<tag>.cmd .out .err .rc .secs. Exit status: 0 (the outcome is in <tag>.rc).
set -u
TAG=${1:-}
LIMIT=${AUDIT_COMPARATOR_TIMEOUT:-1800}
OUT=/work/out
BIN=$(cd /cache/project && lake env printenv LEAN_SYSROOT)/bin
case "$TAG" in
  lake)
    cd /work/project || exit 0
    echo "lake comparator --config comparator.json --challenge-from-export challenge.ndjson --solution-from-export audit.ndjson --json" > "$OUT/lake.cmd"
    set -- lake comparator --config comparator.json --challenge-from-export /work/c/challenge.ndjson --solution-from-export /work/s/audit.ndjson --json ;;
  con-leche)
    echo "con-leche --compare challenge.ndjson audit.ndjson" > "$OUT/con-leche.cmd"
    set -- "$BIN/con-leche" --compare /work/c/challenge.ndjson /work/s/audit.ndjson ;;
  *) echo "comparator-run: unknown tag '$TAG'" >&2; exit 0 ;;
esac
t=$(date +%s)
timeout -k 10 "$LIMIT" "$@" > "$OUT/$TAG.out" 2> "$OUT/$TAG.err"
rc=$?
echo "$rc" > "$OUT/$TAG.rc"
echo $(( $(date +%s) - t )) > "$OUT/$TAG.secs"
[ "$rc" -eq 124 ] && echo "killed by the $LIMIT second time box" > "$OUT/$TAG.note"
exit 0
