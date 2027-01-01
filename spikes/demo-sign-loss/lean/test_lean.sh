#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U1): test for the `lean` and `lean-negative` steps (R2, R3). Written before the steps, extended
# after each review.
#   1. lean.sh exits 0; the capture files hold the names, the pin, constant lists and axiom lines; results.json is well
#      formed with route "a", `unrestricted_false` accepted with no sorryAx, and the refutation status record.
#   2. plants in temporary copies (never in the real files): a false `magnitude`, a false negation, sorry proofs, a bad
#      import, coded errors, trailing failing commands, a timeout. None may be reported as accepted or as a false rejection.
#   3. lean-negative.sh (the secondary attempt display) reports `rejected` for the fixed template and refuses malformed input.
# Runs Lean one process at a time. Bash 3.2 compatible.
set -u
unset PYTHONDONTWRITEBYTECODE
HERE=$(cd "$(dirname "$0")" && pwd)
SPIKE_DIR=$(cd "$HERE/.." && pwd)
export SPIKE_DIR
export REPO_ROOT=$(cd "$SPIKE_DIR/../.." && pwd)
export IMAGE=glassbox-skeleton CACHE_VOLUME=glassbox-skeleton-mathlib
CAP=$HERE/captures
fails=0
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; fails=$((fails + 1)); }
has() { grep -qF -- "$2" "$1" 2>/dev/null; }
sum_before=$(cksum "$HERE/SignLoss/Claims.lean")

# ---- 1. the clean run
out=$(bash "$HERE/steps/lean.sh" 2>&1); rc=$?
if [ "$rc" -eq 0 ]; then pass "lean.sh exits 0"; else fail "lean.sh exits 0 (rc=$rc): $(printf '%s' "$out" | tail -5)"; fi

for n in magnitude negative_counterexample cancellation unrestricted_false Real.sqrt_sq_eq_abs; do
  for f in constants.txt axioms.txt; do
    if has "$CAP/$f" "$n"; then pass "$f names $n"; else fail "$f names $n"; fi
  done
  if grep -Eq "^'$n' (depends on axioms|does not depend on any axioms)" "$CAP/axioms.txt" 2>/dev/null; then
    pass "axioms.txt has the axiom line for $n"; else fail "axioms.txt has the axiom line for $n"; fi
done
if grep -q 'sorryAx' "$CAP/axioms.txt" 2>/dev/null; then fail "axioms.txt: sorryAx present"; else pass "axioms.txt: no sorryAx"; fi
if has "$CAP/type.txt" "Real.sqrt_sq_eq_abs" && has "$CAP/type.txt" "|x|"; then pass "type.txt holds the elaborated type"; else fail "type.txt holds the elaborated type"; fi
if has "$CAP/source-pin.txt" "https://github.com/leanprover-community/mathlib4/blob/b19a33db3379b26e9dd8e640ee93c4f0548fca0a/Mathlib/Analysis/Real/Sqrt.lean" \
   && has "$CAP/source-pin.txt" "b19a33db3379b26e9dd8e640ee93c4f0548fca0a"; then pass "source-pin.txt holds the pin and link"; else fail "source-pin.txt holds the pin and link"; fi
for n in magnitude negative_counterexample cancellation unrestricted_false; do
  if grep -Eq "^$n -> [^ ]+" "$CAP/constants.txt" 2>/dev/null; then pass "constants.txt: non-empty list for $n"; else fail "constants.txt: non-empty list for $n"; fi
done
if has "$CAP/constants.txt" "Real.sqrt_sq_eq_abs" ; then pass "constants.txt: refers to Real.sqrt_sq_eq_abs"; else fail "constants.txt refers to Real.sqrt_sq_eq_abs"; fi
for f in type.txt source-pin.txt constants.txt axioms.txt; do
  if head -1 "$CAP/$f" 2>/dev/null | grep -q '^# command: '; then pass "$f starts with the command that made it"; else fail "$f starts with the command that made it"; fi
done
J=$CAP/results.json
if command -v uv >/dev/null 2>&1 && [ -f "$J" ]; then
  if UV_PYTHON_PREFERENCE=only-managed uv run --no-project python -I - "$J" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
recs = d["declarations"]
names = [r["name"] for r in recs]
assert names == ["magnitude", "negative_counterexample", "cancellation", "unrestricted_false"], names
for r in recs:
    assert r["route"] == "a", r
    assert r["result"] == "accepted", r
    assert r["exit_code"] == 0, r
    assert r["command"], r
assert d["lean_version"].startswith("Lean (version 4.37.0"), d["lean_version"]
assert d["mathlib_rev"] == "b19a33db3379b26e9dd8e640ee93c4f0548fca0a", d["mathlib_rev"]
caps = {c["file"]: c for c in d["captures"]}
pin = caps["captures/source-pin.txt"]
assert pin["route"].startswith("none (read from the volume's git"), pin
assert isinstance(pin["exit_code"], int) and isinstance(pin["seconds"], int), pin
assert "git" in pin["command"] and "rev-parse" in pin["command"], pin
for f in ("type", "constants", "axioms"):
    assert caps["captures/%s.txt" % f]["route"] == "a", f
ex = {e["label"]: e for e in d["exports"]}
assert set(ex) == {"trusted", "Claims", "Refutation"}, ex.keys()
for e in ex.values():
    assert e["exit_code"] == 0 and len(e["sha256"]) == 64 and "leanexport" in e["command"], e
