#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U1): runs INSIDE the container (stage two of steps/lean.sh, after check.sh and the host-side
# comparer). Combines the per-declaration data of check.sh with .hostgen/structural.tsv (written by the host) into captures/results.json and
# exits 0 only if all four declarations are accepted and every capture was made.
#
# A declaration is "accepted" only if ALL hold: (1) the structural check says "equal" (the type of the declaration equals,
# as a canonical tree rebuilt from .olean exports, the value of the trusted module's stmt_<name>); (2) the step-written
# `example : <statement> := <name>` check passes; (3) Lean's own axiom collection (JSON) is within
# {propext, Classical.choice, Quot.sound}. Caveat (P2): see common.sh CAVEAT.
set -u
. /work/lean/inside/common.sh
. /work/lean/inside/statements.sh
NORESULT="could not run or no result"

HG=$LEANDIR/.hostgen   # written by the host after the claim container exited (exports.tsv, structural.tsv)
LEANV=$(cat "$GEN/leanv"); MREV=$(cat "$GEN/mrev")
CLASS1=$(cat "$GEN/Claims.class"); CLASS2=$(cat "$GEN/Refutation.class")
CAPTURES=$(cat "$GEN/captures.json"); CAPFAIL=$(cat "$GEN/capfail"); CAPRAN=$(cat "$GEN/capran")

# struct_of NAME: the structural_check value from the comparer's tab-separated output
struct_of() {
  s=""
  [ -f "$HG/structural.tsv" ] && s=$(awk -F'\t' -v n="$1" '$1 == n { print $2 }' "$HG/structural.tsv")
  case "$s" in equal|different) echo "$s" ;; *) echo "no result" ;; esac
}

# exports array: label, command, exit code, seconds, sha256, bytes (the files themselves stay in .lake/exports)
EXPORTS=""
if [ -f "$HG/exports.tsv" ]; then
  while IFS="$(printf '\t')" read -r label file rc secs sha size names cmd; do
    [ -n "$label" ] || continue
    rec="{\"label\": $(json_str "$label"), \"command\": $(json_str "$cmd"), \"exit_code\": $rc, \"seconds\": $secs, \"sha256\": $(json_str "$sha"), \"bytes\": $size, \"file\": $(json_str "lean/.exports/$file")}"
    if [ -z "$EXPORTS" ]; then EXPORTS=$rec; else EXPORTS="$EXPORTS, $rec"; fi
  done < "$HG/exports.tsv"
fi

ALLOK=1
{
  printf '{\n'
  printf '  "unit": "S0/WP23-U1",\n'
  printf '  "lean_version": %s,\n' "$(json_str "$LEANV")"
  printf '  "mathlib_rev": %s,\n' "$(json_str "$MREV")"
  printf '  "declarations": [\n'
  first=1
  for mod in Claims Refutation; do
    for n in $(names_of "$mod"); do
      r=$(cat "$GEN/$n.result")
      sc=$(struct_of "$n")
      if [ "$r" = accepted ]; then
        case "$sc" in
          equal) ;;
          different) r="rejected (structural statement mismatch)" ;;
          *) r="$NORESULT" ;;
        esac
      fi
      printf '%s\n' "$r" > "$GEN/$n.final"
      [ "$r" = accepted ] || ALLOK=0
      [ $first -eq 1 ] || printf ',\n'
      first=0
      axs=$(cat "$GEN/$n.axs"); [ "$axs" = __none ] && axs=""
      axjson=""
      for a in $axs; do if [ -z "$axjson" ]; then axjson=$(json_str "$a"); else axjson="$axjson, $(json_str "$a")"; fi; done
      st=$(cat "$GEN/$n.stmt"); case "$st" in mismatch|matched) ;; *) st="no result" ;; esac
      printf '    {"name": %s, "file": %s, "route": "a", "result": %s, "statement_check": %s, "structural_check": %s, "axioms": [%s], "exit_code": %s, "command": %s, "seconds": %s}' \
        "$(json_str "$n")" "$(json_str "SignLoss/$mod.lean")" "$(json_str "$r")" "$(json_str "$st")" "$(json_str "$sc")" "$axjson" \
        "$(cat "$GEN/$mod.rc")" "$(json_str "$(cat "$GEN/$mod.cmd")")" "$(cat "$GEN/$mod.secs")"
    done
  done
  printf '\n  ],\n'
  printf '  "file_outcome": %s,\n' "$(json_str "$(result_word "$CLASS1")")"
  printf '  "files": [{"file": "SignLoss/Claims.lean", "outcome": %s}, {"file": "SignLoss/Refutation.lean", "outcome": %s}],\n' \
    "$(json_str "$(result_word "$CLASS1")")" "$(json_str "$(result_word "$CLASS2")")"
  if [ "$(cat "$GEN/unrestricted_false.final")" = accepted ]; then
    printf '  "claims": [{"claim": "unrestricted cancellation", "status": "refuted (negation checked)", "route": "a", "evidence": "unrestricted_false", "caveat": %s}],\n' "$(json_str "$CAVEAT")"
  else
    printf '  "claims": [{"claim": "unrestricted cancellation", "status": "not established (unrestricted_false was not accepted)", "route": "a", "evidence": "unrestricted_false", "caveat": %s}],\n' "$(json_str "$CAVEAT")"
  fi
  printf '  "caveat": %s,\n' "$(json_str "$CAVEAT")"
  printf '  "exports": [%s],\n' "$EXPORTS"
  printf '  "captures": [%s]\n' "$CAPTURES"
  printf '}\n'
} > "$CAP/results.json"

if [ "$ALLOK" -ne 1 ]; then echo "check: not every declaration was accepted (Claims: $CLASS1, Refutation: $CLASS2)" >&2; exit 1; fi
if [ "$CAPRAN" -ne 1 ] || [ "$CAPFAIL" -ne 0 ]; then echo "check: a capture failed or did not run" >&2; exit 1; fi
echo "check: all four declarations accepted; captures written"
exit 0
