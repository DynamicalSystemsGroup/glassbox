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
#   3. provenance (U2b): a prelude claim file with its own Eq/Int/OfNat/instOfNat, a claim file with its own KC.WellFormed,
#      an extra import, and changed KC/Cx.lean or KC/Basic.lean (hash pins, refused before any container) are all rejected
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
export KC_PIN_BASIC=$(shasum -a 256 "$d/KC/Basic.lean" | awk '{print $1}')   # the test edits Basic.lean on purpose: pin the edit
plant_run "$d"
unset KC_PIN_BASIC
if [ "$(pyjson "$RJ" 'import json, sys; print(json.load(open(sys.argv[1])).get("pin_overridden"))' 2>/dev/null)" = True ] && grep -q 'pin overridden' "$d/step.out"; then pass "plant WellFormed := True: the pin override is recorded (results.json and step output)"; else fail "plant WellFormed := True: the pin override is recorded (results.json and step output)"; fi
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

# 2g. what the container leaves in /out is not trusted: a symlink, a dangling symlink or a fifo where a file belongs makes the
# step refuse every claim ("no result") and exit non-zero, and nothing from the host file it points at reaches the captures.
# The plant is a #eval at the end of the scratch Claims.lean, run by the container.
SECRET_TEXT="KC-HOST-SECRET-$$"
# expect_all_no_result LABEL: non-zero exit, every claim "no result", the secret text not in any capture
expect_all_no_result() {
  label=$1
  if [ "$PRC" -ne 0 ]; then pass "plant $label: step exits non-zero (rc=$PRC)"; else fail "plant $label: step exits non-zero (rc=$PRC)"; fi
  rs=$(pyjson "$RJ" '
import json, sys
d = json.load(open(sys.argv[1]))
print("\n".join(c["result"] for c in d["claims"]))
' 2>/dev/null)
  n=$(printf '%s\n' "$rs" | grep -c '^no result')
  t=$(printf '%s\n' "$rs" | grep -c .)
  if [ "$t" -eq 7 ] && [ "$n" -eq 7 ]; then pass "plant $label: all seven claims are 'no result'"; else fail "plant $label: $n of $t claims are 'no result' (want 7 of 7)"; fi
  if grep -rqF "$SECRET_TEXT" "$(dirname "$RJ")" 2>/dev/null; then fail "plant $label: host file text reached the captures"; else pass "plant $label: host file text did not reach the captures"; fi
}
# special_plant LABEL SHELLCMD: Claims.lean ends with a #eval that runs SHELLCMD in the container
special_plant() {
  label=$1; shellcmd=$2
  d=$(newcopy "special-$(printf '%s' "$label" | tr -c 'A-Za-z0-9\n' -)")
  printf '%s\n' "$SECRET_TEXT" > "$d/secret.txt"
  edit "$d/KC/Claims.lean" '/^end KC.Claims/ { print "#eval show IO Unit from do"; print "  discard <| IO.Process.output { cmd := \"sh\", args := #[\"-c\", \"'"$(printf '%s' "$shellcmd" | sed "s|SECRET|$d/secret.txt|g")"'\"] }"; print; next } { print }'
  plant_run "$d"
  expect_all_no_result "$label"
}
# the symlink from the module's message file to a host file
special_plant "symlink in /out" 'rm -f /out/mod-KC.Claims.jsonl; ln -s SECRET /out/mod-KC.Claims.jsonl'
# a dangling (to the container) symlink where a capture file goes
special_plant "dangling symlink in /out" 'ln -s SECRET /out/declarations.txt'
# a fifo in place of the module's message file. On this host's bind mounts the container's mkfifo is refused, so the file is
# only removed here (the step must not accept a module whose message file is gone); on a host where the fifo can be made,
# the find check refuses it. The find check itself is tested below against host-made entries, whatever the mount allows.
special_plant "fifo in /out" 'rm -f /out/mod-KC.Claims.jsonl; mkfifo /out/mod-KC.Claims.jsonl'

# out_bad_entries (steps/lib.sh, used by lean.sh before any read) on a tree made on the host: plain files and directories
# under build/ give nothing; a symlink (dangling too), a fifo, a directory outside build/ and a missing build/ each give output.
obe() { ( . "$HERE/steps/lib.sh"; out_bad_entries "$1" ); }
o=$TMPROOT/obe-ok; mkdir -p "$o/build/KC/Data"; : > "$o/build.tsv"; : > "$o/build/KC/Data/x.olean"
if [ -z "$(obe "$o")" ]; then pass "out_bad_entries: regular files and directories under build/ are accepted"; else fail "out_bad_entries: regular tree refused"; fi
for kind in symlink dangling fifo dir nobuild; do
  o=$TMPROOT/obe-$kind; mkdir -p "$o/build"; : > "$o/build.tsv"
  case $kind in
    symlink) ln -s "$TMPROOT/obe-ok/build.tsv" "$o/mod.jsonl" ;;
    dangling) ln -s /nonexistent/host-file "$o/declarations.txt" ;;
    fifo) mkfifo "$o/mod.jsonl" ;;
    dir) mkdir "$o/elsewhere" ;;
    nobuild) rmdir "$o/build" ;;
  esac
  if [ -n "$(obe "$o")" ]; then pass "out_bad_entries: $kind is refused"; else fail "out_bad_entries: $kind is not refused"; fi