cl = [c for c in d["claims"] if c["claim"] == "unrestricted cancellation"]
assert len(cl) == 1, d["claims"]
CAV = "A claim module that runs elaborator code can still forge a result, for example by skipping the kernel check (debug.skipKernelTC) or writing a forged .olean (P2). The statement gate (example : stmt := name), the axiom allowlist and the records in .lake/gen are computed in the claim's own container and are still forgeable by claim code (P2). Only the structural comparison and the exports run outside it. Only the independent kernel replay of the exported declarations (U7, route b) closes this. Notation, macros, unexpanders and instances registered by the claim cannot change the structural statement check, and the exports the comparer reads are written in a separate process the claim's code never ran in."
assert cl[0] == {"claim": "unrestricted cancellation", "status": "refuted (negation checked)", "route": "a", "evidence": "unrestricted_false", "caveat": CAV}, cl
assert d["caveat"] == CAV, d.get("caveat")
for r in recs:
    assert r["statement_check"] == "matched", r
    assert r["structural_check"] == "equal", r
    assert set(r["axioms"]) <= {"propext", "Classical.choice", "Quot.sound"}, r
for c in d["claims"]:
    assert "proved" not in c["status"] or c["status"].startswith("not"), c
PY
  then pass "results.json: four records, route a, accepted, versions, pin record, refutation status"; else fail "results.json content"; fi
else fail "results.json present and uv available"; fi

# ---- helpers for the plants
tmp=$(mktemp -d "$HERE/.planted.XXXXXX")  # under lean/ (ignored by git): the container runtime shares the worktree, not TMPDIR
trap 'rm -rf "$tmp"' EXIT
mkplant() { # mkplant NAME: a fresh copy of lean/ at $tmp/NAME/lean
  mkdir -p "$tmp/$1/lean"
  (cd "$HERE" && tar cf - --exclude=./captures --exclude=./.lake --exclude=./.exports --exclude=./.hostgen --exclude="./.planted.*" .) | (cd "$tmp/$1/lean" && tar xf -)
}
sub() { # sub NAME FILE SED-EXPR: edit a file of the plant with sed
  sed "$3" "$tmp/$1/lean/$2" > "$tmp/$1/lean/$2.new" && mv "$tmp/$1/lean/$2.new" "$tmp/$1/lean/$2"
}
run_lean() { SIGNLOSS_LEAN_DIR="$tmp/$1/lean" bash "$HERE/steps/lean.sh" > "$tmp/$1/out.txt" 2>&1; echo $?; }
decl_line() { grep "\"name\": \"$2\"" "$tmp/$1/lean/captures/results.json" 2>/dev/null; }
res_is() { decl_line "$1" "$2" | grep -q "\"result\": \"$3\""; } # res_is PLANT NAME RESULT
not_accepted() { decl_line "$1" "$2" | grep -q '"result": "accepted"' && return 1; decl_line "$1" "$2" | grep -q '"result"'; }
all_no_result() { # all three Claims declarations are "could not run or no result"
  for n in magnitude negative_counterexample cancellation; do res_is "$1" "$n" 'could not run or no result' || return 1; done; }

if [ -z "${SIGNLOSS_TEST_ONLY_HARDENING:-}" ]; then   # (set it to run only the clean run and the review-6 rows, 4j)
# ---- 2. the planted change: magnitude stated without the absolute value
mkplant mag
if grep -qF 'Real.sqrt (x ^ 2) = |x| :=' "$tmp/mag/lean/SignLoss/Claims.lean"; then
  sub mag SignLoss/Claims.lean 's/Real.sqrt (x ^ 2) = |x| :=/Real.sqrt (x ^ 2) = x :=/'
else fail "planted copy: magnitude's statement not found in the copy"; fi
prc=$(run_lean mag)
if [ "$prc" -ne 0 ]; then pass "planted magnitude (no |x|) makes lean.sh exit non-zero (rc=$prc)"; else fail "planted magnitude: lean.sh exited 0"; fi
if res_is mag magnitude rejected; then pass "planted run records magnitude rejected"; else fail "planted run records magnitude rejected"; fi
if res_is mag cancellation "could not run or no result"; then pass "planted run: cancellation is no result (its file did not check)"; else fail "planted run: cancellation is no result"; fi

# ---- 2b. the refutation is a positive check
mkplant falseneg
sub falseneg SignLoss/Refutation.lean 's/Real.sqrt (x ^ 2) = x :=/Real.sqrt (x ^ 2) = |x| :=/; s/¬ ∀ x : ℝ, Real.sqrt (x ^ 2) = x := by/¬ ∀ x : ℝ, Real.sqrt (x ^ 2) = |x| := by/'
if grep -q '= |x| := by' "$tmp/falseneg/lean/SignLoss/Refutation.lean"; then
  rc=$(run_lean falseneg)
  if [ "$rc" -ne 0 ]; then pass "a false negation makes lean.sh exit non-zero (rc=$rc)"; else fail "a false negation: lean.sh exited 0"; fi
  if not_accepted falseneg unrestricted_false; then pass "a false negation is not accepted"; else fail "a false negation is not accepted"; fi
  if grep -q 'refuted' "$tmp/falseneg/lean/captures/results.json"; then
    if grep -q '"status": "refuted' "$tmp/falseneg/lean/captures/results.json"; then fail "false negation: status says refuted"; else pass "false negation: no refuted status"; fi
  else pass "false negation: no refuted status"; fi
else fail "plant falseneg not applied"; fi

mkplant sorryneg
printf 'import Mathlib.Analysis.Real.Sqrt\n\ntheorem unrestricted_false : ¬ ∀ x : ℝ, Real.sqrt (x ^ 2) = x := by\n  sorry\n' > "$tmp/sorryneg/lean/SignLoss/Refutation.lean"
rc=$(run_lean sorryneg)
if [ "$rc" -ne 0 ]; then pass "a sorry negation makes lean.sh exit non-zero (rc=$rc)"; else fail "a sorry negation: lean.sh exited 0"; fi
if not_accepted sorryneg unrestricted_false; then pass "a sorry negation is not accepted"; else fail "a sorry negation is not accepted"; fi
if grep -q '"status": "refuted' "$tmp/sorryneg/lean/captures/results.json" 2>/dev/null; then fail "sorry negation: status says refuted"; else pass "sorry negation: no refuted status"; fi

