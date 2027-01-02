#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U1): STAGE TWO, trusted side. Runs INSIDE its own container, started only after the claim container
# has exited. It mounts the volume, trusted/ (read-only) and ONE writable directory, /work/out. It has never seen SignLoss.*
# or any claim code. Compiles trusted/Statements.lean and exports the stmt_ axioms with lean4export (read from the compiled
# .olean). Writes /work/out/trusted.ndjson and the one-line record /work/out/row.tsv (label, file relative to the export root,
# exit code, seconds, SHA-256, bytes, names, command).
set -u
LIMIT=${SIGNLOSS_TIMEOUT:-900}
VOLPROJ=/cache/project
OUT=/work/out
now() { date +%s; }
BIN=$(cd "$VOLPROJ" && lake env printenv LEAN_SYSROOT)/bin
mkdir -p "$OUT/build"
names="$NAMES"
stmts=""; for n in $names; do stmts="$stmts stmt_$n"; done
row() { printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" "$5" "$6" "$names" "$7" > "$OUT/row.tsv"; }

( cd "$VOLPROJ" && timeout "$LIMIT" lake env lean --root=/work/lean/trusted -o "$OUT/build/Statements.olean" /work/lean/trusted/Statements.lean ) > "$OUT/compile.txt" 2>&1
crc=$?
echo "trusted module: exit $crc"
if [ "$crc" -ne 0 ]; then
  : > "$OUT/trusted.ndjson"
  row trusted trusted/trusted.ndjson "$crc" 0 - 0 "compile of trusted/Statements.lean failed"
  exit 0
fi
cmd="cd $VOLPROJ && LEAN_PATH=$OUT/build lake env $BIN/leanexport Statements -- $stmts"
t=$(now)
( cd "$VOLPROJ" && LEAN_PATH="$OUT/build" timeout "$LIMIT" lake env "$BIN/leanexport" Statements -- $stmts ) > "$OUT/trusted.ndjson" 2> "$OUT/export.err"
rc=$?
secs=$(( $(now) - t ))
sha=$(sha256sum "$OUT/trusted.ndjson" | cut -d' ' -f1); size=$(wc -c < "$OUT/trusted.ndjson" | tr -d ' ')
row trusted trusted/trusted.ndjson "$rc" "$secs" "$sha" "$size" "$cmd"
echo "export trusted: exit $rc, ${secs}s, $size bytes"
exit 0