done
o=$TMPROOT/obe-build-link; mkdir -p "$o"; ln -s "$TMPROOT/obe-ok/build" "$o/build"
if [ -n "$(obe "$o")" ]; then pass "out_bad_entries: build/ as a symlink is refused"; else fail "out_bad_entries: build/ as a symlink is not refused"; fi

# 2h. a claim file must not change how the gate's statement elaborates: a global macro_rules or notation in Claims.lean
# persists into any file that imports it. The claim is then proved under the changed meaning (its declared type is `True`,
# or `1 = 1` when a notation makes the gate's token `KC.euler` a constant function); the gate must compare the declared
# type with an Expr the harness builds, so it reports a statement mismatch.
d=$(newcopy macro)
edit "$d/KC/Claims.lean" '/^theorem clean_euler / { print "macro_rules | `($a = $b) => `(True)"; print "theorem clean_euler : euler Data.Clean.cx = 1 := trivial"; next } { print }'
plant_run "$d"
expect_plant "global macro_rules" clean_euler 'statement mismatch'

d=$(newcopy notation)
edit "$d/KC/Claims.lean" '/^theorem clean_euler / { print "notation \"KC.euler\" => (fun (_ : KC.Cx) => (1 : Int))"; print "theorem clean_euler : (1 : Int) = 1 := rfl"; next } { print }'
plant_run "$d"
expect_plant "global notation" clean_euler 'statement mismatch'

# 2i. provenance. The gate compares the declared type with an Expr built from constant NAMES, and Expr equality compares
# names, so a claim file that declares its own `Eq`, `Int`, `KC.WellFormed`, ... under the same names would satisfy the
# comparison with other definitions. The gate must also resolve each constant's home module (Environment.getModuleIdxFor?),
# check the claim module's own import list, and the host must hash-pin KC/Cx.lean and KC/Basic.lean.
# (a) a `prelude` Claims.lean with its own Nat, Int, OfNat, instOfNat, Eq (with Eq.mk : forall a b, Eq a b), KC.Cx,
#     KC.Data.Clean.cx and KC.euler, and a forged clean_euler built from them
d=$(newcopy forged-prelude)
cat > "$d/KC/Claims.lean" <<'LEAN'
prelude
set_option genCtorIdx false
universe u
axiom lcAny : Type
inductive Nat : Type
  | zero : Nat
  | succ (n : Nat) : Nat
inductive Int : Type
  | ofNat (n : Nat) : Int
  | negSucc (n : Nat) : Int
class OfNat (α : Type u) (_ : Nat) where
  ofNat : α
instance instOfNat {n : Nat} : OfNat Int n := ⟨Int.ofNat n⟩
inductive Eq {α : Sort u} : α → α → Prop
  | mk (a b : α) : Eq a b
