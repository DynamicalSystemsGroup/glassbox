#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U1): STAGE TWO, claim side. One container per claim module, started only after the claim container
# has exited and after the trusted export was written and hashed. It mounts the volume, the compiled claim modules
# (.lake/build, read-only) and ONE writable directory of its own, /work/out: it cannot see or write the trusted export.
# Environment: MOD (Claims or Refutation), NAMES (the declarations to export). Writes /work/out/<MOD>.ndjson and row.tsv.
set -u
LIMIT=${SIGNLOSS_TIMEOUT:-900}
VOLPROJ=/cache/project
OUT=/work/out
BUILD=/work/lean/.lake/build/lib/lean
now() { date +%s; }
BIN=$(cd "$VOLPROJ" && lake env printenv LEAN_SYSROOT)/bin
cmd="cd $VOLPROJ && LEAN_PATH=$BUILD lake env $BIN/leanexport SignLoss.$MOD -- $NAMES"
t=$(now)
( cd "$VOLPROJ" && LEAN_PATH="$BUILD" timeout "$LIMIT" lake env "$BIN/leanexport" "SignLoss.$MOD" -- $NAMES ) > "$OUT/$MOD.ndjson" 2> "$OUT/export.err"
rc=$?
secs=$(( $(now) - t ))
sha=$(sha256sum "$OUT/$MOD.ndjson" | cut -d' ' -f1); size=$(wc -c < "$OUT/$MOD.ndjson" | tr -d ' ')
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$MOD" "$MOD/$MOD.ndjson" "$rc" "$secs" "$sha" "$size" "$NAMES" "$cmd" > "$OUT/row.tsv"
echo "export $MOD: exit $rc, ${secs}s, $size bytes"
exit 0
