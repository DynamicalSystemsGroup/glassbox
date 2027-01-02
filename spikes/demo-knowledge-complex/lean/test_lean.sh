#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U2): test for the `lean` step (R5 verified_by). Written before the step.
#   1. the clean run: lean.sh exits 0; the capture files exist, each starts with the command that made it; results.json
#      names every claim, each accepted on route "a", every axiom list inside {propext, Classical.choice, Quot.sound},
#      no sorryAx, and the capture hashes in results.json equal the files' hashes.
#   2. plants, each in a scratch copy (never in the committed files), each written as a failing test first:
#        repeated edge in the clean data      -> the step exits non-zero and clean_wellFormed is rejected
#        WellFormed weakened to always-true   -> the step exits non-zero: the degenerate (and open triangle) negations
#                                                 no longer check (the negation is what refutes)
#        a sorry / an extra axiom             -> exit non-zero, result names the axiom outside the closed list
#        a true but different statement       -> exit non-zero, "statement mismatch" (bound by type, not by name)
#        a well-formed complex in the degenerate data module -> its negation is rejected (a failed proof refutes nothing;
#                                                 the negation is a theorem that must check)
# The test reads exit codes and the structured files (results.json), never Lean's prose. It pins names, claims and
# results, not the text of the data modules (the emitter replaces that text). Runs Lean one process at a time.
# Bash 3.2 compatible.
set -u
unset PYTHONDONTWRITEBYTECODE
HERE=$(cd "$(dirname "$0")" && pwd)
export IMAGE=glassbox-skeleton CACHE_VOLUME=glassbox-skeleton-mathlib
CAP=$HERE/captures
fails=0
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; fails=$((fails + 1)); }

CLAIMS="clean_boundaryClosed clean_wellFormed clean_counts clean_euler open_triangle_not_wellFormed degenerate_not_wellFormed degenerate_shape_ok_but_boundary_sq_ne_zero"

# pyjson FILE PROGRAM: runs a small python checker over a JSON file (uv-managed python, isolated mode).
pyjson() {
  UV_PYTHON_PREFERENCE=only-managed uv run --no-project --offline python -I -c "$2" "$1"
}

# ---- 1. the clean run, on the real tree
out=$(bash "$HERE/steps/lean.sh" 2>&1); rc=$?
if [ "$rc" -eq 0 ]; then pass "lean.sh exits 0"; else fail "lean.sh exits 0 (rc=$rc): $(printf '%s' "$out" | tail -5)"; fi

for f in declarations.txt axioms.txt; do
  if head -1 "$CAP/$f" 2>/dev/null | grep -q '^# command: '; then pass "$f starts with the command that made it"; else fail "$f starts with the command that made it"; fi
  for n in $CLAIMS; do
    if grep -qF "KC.Claims.$n" "$CAP/$f" 2>/dev/null; then pass "$f names $n"; else fail "$f names $n"; fi
  done
done
if grep -q 'sorryAx' "$CAP/axioms.txt" 2>/dev/null; then fail "axioms.txt: sorryAx present"; else pass "axioms.txt: no sorryAx"; fi

J=$CAP/results.json
if [ -f "$J" ] && pyjson "$J" '
import hashlib, json, os, sys
p = sys.argv[1]
d = json.load(open(p))
cap = os.path.dirname(p)
names = "'"$CLAIMS"'".split()
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}
assert d["ok"] is True, d["ok"]
assert d["route"] == "a", d["route"]
assert d["lean_version"].startswith("Lean (version 4.37.0"), d["lean_version"]
assert d["mathlib_rev"] == "b19a33db3379b26e9dd8e640ee93c4f0548fca0a", d["mathlib_rev"]
cl = {c["name"]: c for c in d["claims"]}
assert sorted(cl) == sorted("KC.Claims." + n for n in names), sorted(cl)
for c in cl.values():
    assert c["result"] == "accepted", c
    assert c["route"] == "a", c
    assert c["axioms_reported"] is True, c
    assert set(c["axioms"]) <= ALLOWED, c
    assert "sorryAx" not in c["axioms"], c
    assert c["statement"] and c["certifies"], c
inv = [a for c in cl.values() for a in c["axioms"]]
assert inv, "the axiom inventory is empty"
caps = {c["file"]: c for c in d["captures"]}
assert {"captures/declarations.txt", "captures/axioms.txt"} <= set(caps), sorted(caps)
for f, c in caps.items():
    assert c["command"] and c["exit_code"] == 0, c
    h = hashlib.sha256(open(os.path.join(cap, os.path.basename(f)), "rb").read()).hexdigest()
    assert h == c["sha256"], (f, h, c["sha256"])
assert d["caveat"] and "P2" in d["caveat"], d.get("caveat")
' 2>&1; then
  pass "results.json: every claim accepted on route a, axioms inside the closed list, no sorryAx, non-empty inventory, capture hashes equal"
