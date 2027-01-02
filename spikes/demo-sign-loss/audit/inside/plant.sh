#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U7): runs INSIDE a container (started by test_audit.sh). Compiles each planted module of /work/plants and exports
# it with leanexport into /work/out. /work/plants is read-only; /work/out is the one writable mount. Test fixtures only: nothing here is part
# of an audit. Core plants (no Mathlib import) use plain `lean`; the Mathlib-level plants (PlantM*) use `lake env` from the volume.
set -u
BIN=$(cd /cache/project && lake env printenv LEAN_SYSROOT)/bin
PATH="$BIN:$PATH"; export PATH
mkdir -p /work/out/build
cd /work/plants || exit 1
for m in PlantSame PlantCheat PlantSorry PlantEdit; do
  lean -o "/work/out/build/$m.olean" "$m.lean" > "/work/out/$m.compile.txt" 2>&1
  echo "$m: compile exit $?"
  names=magnitude; [ "$m" = PlantEdit ] && names="magnitude false_earlier"
  LEAN_PATH=/work/out/build "$BIN/leanexport" "$m" -- $names > "/work/out/$m.ndjson" 2> "/work/out/$m.export.err"
  echo "$m: export exit $?"
done
for m in PlantMCheat PlantMSorry; do
  ( cd /cache/project && LEAN_PATH=/work/out/build lake env lean --root=/work/plants -o "/work/out/build/$m.olean" "/work/plants/$m.lean" ) > "/work/out/$m.compile.txt" 2>&1
  echo "$m: compile exit $?"
  ( cd /cache/project && LEAN_PATH=/work/out/build lake env "$BIN/leanexport" "$m" -- magnitude ) > "/work/out/$m.ndjson" 2> "/work/out/$m.export.err"
  echo "$m: export exit $?"
done
exit 0