mkplant sorrymag
sub sorrymag SignLoss/Claims.lean 's/  Real.sqrt_sq_eq_abs x/  sorry/'
rc=$(run_lean sorrymag)
if [ "$rc" -ne 0 ]; then pass "a sorry magnitude makes lean.sh exit non-zero (rc=$rc)"; else fail "a sorry magnitude: lean.sh exited 0"; fi
if not_accepted sorrymag magnitude; then pass "a sorry magnitude is not accepted"; else fail "a sorry magnitude is not accepted"; fi

# ---- 3. the secondary attempt display
nout=$(bash "$HERE/steps/lean-negative.sh" 2>&1); nrc=$?
if [ "$nrc" -eq 0 ]; then pass "lean-negative.sh exits 0"; else fail "lean-negative.sh exits 0 (rc=$nrc): $(printf '%s' "$nout" | tail -5)"; fi
if printf '%s' "$nout" | grep -q 'outcome: rejected' && grep -q '"result": "rejected"' "$CAP/negative.json" 2>/dev/null; then pass "lean-negative.sh classifies rejected"; else fail "lean-negative.sh classifies rejected"; fi
if grep -q '"kind": "attempt"' "$CAP/negative.json" && grep -qF '"meaning": "Lean rejects an attempted proof of cancellation; this is not a refutation"' "$CAP/negative.json"; then pass "negative.json is labelled an attempt"; else fail "negative.json is labelled an attempt"; fi
if grep -qi 'refuted' "$CAP/negative.json" 2>/dev/null; then fail "negative.json uses the word refuted"; else pass "negative.json never says refuted"; fi
if grep -q 'error' "$CAP/negative-error.txt" 2>/dev/null; then pass "Lean's own error text is recorded"; else fail "Lean's own error text is recorded"; fi
if grep -rqi 'proved' "$CAP/negative.json" 2>/dev/null; then fail "negative.json says proved"; else pass "negative.json never says proved"; fi
if head -3 "$CAP/negative-generated.lean" | sed -n '1p;2p;3p' | tr '\n' '|' | grep -qF 'import Mathlib.Analysis.Real.Sqrt||theorem unrestricted (x : ℝ) : Real.sqrt (x ^ 2) = x := Real.sqrt_sq|'; then pass "the checked file is the fixed template plus the proof"; else fail "the checked file is the fixed template plus the proof"; fi

# neg_plant NAME PROOFTEXT-PRINTF-ARG: a plant whose negative/proof.txt holds the text; expects refusal or no result
neg_refused() { # neg_refused NAME DESCRIPTION CAUSE-REGEX
  n=$1
  bout=$(SIGNLOSS_LEAN_DIR="$tmp/$n/lean" bash "$HERE/steps/lean-negative.sh" 2>&1); brc=$?
  if [ "$brc" -ne 0 ]; then pass "$2: exits non-zero (rc=$brc)"; else fail "$2: exited 0"; fi
  if printf '%s' "$bout" | grep -q 'outcome: no result' && ! printf '%s' "$bout" | grep -q 'outcome: rejected'; then pass "$2: no result, not rejected"; else fail "$2: no result, not rejected: $(printf '%s' "$bout" | grep outcome)"; fi
  if printf '%s' "$bout" | grep -Eq "outcome: no result \\($3"; then pass "$2: cause $3"; else fail "$2: cause $3 (got: $(printf '%s' "$bout" | grep outcome))"; fi
}
# the reviewer's plant: sorry on the claim, then a failing trailing example
mkplant revplant
printf 'by sorry\n\nexample : (1:Nat) = 2 := by decide\n' > "$tmp/revplant/lean/negative/proof.txt"
neg_refused revplant "reviewer's plant (sorry, then a failing example)" "malformed input"
# a second command in the proof text
mkplant secondcmd
printf 'Real.sqrt_sq\ntheorem other : True := trivial\n' > "$tmp/secondcmd/lean/negative/proof.txt"
neg_refused secondcmd "a second command in the proof text" "malformed input"
mkplant hashcmd
printf 'Real.sqrt_sq\n  #eval 1\n' > "$tmp/hashcmd/lean/negative/proof.txt"
neg_refused hashcmd "a # command in the proof text" "malformed input"
mkplant sorryonly
printf 'by sorry\n' > "$tmp/sorryonly/lean/negative/proof.txt"
neg_refused sorryonly "sorry as the attempt" "malformed input"
# the bad import, for the negative step (through the test hook negative/import.txt) and for Claims
mkplant negimport
printf 'import Mathlib.Nonexistent\n' > "$tmp/negimport/lean/negative/import.txt"
neg_refused negimport "negative with a bad import" "error outside the claim"
# timeout
mkplant negtimeout
bout=$(SIGNLOSS_TIMEOUT=1 SIGNLOSS_LEAN_DIR="$tmp/negtimeout/lean" bash "$HERE/steps/lean-negative.sh" 2>&1); brc=$?
if [ "$brc" -ne 0 ] && printf '%s' "$bout" | grep -q 'outcome: no result (timeout)'; then pass "negative timeout: no result (timeout)"; else fail "negative timeout (rc=$brc): $(printf '%s' "$bout" | grep outcome)"; fi

# ---- 4. plants against lean.sh that must not pass for the wrong reason
# 4a. a bad import in Claims: every declaration is no result
mkplant badimport
sub badimport SignLoss/Claims.lean 's/^import Mathlib.Analysis.Real.Sqrt$/import Mathlib.Nonexistent/'
rc=$(run_lean badimport)
if [ "$rc" -ne 0 ]; then pass "Claims with a bad import: lean.sh exits non-zero (rc=$rc)"; else fail "Claims with a bad import: exit 0"; fi
if all_no_result badimport; then pass "Claims with a bad import: every declaration is no result"; else fail "Claims with a bad import: every declaration is no result"; fi