else
  fail "results.json: every claim accepted on route a, axioms inside the closed list, no sorryAx, non-empty inventory, capture hashes equal"
fi

# ---- 2. plants, each in a scratch copy
TMPROOT=$(mktemp -d "$HERE/.scratch.test.XXXXXX")   # under the checkout: containers see only the home tree
trap 'rm -rf "$TMPROOT"' EXIT
# newcopy NAME: a scratch copy of the hand-written sources (not captures, not scratch); prints its path
newcopy() {
  d=$TMPROOT/$1; mkdir -p "$d"
  cp -R "$HERE/KC" "$HERE/inside" "$HERE/lean-toolchain" "$d/"
  echo "$d"
}
# edit FILE AWKPROGRAM: rewrite FILE through awk (portable; no sed -i)
edit() { awk "$2" "$1" > "$1.new" && mv "$1.new" "$1"; }
# plant_run DIR: run the step on the scratch copy; sets PRC and RJ (the results.json path)
plant_run() {
  KC_LEAN_DIR=$1 bash "$HERE/steps/lean.sh" > "$1/step.out" 2>&1; PRC=$?
  RJ=$1/captures/results.json
}
# claim_result RJ NAME: the result string of a claim, read from results.json
claim_result() {
  pyjson "$1" '
import json, sys
d = json.load(open(sys.argv[1]))
print([c for c in d["claims"] if c["name"] == "KC.Claims.'"$2"'"][0]["result"])
' 2>/dev/null
}
# expect_plant LABEL CLAIM PATTERN: the step exited non-zero and the claim's result matches PATTERN (grep -E)
expect_plant() {
  label=$1; claim=$2; pat=$3
  if [ "$PRC" -ne 0 ]; then pass "plant $label: step exits non-zero (rc=$PRC)"; else fail "plant $label: step exits non-zero (rc=$PRC)"; fi
  r=$(claim_result "$RJ" "$claim")
  if printf '%s' "$r" | grep -Eq "$pat"; then pass "plant $label: $claim result is '$r'"; else fail "plant $label: $claim result '$r' does not match $pat"; fi
}

# 2a. a face with a repeated edge in the clean data (distinct edges fail)
d=$(newcopy repeated)
edit "$d/KC/Data/Clean.lean" '{ gsub(/!\[0, 1, 2\]/, "![0, 0, 2]"); print }'
if cmp -s "$d/KC/Data/Clean.lean" "$HERE/KC/Data/Clean.lean"; then fail "plant repeated: the edit changed nothing"; fi
plant_run "$d"
expect_plant "repeated edge" clean_wellFormed '^rejected'

# 2b. WellFormed weakened to always-true: the negations no longer check
d=$(newcopy weak)
edit "$d/KC/Basic.lean" '/^def WellFormed/ { print "def WellFormed (c : Cx) : Prop := True"; next } { print }'
plant_run "$d"
expect_plant "WellFormed := True" degenerate_not_wellFormed '^rejected'
r=$(claim_result "$RJ" open_triangle_not_wellFormed)
if printf '%s' "$r" | grep -Eq '^rejected'; then pass "plant WellFormed := True: open_triangle_not_wellFormed is rejected"; else fail "plant WellFormed := True: open_triangle_not_wellFormed is '$r'"; fi

# 2c. a sorry
d=$(newcopy sorry)
edit "$d/KC/Claims.lean" '/^theorem clean_counts / { print "theorem clean_counts : Counts Data.Clean.cx := sorry"; next } { print }'
plant_run "$d"
expect_plant "sorry" clean_counts 'sorryAx'

# 2d. an extra axiom
d=$(newcopy axiom)
edit "$d/KC/Claims.lean" '/^theorem clean_counts / { print "axiom kc_bogus : Counts Data.Clean.cx"; print "theorem clean_counts : Counts Data.Clean.cx := kc_bogus"; next } { print }'
plant_run "$d"
expect_plant "extra axiom" clean_counts 'kc_bogus'

# 2e. a true statement under the claim's name, not the claim's statement
d=$(newcopy different)
edit "$d/KC/Claims.lean" '/^theorem clean_counts / { print "theorem clean_counts : 1 + 1 = 2 := by decide"; next } { print }'
plant_run "$d"
expect_plant "different statement" clean_counts 'statement mismatch'

# 2f. the degenerate data module holds the clean complex (well-formed): its negation must be rejected
d=$(newcopy wellformed-degenerate)
awk '/^namespace/ { print "namespace KC.Data.Degenerate"; next } /^end / { print "end KC.Data.Degenerate"; next } { print }' \
  "$HERE/KC/Data/Clean.lean" > "$d/KC/Data/Degenerate.lean"
plant_run "$d"
expect_plant "well-formed degenerate data" degenerate_not_wellFormed '^rejected'

echo "failures: $fails"
[ "$fails" -eq 0 ]
