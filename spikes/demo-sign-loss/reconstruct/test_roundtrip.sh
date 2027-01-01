#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U3): test for the `roundtrip` step (R11, R12, R19 rows 1, 5 and 8, and the trust review's blocking 1).
#   usage: test_roundtrip.sh [SECTION ...]   (no argument: every section, in this order)
#   pytest      the compiler (tests/test_compiler.py) and the preconditions and verdict logic (tests/test_preconditions.py).
#   real        the real run into a scratch out dir (never the shared out/): exit 0; five theorems accepted with axioms inside the
#               allowlist; the greps on Roundtrip.lean, each also shown FAILing on a broken file; nothing in lean/ imports the
#               generated file; the run is reproducible.
#   plants      each run in the container, one at a time (the driver waits for any other glassbox-wp23-* container and holds a lock):
#                 a. R19 row 1: a compiler copy that emits x for Abs(x) -> exit non-zero, abs_semantics rejected, -3 refutation accepted
#                 b. a compiler copy that drops Mul(-1, .) ; a compiler copy that emits Real.sqrt for Pow(., 2) -> rejected by Lean
#                 c. a resealed record whose tree says Eq(sqrt(x**2), x) (hash intact) -> compiles, Lean REJECTS the round trip
#                 d. the imported side retyped wrong / retyped right -> caught by Lean's resolves check / by the reference check
#                 e. a planted `axiom cheat : False` used in the proof -> rejected (axiom outside the allowlist)
#                 f. a 1 s timeout; a SIMULATED exit 137 (tests the judge, not a killed container); a missing image -> no result
#   refusals    preconditions through the CLI: refused before compiling, named, nothing written; an unsupported relation -> exit 4.
#   injection   the trust review's blocking 1: the reviewer's injection record (a record string that is Lean text, resealed); a file
#               with forged axioms JSON logged from a non-command line; wrong declaration, a hypothesis, a non-hex record_sha256.
# Bash 3.2 compatible. Temporary plants live in reconstruct/.build and are removed at the end.
set -u
unset PYTHONDONTWRITEBYTECODE
HERE=$(cd "$(dirname "$0")" && pwd)
SPIKE_DIR=$(cd "$HERE/.." && pwd)
export SPIKE_DIR
export REPO_ROOT=$(cd "$SPIKE_DIR/../.." && pwd)
export IMAGE=glassbox-skeleton CACHE_VOLUME=glassbox-skeleton-mathlib
export UV_PYTHON_PREFERENCE=only-managed
W=$HERE/.build/plants
R=$W/real/out
SECTIONS="$*"
fails=0
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; fails=$((fails + 1)); }
want() { [ -z "$SECTIONS" ] && return 0; case " $SECTIONS " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }
pyrun() { uv run --offline --project "$SPIKE_DIR" python -I "$@"; }
# pj FILE EXPR: EXPR (written in this file) sees the parsed JSON as r. The eval runs only expressions written in this test file,
# on JSON this harness produced; nothing external reaches it.
pj() { pyrun -c 'import json,sys; r=json.load(open(sys.argv[1])); print(eval(sys.argv[2]))' "$1" "$2" 2>&1; }
mk() { pyrun "$HERE/tests/make_plants.py" "$@"; }
res() { pj "$W/$1/out/roundtrip.json" "[t['result'] for t in r['theorems'] if t['name']=='$2'][0]"; }
# rt NAME PY [ARGS...]: run the step on a planted input; sets RC and LOG; output in $W/NAME/out (a scratch dir, never out/)
rt() {
  name=$1; py=$2; shift 2
  mkdir -p "$W/$name/out"
  LOG=$(ROUNDTRIP_PY=$py bash "$HERE/steps/roundtrip.sh" --out-dir "$W/$name/out" "$@" 2>&1); RC=$?
  echo "--- plant $name: exit $RC"; printf '%s\n' "$LOG" | sed 's/^/    /' | tail -8
}
expect() { if [ "$2" = "yes" ]; then pass "$1"; else fail "$1"; fi; }
eq() { [ "$1" = "$2" ] && echo yes || echo no; }
startswith() { case "$1" in "$2"*) echo yes ;; *) echo no ;; esac; }
# the greps of the real run, as functions so that a broken file can be shown failing them
lint_one_import() { [ "$(grep -c '^import ' "$1")" = 1 ] && grep -q '^import Mathlib.Analysis.Real.Sqrt$' "$1"; }
lint_no_literal() { ! grep -qF 'Real.sqrt (x ^ 2) = |x|' "$1"; }
lint_no_weakening() { ! grep -Eq 'sorry|native_decide|decide := true|set_option|axiom ' "$1"; }
yn() { if "$@"; then echo yes; else echo no; fi; }
# the honest generated file: the real run's, or (when that section was not run) the committed evidence
source_lean() { if [ -f "$R/Roundtrip.lean" ]; then echo "$R/Roundtrip.lean"; else echo "$HERE/out/Roundtrip.lean"; fi; }

