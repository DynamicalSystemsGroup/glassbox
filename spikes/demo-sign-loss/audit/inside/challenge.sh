#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U7, route (c) trial): compiles the CHALLENGE (stage/Challenge.lean: `theorem magnitude : <recipe statement> :=
# sorry`, the trusted statement with its proof left as a hole) and exports it. It mounts the volume, the staged file (read-only at
# /work/stage) and one writable directory, /work/out. It has never seen the artefact's Lean code. Writes challenge.ndjson and row.tsv.
set -u
LIMIT=${AUDIT_EXPORT_TIMEOUT:-900}
VOLPROJ=/cache/project
OUT=/work/out
BIN=$(cd "$VOLPROJ" && lake env printenv LEAN_SYSROOT)/bin
B=/tmp/build-challenge
mkdir -p "$B"
( cd "$VOLPROJ" && timeout "$LIMIT" lake env lean --root=/work/stage -o "$B/Challenge.olean" /work/stage/Challenge.lean ) > "$OUT/compile.txt" 2>&1
crc=$?
echo "challenge: compile exit $crc"
row() { printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' challenge challenge.ndjson "$1" "$2" "$3" "$4" magnitude "$5" > "$OUT/row.tsv"; }
if [ "$crc" -ne 0 ]; then : > "$OUT/challenge.ndjson"; row "$crc" 0 - 0 "compile of Challenge.lean failed"; exit 0; fi
cmd="cd $VOLPROJ && LEAN_PATH=$B lake env $BIN/leanexport Challenge -- magnitude"
t=$(date +%s)
( cd "$VOLPROJ" && LEAN_PATH="$B" timeout "$LIMIT" lake env "$BIN/leanexport" Challenge -- magnitude ) > "$OUT/challenge.ndjson" 2> "$OUT/export.err"
rc=$?
row "$rc" "$(( $(date +%s) - t ))" "$(sha256sum "$OUT/challenge.ndjson" | cut -d' ' -f1)" "$(wc -c < "$OUT/challenge.ndjson" | tr -d ' ')" "$cmd"
echo "export challenge: exit $rc"
exit 0
