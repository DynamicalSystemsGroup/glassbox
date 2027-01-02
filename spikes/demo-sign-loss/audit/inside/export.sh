#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U7): STAGE TWO, the export container. Started only after the build container has exited; it runs no claim
# code (leanexport reads the compiled .olean files). It mounts the volume, the compiled modules (/work/build, read-only) and ONE
# writable directory, /work/out. Environment: NAMES (the declarations to export). Writes /work/out/audit.ndjson and row.tsv (label,
# file relative to the export root, exit code, seconds, SHA-256, bytes, names, command): the hash is recorded HERE, by this container.
set -u
LIMIT=${AUDIT_EXPORT_TIMEOUT:-900}
VOLPROJ=/cache/project
OUT=/work/out
BIN=$(cd "$VOLPROJ" && lake env printenv LEAN_SYSROOT)/bin
cmd="cd $VOLPROJ && LEAN_PATH=/work/build lake env $BIN/leanexport Audit -- $NAMES"
t=$(date +%s)
( cd "$VOLPROJ" && LEAN_PATH=/work/build timeout "$LIMIT" lake env "$BIN/leanexport" Audit -- $NAMES ) > "$OUT/audit.ndjson" 2> "$OUT/export.err"
rc=$?
secs=$(( $(date +%s) - t ))
sha=$(sha256sum "$OUT/audit.ndjson" | cut -d' ' -f1); size=$(wc -c < "$OUT/audit.ndjson" | tr -d ' ')
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' audit audit/audit.ndjson "$rc" "$secs" "$sha" "$size" "$NAMES" "$cmd" > "$OUT/row.tsv"
echo "export audit: exit $rc, ${secs}s, $size bytes"
exit 0