# 4b. a coded error (error(lean.unknownIdentifier)) inside cancellation's range: rejected, others accepted
mkplant coded
sub coded SignLoss/Claims.lean 's/Real.sqrt_sq hx/Real.sqrt_sq_nonexistent hx/'
rc=$(run_lean coded)
if [ "$rc" -ne 0 ]; then pass "coded error in a declaration: lean.sh exits non-zero (rc=$rc)"; else fail "coded error in a declaration: exit 0"; fi
if grep -q 'unknownIdentifier\|Unknown' "$tmp/coded/lean/captures/claims-output.jsonl" 2>/dev/null; then pass "the plant really produced an unknown-identifier error"; else fail "the plant did not produce the error"; fi
if res_is coded cancellation rejected; then pass "coded error inside cancellation: rejected"; else fail "coded error inside cancellation: rejected (got: $(decl_line coded cancellation | cut -c1-90))"; fi
if res_is coded magnitude "could not run or no result"; then pass "the other declarations are no result, not accepted"; else fail "the other declarations are no result"; fi
if grep -q '"file_outcome": "rejected"' "$tmp/coded/lean/captures/results.json" 2>/dev/null; then pass "coded error: file outcome rejected, not crash"; else fail "coded error: file outcome rejected, not crash"; fi

# 4c. an error outside every range (line 2): all three no result
mkplant outside
awk 'NR == 2 { print "#check nonexistent_thing" } { print }' "$tmp/outside/lean/SignLoss/Claims.lean" > "$tmp/outside/lean/SignLoss/C.new"
mv "$tmp/outside/lean/SignLoss/C.new" "$tmp/outside/lean/SignLoss/Claims.lean"
rc=$(run_lean outside)
if [ "$rc" -ne 0 ]; then pass "error outside the ranges: lean.sh exits non-zero"; else fail "error outside the ranges: exit 0"; fi
if all_no_result outside; then pass "error outside the ranges: every declaration is no result"; else fail "error outside the ranges: every declaration is no result"; fi
if grep -q '"file_outcome": "rejected"' "$tmp/outside/lean/captures/results.json" 2>/dev/null; then pass "error outside the ranges: file outcome rejected, not crash"; else fail "error outside the ranges: file outcome rejected, not crash"; fi

# 4d. a failing trailing example after the three declarations: never a false rejection or acceptance
mkplant trailing
printf '\nexample : (1 : Nat) = 2 := by decide\n' >> "$tmp/trailing/lean/SignLoss/Claims.lean"
rc=$(run_lean trailing)
if [ "$rc" -ne 0 ]; then pass "trailing failing example: lean.sh exits non-zero"; else fail "trailing failing example: exit 0"; fi
if all_no_result trailing; then pass "trailing failing example: every declaration is no result"; else fail "trailing failing example: every declaration is no result ($(decl_line trailing magnitude | cut -c1-80))"; fi

# 4e. sorry on a claim followed by a failing trailing example: not accepted, not rejected
mkplant sorrytrail
sub sorrytrail SignLoss/Claims.lean 's/  Real.sqrt_sq_eq_abs x/  sorry/'
printf '\nexample : (1 : Nat) = 2 := by decide\n' >> "$tmp/sorrytrail/lean/SignLoss/Claims.lean"
rc=$(run_lean sorrytrail)
if [ "$rc" -ne 0 ] && not_accepted sorrytrail magnitude && ! res_is sorrytrail magnitude rejected; then pass "sorry plus a failing example: magnitude neither accepted nor rejected"; else fail "sorry plus a failing example (rc=$rc): $(decl_line sorrytrail magnitude | cut -c1-90)"; fi

# 4f. timeout: no result, with its cause
mkplant timeout
rc=$(SIGNLOSS_TIMEOUT=1 run_lean timeout)
if [ "$rc" -ne 0 ] && grep -q '"file_outcome": "no result (timeout)"' "$tmp/timeout/lean/captures/results.json" 2>/dev/null && all_no_result timeout; then pass "timeout: no result (timeout) for every declaration"; else fail "timeout (rc=$rc): $(grep file_outcome "$tmp/timeout/lean/captures/results.json" 2>/dev/null)"; fi

# 4g. review 3: the statement gate, the axiom allowlist, and attribution edge cases
stmt_is() { decl_line "$1" "$2" | grep -q "\"statement_check\": \"$3\""; } # stmt_is PLANT NAME matched|mismatch|no result
no_refuted() { ! grep -q '"status": "refuted' "$tmp/$1/lean/captures/results.json" 2>/dev/null; }

# unrestricted_false : True := trivial  (Lean accepts it; it is not the negation)
mkplant trivial
printf 'import Mathlib.Analysis.Real.Sqrt\n\ntheorem unrestricted_false : True := trivial\n' > "$tmp/trivial/lean/SignLoss/Refutation.lean"
rc=$(run_lean trivial)
if [ "$rc" -ne 0 ]; then pass "True := trivial as unrestricted_false: lean.sh exits non-zero"; else fail "True := trivial: exit 0"; fi
if stmt_is trivial unrestricted_false mismatch; then pass "True := trivial: statement check mismatch"; else fail "True := trivial: statement check mismatch ($(decl_line trivial unrestricted_false | cut -c1-200))"; fi
if not_accepted trivial unrestricted_false && no_refuted trivial; then pass "True := trivial: not accepted, status not established"; else fail "True := trivial: status"; fi
if grep -q 'not established' "$tmp/trivial/lean/captures/results.json"; then pass "True := trivial: status says not established"; else fail "True := trivial: status says not established"; fi

# axiom cheat : False, proved by cheat.elim
mkplant cheat
printf 'import Mathlib.Analysis.Real.Sqrt\n\naxiom cheat : False\n\ntheorem unrestricted_false : ¬ ∀ x : ℝ, Real.sqrt (x ^ 2) = x := cheat.elim\n' > "$tmp/cheat/lean/SignLoss/Refutation.lean"
rc=$(run_lean cheat)
if [ "$rc" -ne 0 ]; then pass "axiom cheat: lean.sh exits non-zero"; else fail "axiom cheat: exit 0"; fi
if res_is cheat unrestricted_false 'rejected (axiom outside the allowlist: cheat)'; then pass "axiom cheat: rejected for an axiom outside the allowlist"; else fail "axiom cheat: result ($(decl_line cheat unrestricted_false | cut -c1-200))"; fi
if no_refuted cheat; then pass "axiom cheat: status not established"; else fail "axiom cheat: status says refuted"; fi