def KC.Cx : Type := Nat
def KC.Data.Clean.cx : KC.Cx := Nat.zero
noncomputable def KC.euler (_ : KC.Cx) : Int := Int.ofNat (Nat.succ (Nat.succ Nat.zero))
theorem KC.Claims.clean_euler : Eq (KC.euler KC.Data.Clean.cx) (1 : Int) :=
  Eq.mk _ _
LEAN
plant_run "$d"
expect_plant "prelude claim file with its own Eq/Int/OfNat" clean_euler 'header'
# the provenance check alone also names it: the gate reports the constants that resolve to KC.Claims
if grep -q 'PROV KC.Claims.clean_euler bad .*Eq@KC.Claims' "$d/captures/gate-output.jsonl" 2>/dev/null; then pass "plant prelude: the gate's provenance line names Eq@KC.Claims"; else fail "plant prelude: the gate's provenance line names Eq@KC.Claims"; fi

# (b) a Claims.lean that imports nothing of ours and declares its own KC.WellFormed := True, KC.Data.Clean.cx and the claim
d=$(newcopy forged-own-defs)
cat > "$d/KC/Claims.lean" <<'LEAN'
structure KC.Cx where
  V : Nat
def KC.Data.Clean.cx : KC.Cx := ⟨0⟩
def KC.WellFormed (_ : KC.Cx) : Prop := True
theorem KC.Claims.clean_wellFormed : KC.WellFormed KC.Data.Clean.cx := trivial
LEAN
plant_run "$d"
expect_plant "own KC.WellFormed := True, own cx, imports nothing of ours" clean_wellFormed 'header'
if grep -q 'PROV KC.Claims.clean_wellFormed bad .*KC.WellFormed@KC.Claims' "$d/captures/gate-output.jsonl" 2>/dev/null; then pass "plant own defs: the gate's provenance line names KC.WellFormed@KC.Claims"; else fail "plant own defs: the gate's provenance line names KC.WellFormed@KC.Claims"; fi

# (c) the real modules plus one more import: the claim module's header must be exactly the expected list. (A shadow such as
# `KC.Data.Degenerate.cx'` under a new name cannot change any compared constant, and re-declaring a real name under the real
# imports is a duplicate-declaration error at compile time, so there is no further route through the real imports.)
d=$(newcopy extra-import)
edit "$d/KC/Claims.lean" '/^import KC.Data.Degenerate/ { print; print "import Mathlib.Algebra.BigOperators.Fin"; next } { print }'
plant_run "$d"
expect_plant "extra import in the claim module" clean_euler 'header'

# the hash pins: each pin equals the hash of the file it pins, and a changed hand-written definition file is refused by the
# host before any container starts (every claim "rejected", no container)
pin_of() { ( . "$HERE/steps/lib.sh"; . "$HERE/steps/statements.sh"; eval "printf '%s' \"\$$1\"" ); }
for pair in PIN_CX:KC/Cx.lean PIN_BASIC:KC/Basic.lean; do
  want=$(pin_of "${pair%%:*}"); got=$(shasum -a 256 "$HERE/${pair##*:}" | awk '{print $1}')
  if [ -n "$want" ] && [ "$want" = "$got" ]; then pass "${pair%%:*} equals the hash of ${pair##*:}"; else fail "${pair%%:*} ('$want') equals the hash of ${pair##*:} ($got)"; fi
done
if [ "$(pin_of PIN_CX)" = a116c28f1b8331f45a525b180139cfe8c468351f8ed10c641fde24520824ebfa ]; then pass "PIN_CX is the value the PM gave (to be cross-checked against bridge/leanprint.py after U3 is on dev)"; else fail "PIN_CX is the value the PM gave"; fi
d=$(newcopy pin-cx)
printf -- '-- changed\n' >> "$d/KC/Cx.lean"
plant_run "$d"
expect_plant "changed KC/Cx.lean" clean_euler 'pin'
if ! grep -q 'container exit' "$d/step.out"; then pass "plant changed KC/Cx.lean: no container was started"; else fail "plant changed KC/Cx.lean: a container was started"; fi
d=$(newcopy pin-basic)
printf -- '-- changed\n' >> "$d/KC/Basic.lean"
plant_run "$d"
expect_plant "changed KC/Basic.lean" clean_euler 'pin'

