#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U1): `run.sh lean` (R2). Checks the demo declarations with `lake env lean` in the image
# (route a: the claim's own process, to which the P2 hole applies) and writes lean/captures/. Exits 0 only if all four
# declarations are accepted and the captures were made. Never builds or fetches Mathlib: the container has no network and
# the volume is read-only.
#   0. host: writes trusted/Statements.lean from recipe section 3 (inside/statements.sh)
#   1. container "lean" (inside/check.sh), the only one in which claim code runs: claim files, statement gate, axiom
#      allowlist, captures. It can write only .lake/ and captures/; .exports/ is hidden from it.
#   -  host: asserts that container has exited (so nothing it started is alive), then creates .exports/ afresh
#   2. containers started afterwards, each with one writable directory of its own under .exports/:
#        trusted: compile trusted/Statements.lean and export it (never saw any claim code), hash recorded
#        Claims, Refutation: one container each, exporting the compiled claim module (.lake/build mounted read-only)
#   3. host: lean/compare/compare.py (through uv) re-hashes every export against its recorded SHA-256, then compares each
#      declaration's exported type with the trusted statement
#   4. container "lean-assemble" (inside/assemble.sh): results.json and the exit code
set -u
. "$(dirname "$0")/lib.sh"
. "$LEAN_DIR/inside/statements.sh"
. "$LEAN_DIR/inside/common.sh"   # (only for CAVEAT and shared definitions; nothing here reads the container paths it sets)
mkdir -p "$LEAN_DIR/trusted" "$LEAN_DIR/captures" "$LEAN_DIR/.lake/gen"
gen_trusted "$LEAN_DIR/trusted/Statements.lean"
wait_for_load || exit 1
in_container lean check.sh || exit 1
assert_exited lean || exit 1

G=$LEAN_DIR/.lake/gen       # stage one's state: claim-influenced, only READ here
X=$LEAN_DIR/.exports
HG=$LEAN_DIR/.hostgen       # what this script writes: a directory created afresh now, which stage one never had to write to
# The claim container could have left symlinks. The host writes only into paths below; refuse to follow a link in any of them.
for p in "$LEAN_DIR/.lake" "$G" "$LEAN_DIR/.lake/build" "$LEAN_DIR/captures" "$LEAN_DIR/trusted"; do
  if [ -L "$p" ]; then echo "lean: $p is a symlink after the claim container ran: refusing to write through it" >&2; exit 1; fi
done
rm -f "$LEAN_DIR/captures/structural.json"
rm -rf "$HG" "$X"; mkdir -p "$HG" "$X/trusted"; : > "$HG/exports.tsv"

# the needed lists come from stage one (claim-influenced): keep only known declaration names, so nothing else is passed on
needed_of() { # needed_of MODULE: the declarations of MODULE named in stage one's list, as a clean space-separated string
  got=$(tr -cd 'A-Za-z0-9_ \n.' < "$G/$1.needed" 2>/dev/null); out=""
  for n in $(names_of "$1"); do case " $(echo $got) " in *" $n "*) out="$out $n" ;; esac; done
  echo $out
}
any=""
for mod in Claims Refutation; do [ -n "$(needed_of "$mod")" ] && any="$any $mod"; done
if [ -n "$any" ]; then
  wait_for_load || exit 1
  export_container export-trusted export-trusted.sh "$X/trusted" \
    -v "$LEAN_DIR/trusted:/work/lean/trusted:ro" -e NAMES="$(echo $ALL_NAMES)" || echo "lean: the trusted export container failed" >&2
  cat "$X/trusted/row.tsv" >> "$HG/exports.tsv" 2>/dev/null
  for mod in $any; do
    mkdir -p "$X/$mod"
    export_container "export-$mod" export-claim.sh "$X/$mod" \
      -v "$LEAN_DIR/.lake/build:/work/lean/.lake/build:ro" -e MOD="$mod" -e NAMES="$(needed_of "$mod")" \
      || echo "lean: the $mod export container failed" >&2
    cat "$X/$mod/row.tsv" >> "$HG/exports.tsv" 2>/dev/null
  done
  if [ -s "$HG/exports.tsv" ]; then
    UV_PYTHON_PREFERENCE=only-managed uv run --project "$SPIKE_DIR" python -I "$LEAN_DIR/compare/compare.py" \
      "$HG/exports.tsv" "$X" "lean/.exports" "$HG/structural.tsv" "$LEAN_DIR/captures/structural.json" \
      || echo "lean: the comparer failed; structural checks are no result" >&2
  fi
fi
in_container lean-assemble assemble.sh
