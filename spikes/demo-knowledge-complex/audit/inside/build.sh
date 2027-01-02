#!/bin/sh
# THROWAWAY SPIKE (S0/WP25-U5): STAGE ONE of route (b), POSIX sh, inside a container. The ONLY container that runs the claim file's
# code. lean/ is read-only at /work/lean, the Mathlib volume read-only at /cache, the one writable mount is /out (this container's
# own scratch). Compiles the modules in order into /out/build; the host reads none of it (the export container mounts it read-only).
set -u
LIMIT=${KC_LEAN_TIMEOUT:-600}
B=/out/build
mkdir -p "$B/KC/Data"
: > /out/build.tsv
for m in KC/Cx KC/Basic KC/Data/Clean KC/Data/OpenTriangle KC/Data/Degenerate KC/Claims; do
  t=$(date +%s)
  ( cd /cache/project && LEAN_PATH="$B" timeout "$LIMIT" lake env lean --root=/work/lean -o "$B/$m.olean" "/work/lean/$m.lean" ) > "/out/$(echo "$m" | tr / .).txt" 2>&1
  rc=$?
  printf '%s\t%s\t%s\n' "$m" "$rc" "$(( $(date +%s) - t ))" >> /out/build.tsv
  [ "$rc" -eq 0 ] || exit 0
done
exit 0
