#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U7): a REFERENCE export container, POSIX sh. One label per container. It mounts the volume (read-only), the scripts
# (read-only), its own empty output directory /work/out, and, only when SRCDIR is set, one stage directory of read-only inputs:
#   trusted  (statements container)  SRCDIR holds Statements.lean ALONE; compiled here and exported: the type of each axiom stmt_<name>
#   mathlib  (mathlibref container)  no SRCDIR; MODULE is a module of the pinned Mathlib and is exported as it is
#   source   (source container)      SRCDIR holds Roundtrip.lean ALONE; recompiled here and exported. Runs the artefact's code: not trusted
# Environment: LABEL, MODULE, NAMES, SRCDIR (optional). Writes /work/out/<LABEL>.ndjson and row.tsv (label, file relative to the export
# root, exit code, seconds, SHA-256, bytes, names, command). The hash is recorded here, in the container that made the export.
set -u
LIMIT=${AUDIT_EXPORT_TIMEOUT:-900}
VOLPROJ=/cache/project
OUT=/work/out
BIN=$(cd "$VOLPROJ" && lake env printenv LEAN_SYSROOT)/bin
B=/tmp/build-ref
mkdir -p "$B"
row() { printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$LABEL" "$LABEL/$LABEL.ndjson" "$1" "$2" "$3" "$4" "$NAMES" "$5" > "$OUT/row.tsv"; }
if [ -n "${SRCDIR:-}" ]; then
  ( cd "$VOLPROJ" && timeout "$LIMIT" lake env lean --root="$SRCDIR" -o "$B/$MODULE.olean" "$SRCDIR/$MODULE.lean" ) > "$OUT/compile.txt" 2>&1
  crc=$?
  echo "$LABEL: compile exit $crc"
  if [ "$crc" -ne 0 ]; then : > "$OUT/$LABEL.ndjson"; row "$crc" 0 - 0 "compile of $MODULE.lean failed"; exit 0; fi
fi
cmd="cd $VOLPROJ && LEAN_PATH=$B lake env $BIN/leanexport $MODULE -- $NAMES"
t=$(date +%s)
( cd "$VOLPROJ" && LEAN_PATH="$B" timeout "$LIMIT" lake env "$BIN/leanexport" "$MODULE" -- $NAMES ) > "$OUT/$LABEL.ndjson" 2> "$OUT/export.err"
rc=$?
secs=$(( $(date +%s) - t ))
row "$rc" "$secs" "$(sha256sum "$OUT/$LABEL.ndjson" | cut -d' ' -f1)" "$(wc -c < "$OUT/$LABEL.ndjson" | tr -d ' ')" "$cmd"
echo "export $LABEL: exit $rc, ${secs}s"
exit 0