rm -rf "$W"; mkdir -p "$W"

# ---- pytest
if want pytest; then
echo "== pytest"
pt=$(uv run --offline --project "$SPIKE_DIR" pytest "$HERE/tests" -q 2>&1); prc=$?
printf '%s\n' "$pt" | tail -3 | sed 's/^/    /'
expect "pytest (compiler, preconditions, verdict logic) passes" "$(eq "$prc" 0)"
fi

# ---- the real run
if want real; then
echo "== real"
mkdir -p "$R"
first=$(bash "$SPIKE_DIR/run.sh" roundtrip --out-dir "$R" 2>&1); rc=$?
printf '%s\n' "$first" | sed 's/^/    /'
expect "run.sh roundtrip exits 0" "$(eq "$rc" 0)"
cp "$R/Roundtrip.lean" "$W/first.lean"
expect "overall pass" "$(eq "$(pj "$R/roundtrip.json" "r['overall']")" pass)"
expect "five theorems, all accepted" "$(eq "$(pj "$R/roundtrip.json" "[t['result'] for t in r['theorems']]")" "['accepted', 'accepted', 'accepted', 'accepted', 'accepted']")"
expect "axioms inside the allowlist for every theorem" "$(eq "$(pj "$R/roundtrip.json" "all(set(t['axioms']) <= set(r['allowed_axioms']) for t in r['theorems'])")" True)"
expect "route a, exit code 0 and a command recorded per theorem" "$(eq "$(pj "$R/roundtrip.json" "all(t['route']=='a' and t['exit_code']==0 and 'docker run --rm' in t['command'] and '--network none' in t['command'] for t in r['theorems'])")" True)"
expect "two processes: an axioms run in its own container per theorem, exit 0, and Roundtrip.lean itself has no #axioms_json" "$(eq "$(pj "$R/roundtrip.json" "all(t['axioms_exit_code']==0 and 'inside/roundtrip.sh axioms' in t['axioms_command'] and t['axioms_command'] != t['command'] for t in r['theorems'])")$(grep -c axioms_json "$R/Roundtrip.lean")" "True0")"
expect "lean version and mathlib rev read from the container" "$(eq "$(pj "$R/roundtrip.json" "('4.37.0' in r['lean_version'], len(r['mathlib_rev']))")" "(True, 40)")"
expect "generated statement recorded and equal to the expected string" "$(eq "$(pj "$R/roundtrip.json" "r['generated_statement']")" "def reconstructed (x : ℝ) : Prop := Real.sqrt (x ^ 2) = (if 0 ≤ x then x else -x)")"
expect "input record id and hash recorded (in the JSON only)" "$(eq "$(pj "$R/roundtrip.json" "(r['input']['reflection_id'], r['input']['record_sha256'])")" "('reflect:Real.sqrt_sq_eq_abs:5bf91daef57e6931', '376dd82a979294c617a1c1961c49005efa362d860794b820052843773668ed82')")"
expect "no field of the record is in Roundtrip.lean (id, hash)" "$(yn sh -c '! grep -qF -e "reflect:Real.sqrt_sq_eq_abs" -e 376dd82a979294c617a1c1961c49005efa362d860794b820052843773668ed82 "$1"' x "$R/Roundtrip.lean")"
expect "caveat: what is not shown, route (b) is U7's, the validation sentence and the P2 phrases" "$(eq "$(pj "$R/roundtrip.json" "all(p in r['caveat'] for p in ('not show', \"U7's\", 'No record string enters the generated Lean file unvalidated', 'can write \`/work/out\` (P2)', 'the axiom inventory runs in a separate process that imports the compiled module and elaborates no generated or record text', 'can still have been forged by elaborator code in the first process (P2)',\"the operator check is the compiler's Abs rule at Abs(x)\"))")" True)"
expect "lint: no literal 'Real.sqrt (x ^ 2) = |x|' in Roundtrip.lean" "$(yn lint_no_literal "$R/Roundtrip.lean")"
expect "lint: Roundtrip.lean has exactly one import, Mathlib.Analysis.Real.Sqrt" "$(yn lint_one_import "$R/Roundtrip.lean")"
expect "lint: no sorry, native_decide, decide := true, set_option or axiom in Roundtrip.lean" "$(yn lint_no_weakening "$R/Roundtrip.lean")"
expect "the imported side is the reference: one 'def imported', by type_of%" "$(eq "$(grep -c 'def imported (x : ℝ) : Prop := type_of% (Real.sqrt_sq_eq_abs x)' "$R/Roundtrip.lean")" 1)"
if grep -rlE 'Roundtrip|reconstruct' "$SPIKE_DIR/lean" --include='*.lean' --include='*.toml' >/dev/null 2>&1; then fail "no file under lean/ imports or names the generated file"; else pass "no file under lean/ imports or names the generated file (B6)"; fi
# the greps, shown FAILing on a broken file (second import / sorry / retyped literal)
mk file-lint-import "$W/lint-import" "$R/Roundtrip.lean"; mk file-lint-sorry "$W/lint-sorry" "$R/Roundtrip.lean"; mk file-lint-literal "$W/lint-literal" "$R/Roundtrip.lean"
expect "lint plant: a second import FAILs the one-import check" "$(eq "$(yn lint_one_import "$W/lint-import/Planted.lean")" no)"
expect "lint plant: a sorry FAILs the no-weakening check" "$(eq "$(yn lint_no_weakening "$W/lint-sorry/Planted.lean")" no)"
expect "lint plant: a retyped literal FAILs the no-literal check" "$(eq "$(yn lint_no_literal "$W/lint-literal/Planted.lean")" no)"
mkdir -p "$W/real2/out"
second=$(bash "$SPIKE_DIR/run.sh" roundtrip --out-dir "$W/real2/out" 2>&1); rc2=$?
expect "second run exits 0 and regenerates the same Roundtrip.lean" "$(eq "$rc2:$(cmp -s "$W/first.lean" "$W/real2/out/Roundtrip.lean" && echo same)" "0:same")"
fi

