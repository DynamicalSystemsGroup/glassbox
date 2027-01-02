#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U2): runs INSIDE the container (started by steps/reflect.sh), POSIX sh. Compiles Reflect and Fixtures
# with `lake env lean -o` (the same route-(a) invocation as U1: run in the volume's Lake project, which holds the built Mathlib),
# then elaborates Run.lean, which writes the records to .build/out/. The Mathlib revision is read from the volume's checkout and
# handed to the reflector in an environment variable; it is never typed into a record.
set -u
VOLPROJ=/cache/project
SRC=/work/reflect/lean
BUILD=/work/reflect/.build
LIMIT=${SIGNLOSS_TIMEOUT:-900}

MREV=$(git -c safe.directory='*' -C "$VOLPROJ/.lake/packages/mathlib" rev-parse HEAD 2>/dev/null || true)
if [ -z "$MREV" ]; then echo "reflect: cannot read the Mathlib revision from the volume" >&2; exit 1; fi
echo "lean: $(lean --version)"
echo "mathlib (volume): $MREV"

# The records are staged in a directory this container creates (.build/out); the host step copies them to reflect/out/. (A
# host directory removed and re-made just before `docker run` can look stale through the file share and refuse writes.)
find "$BUILD" -mindepth 1 -delete; mkdir -p "$BUILD/SignLoss" "$BUILD/out"
# Reflect, Fixtures and SignLoss.Claims are found through LEAN_PATH (Lake appends the Mathlib paths to it). SignLoss.Claims is
# compiled here from the other unit's source (mounted read-only), so this step does not depend on that unit's build output.
export LEAN_PATH="$BUILD"
export GLASSBOX_MATHLIB_REV="$MREV"
export GLASSBOX_PACKAGES_DIR="$VOLPROJ/.lake/packages"
export GLASSBOX_REFLECT_OUT="$BUILD/out"

lean_file() { # lean_file ROOT MODULE_FILE [EXTRA ARGS]
  root=$1; f=$2; shift 2
  ( cd "$VOLPROJ" && timeout "$LIMIT" lake env lean --root="$root" "$@" "$root/$f" )
}

lean_file /work/lean SignLoss/Claims.lean -o "$BUILD/SignLoss/Claims.olean" || { echo "reflect: SignLoss/Claims.lean failed" >&2; exit 1; }
lean_file "$SRC" Reflect.lean -o "$BUILD/Reflect.olean" || { echo "reflect: Reflect.lean failed" >&2; exit 1; }
lean_file "$SRC" Fixtures.lean -o "$BUILD/Fixtures.olean" || { echo "reflect: Fixtures.lean failed" >&2; exit 1; }
lean_file "$SRC" PoisonFixtures.lean -o "$BUILD/PoisonFixtures.olean" || { echo "reflect: PoisonFixtures.lean failed" >&2; exit 1; }
lean_file "$SRC" MathlibEvil.lean -o "$BUILD/MathlibEvil.olean" || { echo "reflect: MathlibEvil.lean failed" >&2; exit 1; }
# Run.lean is elaborated, not compiled: it writes the records as a side effect of the commands

# each Run file is its own process: the primary one loads no claim file (RunPrimary imports only the reflector)
for r in RunPrimary RunClaim RunFixtures RunPoison RunEvil; do
  lean_file "$SRC" "$r.lean" || { echo "reflect: $r.lean failed" >&2; exit 1; }
done

n=0
if [ ! -s "$BUILD/out/reflection.modules.txt" ]; then echo "reflect: out/reflection.modules.txt was not written" >&2; exit 1; fi
for f in reflection magnitude cancellation unsupported-sqrt-shift unsupported-exp unsupported-exists unsupported-nat unsupported-bad-mul unsupported-bad-pow-sqrt unsupported-bad-abs unsupported-bad-le unsupported-shadow unsupported-subscript unsupported-poison-t1 unsupported-poison-t2 unsupported-poison-t3 unsupported-poison-t5 unsupported-poison-loc1 origin-mathlib-evil; do
  if [ -s "$BUILD/out/$f.json" ]; then n=$((n + 1)); else echo "reflect: out/$f.json was not written" >&2; fi
done
if [ "$n" -ne 19 ]; then exit 1; fi
echo "reflect: 19 records staged in .build/out/"
exit 0
