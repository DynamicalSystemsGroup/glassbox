#!/bin/sh
# THROWAWAY SPIKE (S0/WP25-U5): STAGE TWO, POSIX sh. Runs no claim code: leanexport reads the compiled .olean files of stage one
# (read-only at /build). Environment: MODULE (KC.Claims), NAMES (space separated declarations). The one writable mount is /out.
# Writes /out/export.ndjson, export.err and row.tsv (rc, seconds, sha256, bytes, command): the hash is recorded here.
set -u
LIMIT=${KC_EXPORT_TIMEOUT:-900}
BIN=$(cd /cache/project && lake env printenv LEAN_SYSROOT)/bin
cmd="cd /cache/project && LEAN_PATH=/build lake env leanexport $MODULE -- $NAMES"
t=$(date +%s)
( cd /cache/project && LEAN_PATH=/build timeout "$LIMIT" lake env "$BIN/leanexport" "$MODULE" -- $NAMES ) > /out/export.ndjson 2> /out/export.err
rc=$?
printf '%s\t%s\t%s\t%s\t%s\n' "$rc" "$(( $(date +%s) - t ))" "$(sha256sum /out/export.ndjson | cut -d' ' -f1)" "$(wc -c < /out/export.ndjson | tr -d ' ')" "$cmd" > /out/row.tsv
exit 0