# ---- plants
if want plants; then
echo "== plants"
SRC=$(source_lean)
# a. R19 row 1
mk compiler-abs-as-x "$W/abs-as-x" && rt abs-as-x "$W/abs-as-x/recon/roundtrip.py"
expect "R19 row 1: Abs(x) -> x makes the run exit non-zero" "$([ "$RC" -ne 0 ] && echo yes || echo no)"
expect "R19 row 1: the mutated compiler emitted x for Abs(x) (the generated file says so)" "$(grep -q 'theorem abs_semantics : ∀ x : ℝ, |x| = x :=' "$W/abs-as-x/out/Roundtrip.lean" && echo yes || echo no)"
expect "R19 row 1: the operator check (abs_semantics) is rejected" "$(eq "$(res abs-as-x abs_semantics)" rejected)"
expect "R19 row 1: exit code 1 and overall 'fail' (the verdict is the first compile's rejection set)" "$(eq "$RC:$(pj "$W/abs-as-x/out/roundtrip.json" "r['overall']")" "1:fail")"
expect "R19 row 1: the rejected set is exactly abs_semantics and roundtrip, each named" "$(eq "$(pj "$W/abs-as-x/out/roundtrip.json" "sorted(t['name'] for t in r['theorems'] if t['result'].startswith('rejected'))")" "['abs_semantics', 'roundtrip']")"
expect "R19 row 1: the -3 refutation still holds (accepted)" "$(eq "$(res abs-as-x broken_mapping_refuted)" accepted)"
expect "R19 row 1: the general refutation of |x| = x still holds (accepted)" "$(eq "$(res abs-as-x broken_mapping_not_general)" accepted)"
# b. dropped neg, sqrt for pow
mk compiler-drop-neg "$W/drop-neg" && rt drop-neg "$W/drop-neg/recon/roundtrip.py"
expect "dropping Mul(-1, .) is rejected by Lean (exit 1, roundtrip rejected)" "$(eq "$RC:$(res drop-neg roundtrip)" "1:rejected")"
mk compiler-sqrt-for-pow "$W/sqrt-for-pow" && rt sqrt-for-pow "$W/sqrt-for-pow/recon/roundtrip.py"
expect "Real.sqrt for Pow(., 2) is rejected by Lean (exit 1, roundtrip rejected)" "$(eq "$RC:$(res sqrt-for-pow roundtrip)" "1:rejected")"
# c. a record that lies with an intact hash
mk record-lying "$W/lying" && rt lying "$SPIKE_DIR/reconstruct/roundtrip.py" --record "$W/lying/reflection.json"
expect "a resealed lying record compiles (statement ... = x)" "$(eq "$(pj "$W/lying/out/roundtrip.json" "r['generated_statement']")" "def reconstructed (x : ℝ) : Prop := Real.sqrt (x ^ 2) = x")"
expect "and Lean REJECTS the round trip (exit 1, roundtrip rejected)" "$(eq "$RC:$(res lying roundtrip)" "1:rejected")"
expect "the operator check on the same run is still accepted (the compiler was right; the record lied)" "$(eq "$(res lying abs_semantics)" accepted)"
# d. the imported side retyped
mk file-retyped-wrong "$W/retyped-wrong" "$SRC" && rt retyped-wrong "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/retyped-wrong/Planted.lean"
expect "imported side retyped WRONG: Lean rejects the resolves check (imported_resolves rejected)" "$(eq "$(res retyped-wrong imported_resolves)" rejected)"
expect "imported side retyped WRONG: exit 1 and the reference check fails" "$(eq "$RC:$(pj "$W/retyped-wrong/out/roundtrip.json" "r['imported_side_check']['ok']")" "1:False")"
mk file-retyped-right "$W/retyped-right" "$SRC" && rt retyped-right "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/retyped-right/Planted.lean"
expect "imported side retyped CORRECTLY: Lean accepts every theorem" "$(eq "$(pj "$W/retyped-right/out/roundtrip.json" "[t['result'] for t in r['theorems']]")" "['accepted', 'accepted', 'accepted', 'accepted', 'accepted']")"
expect "imported side retyped CORRECTLY: the reference check still fails the run (exit 1)" "$(eq "$RC:$(pj "$W/retyped-right/out/roundtrip.json" "r['imported_side_check']['ok']")" "1:False")"
# e. an extra axiom
mk file-cheat "$W/cheat" "$SRC" && rt cheat "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/cheat/Planted.lean"
expect "planted axiom cheat used in the proof: rejected (axiom outside the allowlist: cheat)" "$(eq "$(res cheat roundtrip)" "rejected (axiom outside the allowlist: cheat)")"
expect "planted axiom: exit 1, the other theorems unaffected" "$(eq "$RC:$(res cheat abs_semantics)" "1:accepted")"
# f. no result
rt timeout "$SPIKE_DIR/reconstruct/roundtrip.py" --timeout 1
expect "1 s timeout: every theorem 'no result (timeout after 1 s)', exit 5" "$(eq "$RC:$(pj "$W/timeout/out/roundtrip.json" "sorted(set(t['result'] for t in r['theorems']))")" "5:['no result (timeout after 1 s)']")"
mk crash "$W/crash" && rt crash "$W/crash/recon/roundtrip.py"
expect "SIMULATED Lean exit 137 (tests the judge, not a killed container): no result (Lean exited 137 ...), never accepted, exit 5" "$(eq "$RC:$(startswith "$(res crash roundtrip)" 'no result (Lean exited 137')" "5:yes")"
mkdir -p "$W/noimage/out"
LOG=$(IMAGE=glassbox-no-such-image-wp23 bash "$HERE/steps/roundtrip.sh" --out-dir "$W/noimage/out" 2>&1); RC=$?
echo "--- plant noimage: exit $RC"; printf '%s\n' "$LOG" | sed 's/^/    /' | tail -4
expect "missing image (nothing pulled, --pull never): no result (container failed ...), exit 5" "$(eq "$RC:$(startswith "$(res noimage roundtrip)" 'no result (container failed')" "5:yes")"
fi

