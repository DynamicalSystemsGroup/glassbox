#!/bin/sh
# THROWAWAY SPIKE (S0/WP25-U5): the TRUSTED REFERENCE export, POSIX sh. Runs no claim code and never sees KC/Claims.lean: it compiles
# the definitions and data modules from /work/lean (read-only) and the harness-written /in/KCStmts.lean (read-only), which adds one
# definition `stmt_<n> : Prop := <statement>` per claim, the value being the Expr the harness built (mkConst/mkApp,
# lean/steps/statements.sh), then exports those definitions (no axiom is added). Build output goes to /tmp (tmpfs); the one writable mount is /out. Environment: NAMES.
set -u
LIMIT=${KC_EXPORT_TIMEOUT:-900}
BIN=$(cd /cache/project && lake env printenv LEAN_SYSROOT)/bin
B=/tmp/build-stmts
mkdir -p "$B/KC/Data"
: > /out/build.tsv
for m in KC/Cx KC/Basic KC/Data/Clean KC/Data/OpenTriangle KC/Data/Degenerate; do
  ( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env lean --root=/work/lean -o "$B/$m.olean" "/work/lean/$m.lean" ) > "/out/$(echo "$m" | tr / .).txt" 2>&1
  rc=$?; printf '%s\t%s\n' "$m" "$rc" >> /out/build.tsv
  [ "$rc" -eq 0 ] || exit 0
done
( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env lean --root=/in -o "$B/KCStmts.olean" /in/KCStmts.lean ) > /out/KCStmts.txt 2>&1
rc=$?; printf '%s\t%s\n' KCStmts "$rc" >> /out/build.tsv
[ "$rc" -eq 0 ] || exit 0
cmd="cd /cache/project && LEAN_PATH=$B lake env leanexport KCStmts -- $NAMES"
t=$(date +%s)
( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env "$BIN/leanexport" KCStmts -- $NAMES ) > /out/export.ndjson 2> /out/export.err
rc=$?
printf '%s\t%s\t%s\t%s\t%s\n' "$rc" "$(( $(date +%s) - t ))" "$(sha256sum /out/export.ndjson | cut -d' ' -f1)" "$(wc -c < /out/export.ndjson | tr -d ' ')" "$cmd" > /out/row.tsv
exit 0
