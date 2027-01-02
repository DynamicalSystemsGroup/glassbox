#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U7): STAGE ONE, the only container in which the artefact's own Lean code runs. Compiles the staged sources
# (read-only at /work/stage) into /work/build (the one writable mount): SignLoss.Claims, SignLoss.Refutation, Roundtrip (U3's generated
# file) and Audit (an import-only module the step generated, so one export can name every declaration). Builds nothing else and
# never touches the volume except to read it. Exit status: 0 only if every module compiled.
set -u
LIMIT=${AUDIT_BUILD_TIMEOUT:-900}
VOLPROJ=/cache/project
B=/work/build
mkdir -p "$B/SignLoss" "$B/logs"
for m in SignLoss/Claims SignLoss/Refutation Roundtrip Audit; do
  t=$(date +%s)
  ( cd "$VOLPROJ" && LEAN_PATH="$B" timeout "$LIMIT" lake env lean --root=/work/stage -o "$B/$m.olean" "/work/stage/$m.lean" ) > "$B/logs/$(echo "$m" | tr / _).txt" 2>&1
  rc=$?
  echo "build $m: exit $rc, $(( $(date +%s) - t ))s"
  [ "$rc" -eq 0 ] || exit 1
done
exit 0
