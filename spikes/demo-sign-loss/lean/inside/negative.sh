#!/bin/sh
# THROWAWAY SPIKE (S0/WP23-U1): runs INSIDE the container (started by steps/lean-negative.sh). The SECONDARY display of R3:
# Lean's verdict on one attempted proof of unrestricted cancellation. It is not the refutation (that is
# `unrestricted_false`, checked by check.sh). The step writes the file it checks from a fixed template:
#
#   import Mathlib.Analysis.Real.Sqrt
#   <blank>
#   theorem unrestricted (x : ℝ) : Real.sqrt (x ^ 2) = x := <PROOF from negative/proof.txt>
#
# Input check (only a convenience; the guarantee is the position check): proof text with a blank or non-indented second line,
# or with `#` or one of these words (example theorem lemma def set_option open elab macro syntax run_cmd sorry sorryAx admit axiom
# instance namespace section end variable universe attribute local noncomputable mutual), is refused as "no result (malformed
# input)". Nothing else is refused by this check: an evasion is caught by the position check below, not by this list.
# Position check: the outcome is `rejected` only if Lean exits non-zero with at least one error and every error message
# (from `lean --json`) is positioned inside the range Lean reports for `unrestricted`. Any other error makes it
# "no result (<cause>)". A clean exit is "unexpected acceptance". Exit 0 only for `rejected`.
set -u
. /work/lean/inside/common.sh

mkdir -p "$CAP" "$GEN"
rm -f "$CAP/negative.json" "$CAP/negative-error.txt" "$CAP/negative-generated.lean" "$GEN"/neg*
LEANV=$(lean --version)
MREV=$(git -c safe.directory='*' -C "$VOLPROJ/.lake/packages/mathlib" rev-parse HEAD 2>/dev/null || echo unknown)
CMD="cd $VOLPROJ && lake env lean --json $GEN/Unrestricted.lean"
MEANING="Lean rejects an attempted proof of cancellation; this is not a refutation"

# record RESULT RC SECS COMMAND
record() {
  {
    printf '{\n'
    printf '  "unit": "S0/WP23-U1",\n'
    printf '  "kind": "attempt",\n'
    printf '  "meaning": %s,\n' "$(json_str "$MEANING")"
    printf '  "name": "unrestricted",\n'
    printf '  "statement": "forall x : Real, Real.sqrt (x ^ 2) = x",\n'
    printf '  "route": "a",\n'
    printf '  "caveat": %s,\n' "$(json_str "$CAVEAT")"
    printf '  "result": %s,\n' "$(json_str "$1")"
    printf '  "exit_code": %s,\n' "$2"
    printf '  "command": %s,\n' "$(json_str "$4")"
    printf '  "seconds": %s,\n' "$3"
    printf '  "lean_version": %s,\n' "$(json_str "$LEANV")"
    printf '  "mathlib_rev": %s,\n' "$(json_str "$MREV")"
    printf '  "error_file": "captures/negative-error.txt"\n'
    printf '}\n'
  } > "$CAP/negative.json"
  echo "outcome: $1"
}
refuse() { # refuse WHY: no Lean process is started
  printf '# not run: input refused (%s)\n' "$1" > "$CAP/negative-error.txt"
  record "no result (malformed input: $1)" null 0 "(not run)"
  exit 1
}

# ---- the input
PF=$LEANDIR/negative/proof.txt
[ -f "$PF" ] || refuse "negative/proof.txt missing"
PROOF=$(cat "$PF")
[ -n "$PROOF" ] || refuse "empty proof text"
printf '%s\n' "$PROOF" | awk 'NR > 1 && $0 !~ /^[ \t]/ { bad = 1 } END { exit bad }' || refuse "a line after the first is not indented"
case "$PROOF" in *'#'*) refuse "contains #" ;; esac
if printf '%s\n' "$PROOF" | grep -Eq '(^|[^A-Za-z0-9_.])(example|theorem|lemma|def|set_option|open|elab|macro|syntax|run_cmd|sorry|sorryAx|admit|axiom|instance|namespace|section|end|variable|universe|attribute|local|noncomputable|mutual)($|[^A-Za-z0-9_])'; then
  refuse "contains a command word or sorry"
fi
IMPORT="import Mathlib.Analysis.Real.Sqrt"
# test hook: negative/import.txt replaces the import line (used only to plant a missing module)
if [ -f "$LEANDIR/negative/import.txt" ]; then
  IMPORT=$(cat "$LEANDIR/negative/import.txt")
  # exactly one line, matched over the whole string (grep alone would match line by line and let a second line through)
  [ "$(printf "%s" "$IMPORT" | wc -l)" -eq 0 ] || refuse "import.txt has more than one line"
  printf "%s\n" "$IMPORT" | grep -Eq "^import [A-Za-z0-9_.]+\$" || refuse "import.txt is not one import line"
fi

# ---- the file Lean checks: the template, then the read-only range query (appended after the theorem command)
{
  printf '%s\n\n' "$IMPORT"
  printf 'theorem unrestricted (x : ℝ) : Real.sqrt (x ^ 2) = x := %s\n' "$PROOF"
  range_query unrestricted
} > "$GEN/Unrestricted.lean"
cp "$GEN/Unrestricted.lean" "$CAP/negative-generated.lean"

t0=$(now)
( cd "$VOLPROJ" && timeout "$LIMIT" lake env lean --json "$GEN/Unrestricted.lean" ) > "$GEN/neg.jsonl" 2>&1
RC=$?
SECS=$(( $(now) - t0 ))
CLASS=$(classify "$RC" "$GEN/neg.jsonl")
{ printf '# command: %s\n# exit code: %s\n# Lean'"'"'s own messages, one JSON object per line\n' "$CMD" "$RC"; cat "$GEN/neg.jsonl"; } > "$CAP/negative-error.txt"

case "$CLASS" in
  accepted) record "unexpected acceptance (the file checked; investigate)" "$RC" "$SECS" "$CMD"; exit 1 ;;
  timeout|crash) record "$(result_word "$CLASS")" "$RC" "$SECS" "$CMD"; exit 1 ;;
esac

# rejected by Lean: is every error inside the claim?
ranges_from "$GEN/neg.jsonl" unrestricted > "$GEN/neg.ranges"
jerrors "$GEN/neg.jsonl" > "$GEN/neg.errs"
attribute "$GEN/neg.ranges" "$GEN/neg.errs" > "$GEN/neg.verdicts"
ST=$(sed -n 's/^unrestricted //p' "$GEN/neg.verdicts")
OUT=$(sed -n 's/^__outside //p' "$GEN/neg.verdicts")
START=$(awk '{ print $2, $3 }' "$GEN/neg.ranges")
if [ "$OUT" != 0 ]; then record "no result (error outside the claim: import or environment)" "$RC" "$SECS" "$CMD"; exit 1; fi
if [ "$ST" = norange ]; then record "no result (no declaration range reported for the claim)" "$RC" "$SECS" "$CMD"; exit 1; fi
if [ "$START" != "3 0" ]; then record "no result (the claim is not where the template puts it)" "$RC" "$SECS" "$CMD"; exit 1; fi
if [ "$ST" != rejected ]; then record "no result (no error inside the claim)" "$RC" "$SECS" "$CMD"; exit 1; fi
record rejected "$RC" "$SECS" "$CMD"
exit 0
