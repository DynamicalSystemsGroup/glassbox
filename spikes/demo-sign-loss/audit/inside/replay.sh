#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U7): runs INSIDE a fresh replay container, POSIX sh. It mounts the volume (read-only, only for the toolchain),
# the export (read-only, at $EXPORT) and ONE writable directory, /work/report. It runs no claim code: one replay tool on one export.
# Usage: replay.sh leanchecker | leanchecker-paranoid | lean4lean. Exit status: the tool's (124 when the time limit killed it).
# The tools have no safe version flag (`leanchecker --version` waits forever and `lean4lean --version` replays the toolchain), so each is
# identified by the SHA-256 of its binary beside the toolchain's `lean --version`. Never run a tool here without its export flag.
set -u
TOOL=${1:-}
LIMIT=${AUDIT_REPLAY_TIMEOUT:-2700}
R=/work/report
BIN=$(cd /cache/project && lake env printenv LEAN_SYSROOT)/bin
case "$TOOL" in
  leanchecker|leanchecker-paranoid) FLAG=--from-export ;;
  lean4lean) FLAG=--import ;;
  *) echo "replay: unknown tool '$TOOL'" >&2; exit 2 ;;
esac
{ echo "binary_sha256=$(sha256sum "$BIN/$TOOL" | cut -d' ' -f1)"; echo "toolchain=$("$BIN/lean" --version)"; } > "$R/version.txt"
echo "$TOOL $FLAG $EXPORT" > "$R/command.txt"
t=$(date +%s)
timeout -k 10 "$LIMIT" "$BIN/$TOOL" "$FLAG" "$EXPORT" > "$R/report.txt" 2>&1
rc=$?
echo $(( $(date +%s) - t )) > "$R/secs"
exit $rc