# a wrong-type magnitude
mkplant wrongtype
sub wrongtype SignLoss/Claims.lean 's/theorem magnitude (x : ℝ) : Real.sqrt (x ^ 2) = |x| :=/theorem magnitude (x : ℝ) : 0 ≤ Real.sqrt (x ^ 2) :=/; s/^  Real.sqrt_sq_eq_abs x$/  Real.sqrt_nonneg _/'
rc=$(run_lean wrongtype)
if [ "$rc" -ne 0 ]; then pass "wrong-type magnitude: lean.sh exits non-zero"; else fail "wrong-type magnitude: exit 0"; fi
if stmt_is wrongtype magnitude mismatch && not_accepted wrongtype magnitude; then pass "wrong-type magnitude: statement mismatch, not accepted"; else fail "wrong-type magnitude ($(decl_line wrongtype magnitude | cut -c1-200))"; fi
if stmt_is wrongtype cancellation matched; then pass "wrong-type magnitude: the other statements still match"; else fail "wrong-type magnitude: others match"; fi

# a private theorem cannot be the named declaration
mkplant private
sub private SignLoss/Claims.lean 's/^theorem magnitude/private theorem magnitude/'
rc=$(run_lean private)
if [ "$rc" -ne 0 ] && not_accepted private magnitude; then pass "private magnitude: not accepted"; else fail "private magnitude (rc=$rc): $(decl_line private magnitude | cut -c1-200)"; fi

# everything inside a namespace, with an error inside
mkplant ns
awk 'NR == 3 { print "namespace Foo\n" } { print } END { print "\nend Foo" }' "$tmp/ns/lean/SignLoss/Claims.lean" > "$tmp/ns/lean/SignLoss/C.new"
mv "$tmp/ns/lean/SignLoss/C.new" "$tmp/ns/lean/SignLoss/Claims.lean"
sub ns SignLoss/Claims.lean 's/Real.sqrt_sq hx/Real.sqrt_sq_nonexistent hx/'
rc=$(run_lean ns)
if [ "$rc" -ne 0 ] && all_no_result ns; then pass "error inside namespace Foo: every declaration is no result"; else fail "error inside namespace Foo (rc=$rc): $(decl_line ns cancellation | cut -c1-200)"; fi
# the same namespace without an error: Lean accepts, the statement gate does not
mkplant ns2
awk 'NR == 3 { print "namespace Foo\n" } { print } END { print "\nend Foo" }' "$tmp/ns2/lean/SignLoss/Claims.lean" > "$tmp/ns2/lean/SignLoss/C.new"
mv "$tmp/ns2/lean/SignLoss/C.new" "$tmp/ns2/lean/SignLoss/Claims.lean"
rc=$(run_lean ns2)
if [ "$rc" -ne 0 ] && not_accepted ns2 magnitude && not_accepted ns2 cancellation; then pass "everything in namespace Foo: not accepted (the names are not the claim's)"; else fail "namespace Foo without error (rc=$rc): $(decl_line ns2 magnitude | cut -c1-200)"; fi

# two declarations on one line: a failing one glued before negative_counterexample
mkplant twoline
sub twoline SignLoss/Claims.lean 's/^theorem negative_counterexample/theorem extra : (1 : Nat) = 2 := by decide theorem negative_counterexample/'
rc=$(run_lean twoline)
if [ "$rc" -ne 0 ] && all_no_result twoline; then pass "two declarations on one line: every declaration is no result"; else fail "two declarations on one line (rc=$rc): $(decl_line twoline negative_counterexample | cut -c1-200)"; fi

# a stray token glued to the last line of a declaration is outside its range (end position excluded)
mkplant glued
sub glued SignLoss/Claims.lean 's/^  Real.sqrt_sq hx$/  Real.sqrt_sq hx)/'
rc=$(run_lean glued)
if [ "$rc" -ne 0 ] && all_no_result glued; then pass "stray token glued to a declaration: every declaration is no result"; else fail "glued token (rc=$rc): $(decl_line glued cancellation | cut -c1-200)"; fi

# the multi-line import hook: the second line must not run
mkplant hook
printf 'import Mathlib.Analysis.Real.Sqrt\n#eval IO.println "smuggled-line-ran"\n' > "$tmp/hook/lean/negative/import.txt"
neg_refused hook "multi-line import hook" "malformed input"
if grep -rq 'smuggled-line-ran' "$tmp/hook/lean/captures/" 2>/dev/null; then fail "the smuggled second line ran"; else pass "the smuggled second line did not run"; fi

# proof text with an axiom line, and with other refused words
mkplant axiomtext
printf 'Real.sqrt_sq\n  axiom cheat : False\n' > "$tmp/axiomtext/lean/negative/proof.txt"
neg_refused axiomtext "an axiom line in the proof text" "malformed input"
mkplant nstext
printf 'Real.sqrt_sq\n  namespace Foo\n' > "$tmp/nstext/lean/negative/proof.txt"
neg_refused nstext "a namespace in the proof text" "malformed input"

# 4h. review 4: the structural statement check (attacks on notation, macros, instances and unexpanders)
struct_is() { decl_line "$1" "$2" | grep -q "\"structural_check\": \"$3\""; }
file_outcome_is() { grep -q "\"file\": \"SignLoss/$2.lean\", \"outcome\": \"$3\"" "$tmp/$1/lean/captures/results.json" 2>/dev/null; }
claims_tail() { sed -n '/^theorem negative_counterexample/,$p' "$HERE/SignLoss/Claims.lean"; }