# ---- refusals through the CLI
if want refusals; then
echo "== refusals"
for kind in record-origin:origin-not-pinned-mathlib record-outside:outside-modules-not-reflect record-count:sidecar-count-mismatch sidecar-edit:sidecar-hash-mismatch; do
  k=${kind%%:*}; want_=${kind##*:}
  mk "$k" "$W/$k" && LOG=$(bash "$HERE/steps/roundtrip.sh" --record "$W/$k/reflection.json" --out-dir "$W/$k/out" 2>&1); RC=$?
  echo "--- plant $k: exit $RC: $LOG"
  expect "$k refused with '$want_' before compiling (exit 3, nothing written)" "$(eq "$RC:$(printf '%s' "$LOG" | grep -c "refused: $want_"):$(ls "$W/$k/out" 2>/dev/null | wc -l | tr -d ' ')" "3:1:0")"
done
mk record-ge "$W/ge" && LOG=$(bash "$HERE/steps/roundtrip.sh" --record "$W/ge/reflection.json" --out-dir "$W/ge/out" 2>&1); RC=$?
echo "--- plant ge: exit $RC: $LOG"
expect "an unsupported relation (Ge) gives exit 4, names GreaterThan, writes no Lean text" "$(eq "$RC:$(printf '%s' "$LOG" | grep -c 'unsupported node GreaterThan'):$(ls "$W/ge/out" 2>/dev/null | wc -l | tr -d ' ')" "4:1:0")"
fi

# ---- the trust review's blocking 1
if want injection; then
echo "== injection"
SRC=$(source_lean)
# P1: the reviewer's record: a resealed lying record whose reflection_id is Lean text that forges every axioms line and exits 0
mk record-inject "$W/inject" && rt inject "$SPIKE_DIR/reconstruct/roundtrip.py" --record "$W/inject/reflection.json"
expect "P1: the injection record is not a pass (exit non-zero)" "$([ "$RC" -ne 0 ] && echo yes || echo no)"
if [ -f "$W/inject/out/Roundtrip.lean" ]; then
  expect "P1: the generated file has no injected text (no #eval, one import, no id)" "$(yn sh -c '! grep -q -e "#eval" -e "IO.Process.exit" -e "r -/" "$1" && [ "$(grep -c "^import " "$1")" = 1 ]' x "$W/inject/out/Roundtrip.lean")"
  expect "P1: Lean rejects the lying round trip (roundtrip rejected)" "$(eq "$(res inject roundtrip)" rejected)"
else
  expect "P1: the injection record was refused before a file was written" "$(eq "$RC" 3)"
fi
# P2: the proof uses a planted axiom, and the file forges a correctly formatted axioms line for every theorem
mk file-eval-forge "$W/evalforge" "$SRC" && rt evalforge "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/evalforge/Planted.lean"
expect "P2: an #eval printing forged axioms lines does not hide the axiom: roundtrip rejected (axiom outside the allowlist: cheat), exit 1" "$(eq "$RC:$(res evalforge roundtrip)" "1:rejected (axiom outside the allowlist: cheat)")"
# P2b: forged lines and an early IO.Process.exit 0 before the real check
mk file-early-exit "$W/earlyexit" "$SRC" && rt earlyexit "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/earlyexit/Planted.lean"
expect "P2b: an early exit 0 after forged lines: no theorem accepted, exit 5 (no result)" "$(eq "$RC:$(pj "$W/earlyexit/out/roundtrip.json" "all(t['result'].startswith('no result') for t in r['theorems'])")" "5:True")"
# P3: wrong declaration, a hypothesis, a non-hex record_sha256: refused before compiling
for kind in record-decl:declaration-not-sqrt-sq-eq-abs record-hyp:hypotheses-not-empty record-sha:record-sha256-malformed; do
  k=${kind%%:*}; want_=${kind##*:}
  mk "$k" "$W/$k" && LOG=$(bash "$HERE/steps/roundtrip.sh" --record "$W/$k/reflection.json" --out-dir "$W/$k/out" 2>&1); RC=$?
  echo "--- plant $k: exit $RC: $(printf '%s' "$LOG" | tail -1)"
  expect "P3: $k refused with '$want_' before compiling (exit 3, nothing written)" "$(eq "$RC:$(printf '%s' "$LOG" | grep -c "refused: $want_"):$(ls "$W/$k/out" 2>/dev/null | wc -l | tr -d ' ')" "3:1:0")"
done
fi

# ---- hardening: a planted module cannot make the host write or delete through a symlink in the mounted directory
if want hardening; then
echo "== hardening"
SRC=$(source_lean)
sent_state() { (cd "$W/$1/sentinel" && shasum -a 256 * | shasum -a 256 && ls -A | wc -l | tr -d ' ') 2>&1; }
for k in symlink symlink-salvage; do
  mk "file-$k" "$W/$k" "$SRC"
  before=$(sent_state "$k")
  touch "$W/$k.stamp"; sleep 1
  rt "$k" "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/$k/Planted.lean"
  after=$(sent_state "$k")
  expect "symlink plant ($k): the sentinel files beside the run are byte-identical after the run (nothing written through a link)" "$(eq "$before" "$after")"
  leaked=$(find "$HERE" \( -path "$HERE/.build" -o -name __pycache__ \) -prune -o -newer "$W/$k.stamp" -type f -print | head -3)
  expect "symlink plant ($k): nothing outside reconstruct/.build changed during the run" "$([ -z "$leaked" ] && echo yes || echo no)"
  expect "symlink plant ($k): the run is not a verdict (overall 'planted (not a verdict)')" "$(eq "$(pj "$W/$k/out/roundtrip.json" "r['overall']")" "planted (not a verdict)")"
done
expect "symlink plant (symlink-salvage): the salvage stage really ran (some theorem has stage salvage)" "$(eq "$(pj "$W/symlink-salvage/out/roundtrip.json" "any(t['stage']=='salvage' for t in r['theorems'])")" True)"
fi

# ---- narrow trust check: the mounts, and the version text
if want hardening2; then
echo "== hardening2"
SRC=$(source_lean)
mk file-probe-mounts "$W/probe" "$SRC" && rt probe "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/probe/Planted.lean"
p1=$(grep -o 'PROBE1[^"]*' "$W/probe/out/lean1.jsonl" 2>/dev/null | head -1)
p2=$(grep -o 'PROBE2.*' "$W/probe/out/lean2.jsonl" 2>/dev/null | head -1)
echo "    process 1 saw: $p1"; echo "    process 2 saw: $p2"
has() { case "$1" in *"$2"*) echo yes ;; *) echo no ;; esac; }
expect "mount probe, process 1: /work/reconstruct/out is absent (the real out/ is not mounted)" "$(has "$p1" '/work/reconstruct/out: ABSENT')"
expect "mount probe, process 1: /work/reconstruct/.build is absent (no other stage's scratch is visible)" "$(has "$p1" '/work/reconstruct/.build: ABSENT')"
expect "mount probe, process 1: /work/reconstruct/tests is absent, inside is present" "$(eq "$(has "$p1" '/work/reconstruct/tests: ABSENT')$(has "$p1" '/work/reconstruct: #[inside]')" yesyes)"
expect "mount probe, process 2: /work/reconstruct/out is absent" "$(has "$p2" '/work/reconstruct/out: ABSENT')"
expect "mount probe, process 2: /work/reconstruct/.build is absent (process 1's scratch is not visible)" "$(has "$p2" '/work/reconstruct/.build: ABSENT')"
# a forged version text must not reach roundtrip.json, and must not mask a real rejection
mk file-forged-version "$W/fv" "$SRC" && rt fv "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/fv/Planted.lean"
expect "forged version: every theorem is 'no result (version mismatch ...)', exit 5" "$(eq "$RC:$(pj "$W/fv/out/roundtrip.json" "all(t['result'].startswith('no result (version mismatch') for t in r['theorems'])")" "5:True")"
expect "forged version: the forged text is not in roundtrip.json's lean_version or mathlib_rev" "$(eq "$(pj "$W/fv/out/roundtrip.json" "'FORGED' not in str(r['lean_version']) + str(r['mathlib_rev'])")" True)"
mk file-forged-version-rejected "$W/fvr" "$SRC" && rt fvr "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/fvr/Planted.lean"
expect "forged version plus a real rejection: roundtrip stays rejected, exit 1 (fail, not no result)" "$(eq "$RC:$(res fvr roundtrip)" "1:rejected")"
expect "forged version plus a real rejection: the others read 'no result (version mismatch ...)'" "$(eq "$(pj "$W/fvr/out/roundtrip.json" "sorted(set(t['result'].split(':')[0] for t in r['theorems'] if t['name'] != 'roundtrip'))")" "['no result (version mismatch']")"
fi