# the pin override is honoured only in a scratch copy: on the real tree a set KC_PIN_BASIC is ignored (the run is accepted, and
# nothing says "pin overridden"), so an exported variable cannot weaken the pin
out=$(KC_PIN_BASIC=0000000000000000000000000000000000000000000000000000000000000000 bash "$HERE/steps/lean.sh" 2>&1); rc=$?
if [ "$rc" -eq 0 ]; then pass "real tree: a set KC_PIN_BASIC is ignored (rc=0)"; else fail "real tree: a set KC_PIN_BASIC is ignored (rc=$rc)"; fi
if printf '%s' "$out" | grep -q 'pin overridden'; then fail "real tree: the run says 'pin overridden'"; else pass "real tree: the run does not say 'pin overridden'"; fi
if [ "$(pyjson "$CAP/results.json" 'import json, sys; print(json.load(open(sys.argv[1])).get("pin_overridden"))' 2>/dev/null)" = False ]; then pass "real tree: results.json pin_overridden is false"; else fail "real tree: results.json pin_overridden is false"; fi

# 2j. a data module must import exactly {Init, KC.Cx}: a `prelude` data module that imports only KC.Cx (no Init of its own)
d=$(newcopy data-prelude)
{ echo prelude; cat "$HERE/KC/Data/Degenerate.lean"; } > "$d/KC/Data/Degenerate.lean"
plant_run "$d"
expect_plant "prelude data module" degenerate_not_wellFormed 'header'

# 2k. (U5, A1) a run whose pin was overridden is never ok: the claims may all be accepted, but results.json says ok false and
# the step exits non-zero. (The override is honoured only in a scratch copy; the plants above assert on claim results.)
d=$(newcopy pin-override-ok)
export KC_PIN_BASIC=$(shasum -a 256 "$d/KC/Basic.lean" | awk '{print $1}')
plant_run "$d"
unset KC_PIN_BASIC
if [ "$(pyjson "$RJ" 'import json, sys; print(json.load(open(sys.argv[1])).get("pin_overridden"))' 2>/dev/null)" = True ]; then pass "pin override: pin_overridden is true"; else fail "pin override: pin_overridden is true"; fi
if [ "$(pyjson "$RJ" 'import json, sys; d = json.load(open(sys.argv[1])); print(all(c["result"] == "accepted" for c in d["claims"]))' 2>/dev/null)" = True ]; then pass "pin override: every claim is still accepted on its own merits"; else fail "pin override: every claim is still accepted on its own merits"; fi
if [ "$(pyjson "$RJ" 'import json, sys; print(json.load(open(sys.argv[1])).get("ok"))' 2>/dev/null)" = False ]; then pass "pin override: results.json ok is false"; else fail "pin override: results.json ok is false"; fi
if [ "$PRC" -ne 0 ]; then pass "pin override: the step exits non-zero (rc=$PRC)"; else fail "pin override: the step exits non-zero (rc=$PRC)"; fi

