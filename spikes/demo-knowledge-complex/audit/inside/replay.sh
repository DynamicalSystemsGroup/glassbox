#!/bin/sh
# THROWAWAY SPIKE (S0/WP25-U5): one replay, POSIX sh, in a fresh container. The export is read-only at /export/export.ndjson, the
# volume read-only (for the toolchain only), the one writable mount is /out. Usage: replay.sh leanchecker | leanchecker-paranoid.
# The tools have no safe version flag, so each is identified by the SHA-256 of its binary beside `lean --version`.
set -u
TOOL=${1:-}
LIMIT=${KC_REPLAY_TIMEOUT:-2700}
case "$TOOL" in leanchecker|leanchecker-paranoid) ;; *) echo "replay: unknown tool '$TOOL'" >&2; exit 2 ;; esac
BIN=$(cd /cache/project && lake env printenv LEAN_SYSROOT)/bin
{ echo "binary_sha256=$(sha256sum "$BIN/$TOOL" | cut -d' ' -f1)"; echo "toolchain=$("$BIN/lean" --version)"; } > /out/version.txt
echo "$TOOL --from-export /export/export.ndjson" > /out/command.txt
t=$(date +%s)
timeout -k 10 "$LIMIT" "$BIN/$TOOL" --from-export /export/export.ndjson > /out/report.txt 2>&1
rc=$?
echo $(( $(date +%s) - t )) > /out/secs
echo "$rc" > /out/rc
exit 0