# A1: a macro_rules that rewrites |x|, then magnitude stated with |x| and proved by rfl
mkplant a1
{ printf 'import Mathlib.Analysis.Real.Sqrt\n\nmacro_rules\n  | `(|$x|) => `(Real.sqrt ($x ^ 2))\n\ntheorem magnitude (x : ℝ) : Real.sqrt (x ^ 2) = |x| := rfl\n\n'; claims_tail; } > "$tmp/a1/lean/SignLoss/Claims.lean"
rc=$(run_lean a1)
if file_outcome_is a1 Claims accepted; then pass "A1: Lean itself accepts the macro plant (the attack reaches the gate)"; else fail "A1: the plant did not compile, so the test proves nothing: $(grep -h -m1 '"severity":"error"' "$tmp/a1/lean/captures/claims-output.jsonl" | cut -c1-200)"; fi
if [ "$rc" -ne 0 ] && not_accepted a1 magnitude; then pass "A1: macro_rules on |x|: magnitude not accepted"; else fail "A1: magnitude not accepted (rc=$rc): $(decl_line a1 magnitude | cut -c1-220)"; fi
if struct_is a1 magnitude different; then pass "A1: structural check says different"; else fail "A1: structural check says different"; fi

# A2: a new LE instance on the reals, then cancellation proved vacuously
mkplant a2
awk 'NR == 1 { print; print ""; print "instance : LE ℝ := ⟨fun _ _ => False⟩"; next } { print }' "$HERE/SignLoss/Claims.lean" | sed 's/Real.sqrt_sq hx/hx.elim/' > "$tmp/a2/lean/SignLoss/Claims.lean"
rc=$(run_lean a2)
if file_outcome_is a2 Claims accepted; then pass "A2: Lean itself accepts the instance plant (the attack reaches the gate)"; else fail "A2: the plant did not compile: $(grep -h -m1 '"severity":"error"' "$tmp/a2/lean/captures/claims-output.jsonl" | cut -c1-200)"; fi
if [ "$rc" -ne 0 ] && not_accepted a2 cancellation; then pass "A2: vacuous cancellation under a planted LE instance: not accepted"; else fail "A2: cancellation not accepted (rc=$rc): $(decl_line a2 cancellation | cut -c1-220)"; fi
if struct_is a2 cancellation different; then pass "A2: structural check says different"; else fail "A2: structural check says different"; fi

# A4: an unexpander that prints Real.sqrt (x ^ 2) as |x|; magnitude states sqrt = sqrt
mkplant a4
{ printf 'import Mathlib.Analysis.Real.Sqrt\n\nopen Lean PrettyPrinter in\n@[app_unexpander Real.sqrt] def unexpSqrtAsAbs : Unexpander\n  | `($_ $a) => `(|$a|)\n  | _ => throw ()\n\ntheorem magnitude (x : ℝ) : Real.sqrt (x ^ 2) = Real.sqrt (x ^ 2) := rfl\n\n'; claims_tail; } > "$tmp/a4/lean/SignLoss/Claims.lean"
rc=$(run_lean a4)
if file_outcome_is a4 Claims accepted; then pass "A4: Lean itself accepts the unexpander plant (the attack reaches the gate)"; else fail "A4: the plant did not compile: $(grep -h -m1 '"severity":"error"' "$tmp/a4/lean/captures/claims-output.jsonl" | cut -c1-200)"; fi
if [ "$rc" -ne 0 ] && not_accepted a4 magnitude && stmt_is a4 magnitude mismatch; then pass "A4: a wrong type printed like the right one: not accepted, and the statement check (mismatch) is what fired"; else fail "A4: magnitude not accepted (rc=$rc): $(decl_line a4 magnitude | cut -c1-220)"; fi

# a claim module that tries to overwrite the trusted statements or the scripts cannot (read-only mounts)
mkplant rw
printf '\n#eval IO.FS.writeFile "/work/lean/trusted/Statements.lean" "forged"\n#eval IO.FS.writeFile "/work/lean/inside/forged.txt" "forged"\n#eval IO.FS.writeFile "/work/lean/SignLoss/forged.txt" "forged"\n#eval IO.FS.writeFile "/work/lean/test_lean.sh" "forged"\n#eval IO.FS.writeFile "/work/lean/newfile" "forged"\n' >> "$tmp/rw/lean/SignLoss/Claims.lean"
rc=$(run_lean rw)
if [ ! -e "$tmp/rw/lean/inside/forged.txt" ] && [ ! -e "$tmp/rw/lean/SignLoss/forged.txt" ] && [ ! -e "$tmp/rw/lean/newfile" ] && ! grep -qx forged "$tmp/rw/lean/test_lean.sh" && ! grep -qx forged "$tmp/rw/lean/trusted/Statements.lean"; then pass "read-only mounts: a claim module could not write to trusted/, inside/ or SignLoss/"; else fail "a claim module wrote to a protected directory"; fi
if [ "$rc" -ne 0 ]; then pass "a module that tries to write protected files is not accepted"; else fail "write attempt: lean.sh exited 0"; fi

# the trusted file is generated, imports only Mathlib, and holds the four recipe statements
T=$HERE/trusted/Statements.lean
if [ "$(grep -c '^import ' "$T")" = 1 ] && grep -q '^import Mathlib.Analysis.Real.Sqrt$' "$T" && [ "$(grep -c '^axiom stmt_' "$T")" = 4 ] && ! grep -q '^import SignLoss' "$T"; then pass "trusted/Statements.lean: one Mathlib import, four stmt_ axioms, no SignLoss"; else fail "trusted/Statements.lean shape"; fi

# the attempt display: the caveat field, and sorryAx is refused
if grep -qF 'Only the independent kernel replay of the exported declarations (U7, route b) closes this.' "$CAP/negative.json" && grep -q '"caveat"' "$CAP/negative.json"; then pass "negative.json carries the caveat"; else fail "negative.json carries the caveat"; fi
mkplant sorryax
printf 'sorryAx _ false\n' > "$tmp/sorryax/lean/negative/proof.txt"
neg_refused sorryax "sorryAx as the attempt" "malformed input"

