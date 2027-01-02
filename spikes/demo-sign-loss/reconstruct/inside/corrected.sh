#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U10): runs INSIDE the container (started by corrected.py), POSIX sh. /work/reconstruct is read-only;
# /work/out is the one writable mount (a fresh scratch directory, never a trusted directory). Usage: corrected.sh compile|axioms STAGE
# (STAGE is /work/out). The host wrote the inputs into the scratch directory before the container started.
#   compile: process 1 (route (a)): compiles STAGE/SignLoss/Claims.lean (a host copy of the live claim file) to a module, then
#            STAGE/Corrected.lean (generated, no record text) against it. Writes claims.jsonl, claims.rc, lean1.jsonl, lean1.rc and
#            versions.txt. Corrected.lean is compiled only if Claims.lean compiled (exit 0).
#   axioms:  process 2 (a NEW container): `lake env lean --json` on STAGE/Axioms.lean (generated, no record text), which imports the
#            compiled Corrected module found through LEAN_PATH=STAGE/build and prints each theorem's axioms. Writes lean2.jsonl, lean2.rc.
# Never builds or fetches anything; never touches the volume except to read it.
set -u
MODE=${1:-}
STAGE=${2:-}
VOLPROJ=/cache/project
LIMIT=${CORRECTED_TIMEOUT:-900}
cd "$VOLPROJ" || exit 1
case "$MODE" in
  compile)
    MREV=$(git -c safe.directory='*' -C "$VOLPROJ/.lake/packages/mathlib" rev-parse HEAD 2>/dev/null || true)
    { echo "lean: $(lean --version)"; echo "mathlib: ${MREV:-unknown}"; } > "$STAGE/versions.txt"
    mkdir -p "$STAGE/build/SignLoss"
    timeout "$LIMIT" lake env lean --json --root="$STAGE" -o "$STAGE/build/SignLoss/Claims.olean" "$STAGE/SignLoss/Claims.lean" > "$STAGE/claims.jsonl" 2> "$STAGE/claims.stderr"
    CRC=$?
    echo "$CRC" > "$STAGE/claims.rc"
    if [ "$CRC" -eq 0 ]; then
      export LEAN_PATH="$STAGE/build"
      timeout "$LIMIT" lake env lean --json --root="$STAGE" -o "$STAGE/build/Corrected.olean" "$STAGE/Corrected.lean" > "$STAGE/lean1.jsonl" 2> "$STAGE/lean1.stderr"
      echo $? > "$STAGE/lean1.rc"
    fi
    ;;
  axioms)
    export LEAN_PATH="$STAGE/build"
    timeout "$LIMIT" lake env lean --json "$STAGE/Axioms.lean" > "$STAGE/lean2.jsonl" 2> "$STAGE/lean2.stderr"
    echo $? > "$STAGE/lean2.rc"
    ;;
  *)
    echo "usage: corrected.sh compile|axioms STAGE" >&2
    exit 2
    ;;
esac
exit 0