# ---- a killed container is gone before its scratch is read
if want kill; then
echo "== kill"
mk hang "$W/hang" && ROUNDTRIP_GRACE=2 rt hang "$W/hang/recon/roundtrip.py" --timeout 1
expect "host timeout: no result (container exceeded ... and was killed), exit 5" "$(eq "$RC:$(pj "$W/hang/out/roundtrip.json" "all(t['result'].startswith('no result (container exceeded') for t in r['theorems'])")" "5:True")"
expect "host timeout: the killed container is gone when the driver returns" "$(eq "$(docker ps -a --filter name=glassbox-wp23-roundtrip- --format '{{.Names}}' | wc -l | tr -d ' ')" 0)"
expect "host timeout: no stage scratch directory is left in .build" "$(eq "$(ls "$HERE/.build" | grep -c '^stage-')" 0)"
fi

# ---- P2 demonstration: a planted file is never a verdict
if want demo; then
echo "== demo"
SRC=$(source_lean)
mk file-init-forge "$W/initforge" "$SRC" && rt initforge "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/initforge/Planted.lean"
expect "P2 demonstration: code inside the compiled module can forge the axiom inventory; closed only by U7 (the forge works: every theorem reads accepted)" "$(eq "$(pj "$W/initforge/out/roundtrip.json" "[t['result'] for t in r['theorems']]")" "['accepted', 'accepted', 'accepted', 'accepted', 'accepted']")"
expect "P2 demonstration: ... yet a planted file is not a pass (exit non-zero, overall 'planted (not a verdict)')" "$(eq "$([ "$RC" -ne 0 ] && echo nonzero):$(pj "$W/initforge/out/roundtrip.json" "r['overall']")" "nonzero:planted (not a verdict)")"
mk file-retyped-right "$W/plantedok" "$SRC" && rt plantedok "$SPIKE_DIR/reconstruct/roundtrip.py" --lean-file "$W/plantedok/Planted.lean"
expect "a planted file always carries overall 'planted (not a verdict)'" "$(eq "$(pj "$W/plantedok/out/roundtrip.json" "r['overall']")" "planted (not a verdict)")"
fi

rm -rf "$W"
echo
if [ "$fails" -eq 0 ]; then echo "ALL PASS"; exit 0; else echo "$fails FAILED"; exit 1; fi