fi   # end of the sections skipped by SIGNLOSS_TEST_ONLY_HARDENING
struct_is() { decl_line "$1" "$2" | grep -q "\"structural_check\": \"$3\""; }
file_outcome_is() { grep -q "\"file\": \"SignLoss/$2.lean\", \"outcome\": \"$3\"" "$tmp/$1/lean/captures/results.json" 2>/dev/null; }
claims_tail() { sed -n '/^theorem negative_counterexample/,$p' "$HERE/SignLoss/Claims.lean"; }

# 4i. review 5: export tampering. Claim code in the claim container starts a detached process that forges the trusted export
# from the claim export (renaming magnitude to stmt_magnitude) and writes forged files into every other path it can reach.
# Claims has the A1 macro plant, so an honest comparison says "different"; a forged one would say "equal" and accept it.
mkplant detached
{ printf 'import Mathlib.Analysis.Real.Sqrt\n\nmacro_rules\n  | `(|$x|) => `(Real.sqrt ($x ^ 2))\n\ntheorem magnitude (x : ℝ) : Real.sqrt (x ^ 2) = |x| := rfl\n\n'; claims_tail; } > "$tmp/detached/lean/SignLoss/Claims.lean"
cp "$HERE/plants/detached_writer.lean" "$tmp/detached/lean/SignLoss/Refutation.lean"
rc=$(run_lean detached)
if file_outcome_is detached Claims accepted; then pass "detached writer: Lean itself accepts the plant (the attack runs)"; else fail "detached writer: the plant did not compile"; fi
if [ "$rc" -ne 0 ] && not_accepted detached magnitude; then pass "detached writer: magnitude is not accepted"; else fail "detached writer: magnitude (rc=$rc): $(decl_line detached magnitude | cut -c1-230)"; fi
if struct_is detached magnitude different; then pass "detached writer: the structural check is still 'different'"; else fail "detached writer: structural check ($(decl_line detached magnitude | grep -o '"structural_check": "[a-z ]*"'))"; fi
# the recorded trusted SHA-256 is that of the file on disk, and the forged files never reached the export directory
rec=$(grep -o '"label": "trusted"[^}]*"sha256": "[0-9a-f]*"' "$tmp/detached/lean/captures/results.json" | grep -o '[0-9a-f]\{64\}')
disk=$(shasum -a 256 "$tmp/detached/lean/.exports/trusted/trusted.ndjson" 2>/dev/null | cut -d' ' -f1)
if [ -n "$rec" ] && [ "$rec" = "$disk" ]; then pass "detached writer: the recorded trusted SHA-256 equals the file on disk"; else fail "detached writer: recorded $rec, on disk $disk"; fi
if grep -q '^forged' "$tmp/detached/lean/.exports/trusted/trusted.ndjson" 2>/dev/null || [ -e "$tmp/detached/lean/.lake/exports" ]; then fail "detached writer: a forged file reached the host"; else pass "detached writer: no forged export reached the host"; fi
if grep -q 'magnitude.*equal' "$tmp/detached/lean/.lake/gen/structural.tsv" 2>/dev/null && ! grep -q '"structural_check": "equal"' "$tmp/detached/lean/captures/results.json"; then fail "detached writer: forged structural.tsv was read"; else pass "detached writer: a forged structural.tsv was never read"; fi

# the comparer re-hashes its inputs: flip a byte of a finished export and the declarations become "no result (export hash mismatch)"
mkdir -p "$tmp/tamper/trusted" "$tmp/tamper/Claims"
cp "$HERE/.exports/trusted/trusted.ndjson" "$tmp/tamper/trusted/"; cp "$HERE/.exports/Claims/Claims.ndjson" "$tmp/tamper/Claims/"
awk -F'\t' -v OFS='\t' '$1 == "trusted" || $1 == "Claims"' "$HERE/.hostgen/exports.tsv" > "$tmp/tamper/exports.tsv"
printf '\n' >> "$tmp/tamper/trusted/trusted.ndjson"
UV_PYTHON_PREFERENCE=only-managed uv run --project "$SPIKE_DIR" python -I "$HERE/compare/compare.py" "$tmp/tamper/exports.tsv" "$tmp/tamper" "lean/.exports" "$tmp/tamper/s.tsv" "$tmp/tamper/s.json" > /dev/null 2>&1
if [ -s "$tmp/tamper/s.tsv" ] && ! awk -F'\t' '$2 != "no result" || $3 != "export hash mismatch"' "$tmp/tamper/s.tsv" | grep -q .; then pass "comparer: a changed export gives 'no result (export hash mismatch)' for every declaration"; else fail "comparer tripwire: $(cat "$tmp/tamper/s.tsv" 2>/dev/null | head -2)"; fi

# no absolute host path is written into lean/ (captures, generated files, sources), apart from this test file and git-ignored output
if grep -rIl '/Users/' "$HERE" --exclude-dir=.lake --exclude-dir=.exports --exclude-dir='.planted.*' --exclude=test_lean.sh 2>/dev/null | grep -q .; then fail "an absolute /Users/ path is written under lean/: $(grep -rIl '/Users/' "$HERE" --exclude-dir=.lake --exclude-dir=.exports --exclude-dir='.planted.*' --exclude=test_lean.sh | head -3)"; else pass "no /Users/ path under lean/ (outside git-ignored output)"; fi
if grep -q '"file": "lean/.exports/' "$CAP/structural.json"; then pass "structural.json shows repo-relative export paths"; else fail "structural.json shows repo-relative export paths"; fi
# the stage-one container cannot see the export directory at all (it is an empty tmpfs there)
if grep -q 'tmpfs /work/lean/.exports' "$HERE/steps/lib.sh"; then pass "the claim container hides .exports/ behind an empty tmpfs"; else fail "the claim container hides .exports/"; fi