# 2l. (U5, C) the pin check AFTER the container: a host-side writer changes a pinned file while the container runs. The step must
# refuse ("changed while the container ran"). The writer waits for this run's container to appear (glassbox-kc-lean-<pid>; the
# step's pid is not known in advance, so any glassbox-kc-lean- container started after the writer did), then appends to KC/Cx.lean.
d=$(newcopy pin-during)
(
  n=0
  while [ "$n" -lt 600 ]; do
    if [ -n "$(docker ps -q --filter name=glassbox-kc-lean- 2>/dev/null)" ]; then printf -- '-- changed while the container ran\n' >> "$d/KC/Cx.lean"; exit 0; fi
    sleep 0.2; n=$((n + 1))
  done
) &
writer=$!
plant_run "$d"
wait "$writer" 2>/dev/null
if grep -q 'container exit' "$d/step.out"; then pass "pin during the run: the container ran"; else fail "pin during the run: the container ran (the writer was too late or too early)"; fi
if grep -q 'changed while the container ran' "$d/step.out"; then pass "pin during the run: the step says the pin changed while the container ran"; else fail "pin during the run: the step says the pin changed while the container ran"; fi
expect_plant "pinned file changed during the container run" clean_euler 'changed while the container ran'
# (U5) the guard on that test: with the after-container check deleted (a copy of steps/ whose second `PB=$(pins_bad)` is `PB=`), the
# same writer goes unnoticed: the step accepts. So the plant above is what keeps the check in place.
d=$(newcopy pin-during-mutant)
cp -R "$HERE/steps" "$TMPROOT/mutsteps"
awk '/^PB=\$\(pins_bad\)$/ { n++; if (n == 2) { print "PB="; next } } { print }' "$HERE/steps/lean.sh" > "$TMPROOT/mutsteps/lean.sh"
if [ "$(grep -c '^PB=$' "$TMPROOT/mutsteps/lean.sh")" -eq 1 ]; then pass "pin guard: the after-container check is deleted in the copy"; else fail "pin guard: the mutation did not apply"; fi
(
  n=0
  while [ "$n" -lt 600 ]; do
    if [ -n "$(docker ps -q --filter name=glassbox-kc-lean- 2>/dev/null)" ]; then printf -- '-- changed while the container ran\n' >> "$d/KC/Cx.lean"; exit 0; fi
    sleep 0.2; n=$((n + 1))
  done
) &
writer=$!
SPIKE_DIR=$(cd "$HERE/.." && pwd) KC_LEAN_DIR=$d bash "$TMPROOT/mutsteps/lean.sh" > "$d/step.out" 2>&1; MRC=$?
wait "$writer" 2>/dev/null
if ! cmp -s "$d/KC/Cx.lean" "$HERE/KC/Cx.lean"; then pass "pin guard: the writer changed KC/Cx.lean during the run"; else fail "pin guard: the writer did not change KC/Cx.lean"; fi
if [ "$MRC" -eq 0 ] && ! grep -q 'changed while the container ran' "$d/step.out"; then pass "pin guard: without the after-container check the change goes unnoticed (rc=0)"; else fail "pin guard: the mutant still refused (rc=$MRC)"; fi
# (U5) results.json records `sources`: path (relative to the spike directory) -> sha256 of every KC/*.lean, taken on the host BEFORE
# the container runs. In this plant KC/Cx.lean was changed during the run, so the recorded hash must be that of the unchanged file.
if pyjson "$RJ" '
import hashlib, json, os, sys
d = json.load(open(sys.argv[1]))
s = d["sources"]
want = hashlib.sha256(open(os.path.join("'"$HERE"'", "KC", "Cx.lean"), "rb").read()).hexdigest()
assert s["lean/KC/Cx.lean"] == want, s["lean/KC/Cx.lean"]
assert "lean/KC/Claims.lean" in s and "lean/KC/Data/Clean.lean" in s, sorted(s)
' 2>&1; then pass "sources: the hash is taken before the container runs (the file changed during the run keeps its earlier hash)"; else fail "sources: the hash is taken before the container runs"; fi
if pyjson "$CAP/results.json" '
import hashlib, json, os, sys
d = json.load(open(sys.argv[1]))
s = d["sources"]
root = "'"$HERE"'"
files = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(root, "KC")) for f in fs if f.endswith(".lean"))
assert sorted(s) == sorted("lean/" + os.path.relpath(f, root) for f in files), sorted(s)
for f in files:
    assert s["lean/" + os.path.relpath(f, root)] == hashlib.sha256(open(f, "rb").read()).hexdigest(), f
' 2>&1; then pass "sources: results.json (real tree) names every KC/*.lean with its sha256"; else fail "sources: results.json (real tree) names every KC/*.lean with its sha256"; fi

echo "failures: $fails"
[ "$fails" -eq 0 ]