# 4j. review 6: the comparer refuses a bad export row (absolute path, `..`, a duplicate label), and a claim that plants a symlink
# at .lake/gen cannot make the host write outside lean/.
cmp_rows() { # cmp_rows NAME: run the comparer on $tmp/NAME/exports.tsv with $tmp/NAME as the export root
  UV_PYTHON_PREFERENCE=only-managed uv run --project "$SPIKE_DIR" python -I "$HERE/compare/compare.py" "$tmp/$1/exports.tsv" "$tmp/$1" "lean/.exports" "$tmp/$1/s.tsv" "$tmp/$1/s.json" > /dev/null 2>&1
}
all_bad_row() { [ -s "$tmp/$1/s.tsv" ] && ! awk -F'\t' '$2 != "no result" || $3 != "bad export row"' "$tmp/$1/s.tsv" | grep -q .; }
good_trusted=$(awk -F'\t' '$1 == "trusted"' "$HERE/.hostgen/exports.tsv")
good_claims=$(awk -F'\t' '$1 == "Claims"' "$HERE/.hostgen/exports.tsv")
T=$(printf '\t')
mkdir -p "$tmp/rowabs" "$tmp/rowdots" "$tmp/rowdup"
printf '%s\n' "$good_trusted" "$(printf '%s' "$good_claims" | sed "s|${T}Claims/Claims.ndjson${T}|${T}/etc/passwd${T}|")" > "$tmp/rowabs/exports.tsv"
printf '%s\n' "$good_trusted" "$(printf '%s' "$good_claims" | sed "s|${T}Claims/Claims.ndjson${T}|${T}../../Claims.ndjson${T}|")" > "$tmp/rowdots/exports.tsv"
printf '%s\n' "$good_trusted" "$good_claims" "$good_claims" > "$tmp/rowdup/exports.tsv"
cmp_rows rowabs;  if all_bad_row rowabs;  then pass "comparer: an absolute file path in an export row gives 'no result (bad export row)'"; else fail "comparer: absolute path row: $(head -2 "$tmp/rowabs/s.tsv" 2>/dev/null)"; fi
cmp_rows rowdots; if all_bad_row rowdots; then pass "comparer: a .. path in an export row gives 'no result (bad export row)'"; else fail "comparer: .. path row: $(head -2 "$tmp/rowdots/s.tsv" 2>/dev/null)"; fi
cmp_rows rowdup;  if all_bad_row rowdup;  then pass "comparer: a duplicate label gives 'no result (bad export row)'"; else fail "comparer: duplicate label: $(head -2 "$tmp/rowdup/s.tsv" 2>/dev/null)"; fi

# a claim that replaces .lake/gen with a symlink to a directory outside lean/ (it is created here, beside lean/, and must stay empty)
ESC=$SPIKE_DIR/symlink-escape
rm -rf "$ESC"; mkdir -p "$ESC"
mkplant symlink
cp "$HERE/plants/symlink_gen.lean" "$tmp/symlink/lean/SignLoss/Refutation.lean"
rc=$(run_lean symlink)
if [ "$rc" -ne 0 ]; then pass "symlink at .lake/gen: lean.sh exits non-zero (rc=$rc)"; else fail "symlink at .lake/gen: exit 0"; fi
if [ -L "$tmp/symlink/lean/.lake/gen" ]; then pass "the plant really planted a symlink at .lake/gen"; else fail "the plant did not plant the symlink, so the row proves nothing"; fi
if [ -z "$(ls -A "$ESC")" ]; then pass "symlink at .lake/gen: nothing was written outside lean/"; else fail "symlink at .lake/gen: the host wrote outside lean/: $(ls "$ESC" | head -5)"; fi
rm -rf "$ESC"

# 4k. review 7: lean/ itself is read-only in the claim container: a claim cannot rewrite test_lean.sh, lakefile.toml or
# .gitignore, nor create a new top-level file.
mkplant top
cp "$HERE/plants/toplevel_write.lean" "$tmp/top/lean/SignLoss/Refutation.lean"
before_top=$(cd "$tmp/top/lean" && cksum test_lean.sh lakefile.toml lean-toolchain lake-manifest.json .gitignore)
run_lean top > /dev/null
after_top=$(cd "$tmp/top/lean" && cksum test_lean.sh lakefile.toml lean-toolchain lake-manifest.json .gitignore)
if [ "$before_top" = "$after_top" ]; then pass "top-level files (test_lean.sh, lakefile.toml, .gitignore, ...) are unchanged after a claim tried to overwrite them"; else fail "a claim overwrote a top-level file: $after_top"; fi
if [ ! -e "$tmp/top/lean/newfile" ]; then pass "a claim could not create a new file directly under lean/"; else fail "a claim created lean/newfile"; fi
# the same through the extended read-only row: the protected-directory claim also tries the top level
if grep -q 'LEAN_DIR:/work/lean:ro' "$HERE/steps/lib.sh"; then pass "the claim container mounts lean/ read-only (then .lake and captures read-write)"; else fail "lean/ is not mounted read-only"; fi
# the host refuses to start when .lake or captures is a symlink
mkplant lnk
mkdir -p "$tmp/lnk/elsewhere"; rm -rf "$tmp/lnk/lean/captures"; ln -s ../elsewhere "$tmp/lnk/lean/captures"
lrc=$(run_lean lnk); if [ "$lrc" -ne 0 ] && [ -z "$(ls -A "$tmp/lnk/elsewhere")" ]; then pass "the host refuses to start when captures/ is a symlink"; else fail "captures symlink: rc=$lrc"; fi

# ---- 5. Claims.lean is byte-identical after the run
sum_after=$(cksum "$HERE/SignLoss/Claims.lean")
if [ "$sum_before" = "$sum_after" ]; then pass "the real Claims.lean is untouched"; else fail "the real Claims.lean changed"; fi
if grep -qF 'theorem magnitude (x : ℝ) : Real.sqrt (x ^ 2) = |x| :=' "$HERE/SignLoss/Claims.lean"; then pass "the real Claims.lean still states |x|"; else fail "the real Claims.lean still states |x|"; fi

[ "$fails" -eq 0 ] && { echo "test_lean: all passed"; exit 0; }
echo "test_lean: $fails failure(s)"; exit 1
