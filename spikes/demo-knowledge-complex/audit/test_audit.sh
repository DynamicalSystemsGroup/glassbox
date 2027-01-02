#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U5): the docker-backed plants of route (b) (R10 verified_by). Each plant is a scratch copy of KC/ under
# audit/.scratch.test.*, audited end to end by steps/audit.sh with its own KC_AUDIT_X and KC_AUDIT_REPORT; the committed tree is
# never edited. Reads exit codes and report.json, never Lean's prose. One Lean-heavy process at a time. Bash 3.2 compatible.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
LEANH=$(cd "$HERE/../lean" && pwd)
fails=0
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; fails=$((fails + 1)); }
pyjson() { UV_PYTHON_PREFERENCE=only-managed uv run --no-project --offline python -I -c "$2" "$1"; }
TMPROOT=$(mktemp -d "$HERE/.scratch.test.XXXXXX")
trap 'rm -rf "$TMPROOT"' EXIT
newcopy() { d=$TMPROOT/$1; mkdir -p "$d/lean"; cp -R "$LEANH/KC" "$LEANH/lean-toolchain" "$d/lean/"; echo "$d"; }
edit() { awk "$2" "$1" > "$1.new" && mv "$1.new" "$1"; }
# run_audit DIR [ARGS]: sets ARC and RJ
run_audit() {
  d=$1; shift
  KC_LEAN_DIR=$d/lean KC_AUDIT_X=$d/x KC_AUDIT_REPORT=$d/report.json bash "$HERE/steps/audit.sh" "$@" > "$d/audit.out" 2>&1; ARC=$?
  RJ=$d/report.json
}
# jq-like: field PATH-EXPR (python expression over d)
rget() { pyjson "$RJ" "import json, sys; d = json.load(open(sys.argv[1])); print($1)" 2>/dev/null; }
claim_of() { rget "[c for c in d['claims'] if c['name'] == 'KC.Claims.$1'][0]['$2']"; }
expect_not_established() { # LABEL
  if [ "$ARC" -ne 0 ]; then pass "$1: the audit exits non-zero (rc=$ARC)"; else fail "$1: the audit exits non-zero (rc=$ARC)"; fi
  if [ "$(rget "d['status']")" = "not established" ]; then pass "$1: status is not established"; else fail "$1: status is '$(rget "d['status']")'"; fi
}

# ---- the clean run on a scratch copy: established, both replays accepted
d=$(newcopy clean); run_audit "$d"
if [ "$ARC" -eq 0 ] && [ "$(rget "d['status']")" = established ]; then pass "clean: established (rc=0)"; else fail "clean: established (rc=$ARC): $(tail -5 "$d/audit.out")"; fi
if [ "$(rget "sorted(set(c['route'] + ':' + c['result'] for c in d['claims']))")" = "['b:accepted']" ]; then pass "clean: every claim is route b, accepted"; else fail "clean: every claim is route b, accepted"; fi

# ---- plant: a source declaration edited without a new export fails freshness (no replay runs)
echo "-- a comment appended to KC/Claims.lean after the export was made" >> "$d/lean/KC/Claims.lean"
run_audit "$d"
if [ "$ARC" -eq 3 ]; then pass "stale: exit 3"; else fail "stale: exit 3 (rc=$ARC)"; fi
if [ "$(rget "d['freshness']['fresh']")" = False ]; then pass "stale: report.json freshness.fresh is false"; else fail "stale: freshness.fresh is false"; fi
if [ "$(rget "d['status']")" = "not established" ]; then pass "stale: status is not established"; else fail "stale: status is not established"; fi
if grep -q 'replay container' "$d/audit.out"; then fail "stale: no replay may run"; else pass "stale: no replay ran"; fi
# the run before this one replayed and accepted; none of that may show on the stale report
if [ "$(rget "[(r['result'], r['cause'], r['exit_code']) for r in d['replays']]")" = "[('no result', 'stale export; no replay ran', None), ('no result', 'stale export; no replay ran', None)]" ]; then pass "stale: both replays read no result, cause 'stale export; no replay ran', no exit code"; else fail "stale: the replays still show the previous run: $(rget "d['replays']")"; fi
if [ "$(rget "d['axioms']['ok'], any(c['in_export'] or c['axioms'] or c['type_matches'] for c in d['claims'])")" = "(False, False)" ]; then pass "stale: axioms.ok is false and no claim shows in_export, axioms or type_matches"; else fail "stale: the report still shows the previous run's membership or axioms"; fi
run_audit "$d" --reexport
if [ "$ARC" -eq 0 ]; then pass "stale: --reexport makes a new export and it is established"; else fail "stale: --reexport (rc=$ARC)"; fi

# ---- plant: a claim declaration missing from the export cannot be reported as covering it
d=$(newcopy missing)
edit "$d/lean/KC/Claims.lean" '/^theorem clean_counts / { next } { print }'
run_audit "$d"
expect_not_established "missing claim"
if [ "$(rget "d['membership'].get('KC.Claims.clean_counts')")" != True ]; then pass "missing claim: clean_counts is not reported as a member"; else fail "missing claim: clean_counts reported as a member"; fi
if [ "$(claim_of clean_counts result)" != accepted ] || [ "$(claim_of clean_counts route)" = a ]; then pass "missing claim: clean_counts is not accepted on route b"; else fail "missing claim: clean_counts accepted on route b"; fi

# ---- plant: an axiom outside the list
d=$(newcopy axiom)
edit "$d/lean/KC/Claims.lean" '/^theorem clean_counts / { print "axiom kc_bogus : Counts Data.Clean.cx"; print "theorem clean_counts : Counts Data.Clean.cx := kc_bogus"; next } { print }'
run_audit "$d"
expect_not_established "extra axiom"
if [ "$(rget "[a.endswith('kc_bogus') for a in d['axioms']['outside'].get('KC.Claims.clean_counts', [])]")" = "[True]" ]; then pass "extra axiom: kc_bogus is named outside the list"; else fail "extra axiom: kc_bogus is named outside the list"; fi
if [ "$(claim_of clean_counts route),$(claim_of clean_counts result)" = "b,rejected" ]; then pass "extra axiom: clean_counts is rejected on route b"; else fail "extra axiom: clean_counts is rejected on route b"; fi

# ---- plant: sorry (the axiom sorryAx is outside the list, whatever the kernels say)
d=$(newcopy sorry)
edit "$d/lean/KC/Claims.lean" '/^theorem clean_counts / { print "theorem clean_counts : Counts Data.Clean.cx := sorry"; next } { print }'
run_audit "$d"
expect_not_established "sorry"
if [ "$(rget "'sorryAx' in d['axioms']['outside'].get('KC.Claims.clean_counts', [])")" = True ]; then pass "sorry: sorryAx is named outside the list"; else fail "sorry: sorryAx is named outside the list"; fi
if [ "$(claim_of clean_counts route),$(claim_of clean_counts result)" = "b,rejected" ]; then pass "sorry: clean_counts is rejected on route b"; else fail "sorry: clean_counts is rejected on route b"; fi

# ---- plant: native_decide (it adds Lean.ofReduceBool, which trusts compiled code: outside the list)
d=$(newcopy native)
edit "$d/lean/KC/Claims.lean" '/^theorem clean_counts / { print "theorem clean_counts : Counts Data.Clean.cx := by native_decide"; next } { print }'
run_audit "$d"
expect_not_established "native_decide"
if [ "$(rget "[a for a in d['axioms']['outside'].get('KC.Claims.clean_counts', []) if 'ofReduceBool' in a or 'native' in a]")" != "[]" ]; then pass "native_decide: the reduce-bool axiom is named outside the list"; else fail "native_decide: the reduce-bool axiom is named outside the list: $(rget "d['axioms']['outside']") / $(rget "d['reasons']")"; fi

# ---- plant: an exported statement with a different type
d=$(newcopy different)
edit "$d/lean/KC/Claims.lean" '/^theorem clean_counts / { print "theorem clean_counts : 1 + 1 = 2 := by decide"; next } { print }'
run_audit "$d"
expect_not_established "different type"
if [ "$(rget "d['structural']['KC.Claims.clean_counts']['result']")" = different ]; then pass "different type: structural result is 'different'"; else fail "different type: structural result is 'different'"; fi
if [ "$(claim_of clean_counts route),$(claim_of clean_counts result)" = "b,rejected" ]; then pass "different type: clean_counts is rejected on route b"; else fail "different type: clean_counts is rejected on route b"; fi

# ---- plant: a claim file that declares its own Eq-like forged constants under the library's names (shared declarations differ)
# (covered by the unit tests over exports; a claim file that does so is also refused by route (a)'s header and provenance checks)

# ---- plant: a claim module that imports KCStmts (the trusted reference module). The claim modules' environment must never include
# it: KCStmts is compiled only in the stmts container, so the claims build cannot find it (audit: no export, not established), and
# route (a)'s exact-imports rule refuses the same file (every claim rejected or no result).
d=$(newcopy imports-stmts)
edit "$d/lean/KC/Claims.lean" '/^import KC.Data.Degenerate/ { print; print "import KCStmts"; next } { print }'
mkdir -p "$d/lean/inside"; cp -R "$LEANH/inside/." "$d/lean/inside/"
run_audit "$d"
expect_not_established "claim imports KCStmts"
if [ "$(rget "d['membership']")" = "{}" ] && [ "$(rget "[c['route'] for c in d['claims']]")" = "['a', 'a', 'a', 'a', 'a', 'a', 'a']" ]; then pass "claim imports KCStmts: no export was made, every claim reads route (a) only"; else fail "claim imports KCStmts: no export, route a only"; fi
KC_LEAN_DIR=$d/lean bash "$LEANH/steps/lean.sh" > "$d/lean.out" 2>&1; LRC=$?
n_ok=$(pyjson "$d/lean/captures/results.json" "import json, sys; print(sum(1 for c in json.load(open(sys.argv[1]))['claims'] if c['result'] == 'accepted'))" 2>/dev/null)
if [ "$LRC" -ne 0 ] && [ "$n_ok" = 0 ]; then pass "claim imports KCStmts: route (a) accepts no claim (rc=$LRC)"; else fail "claim imports KCStmts: route (a) accepted $n_ok claims (rc=$LRC)"; fi

# ---- plant: the forged .olean, the P2 case route (a) cannot catch. The claim file runs elaborator code that adds
# KC.Claims.clean_euler to the environment with the kernel check skipped (debug.skipKernelTC), with the proof term True.intro, so
# the compiled .olean holds a declaration whose value does not have its type. Route (a) reads the .olean as data and accepts it.
d=$(newcopy forged)
edit "$d/lean/KC/Claims.lean" '/^theorem clean_euler / { print "open Lean Elab Command in"; print "set_option debug.skipKernelTC true in"; print "run_cmd do"; print "  let ty ← liftTermElabM do"; print "    let e ← Term.elabTerm (← `(KC.euler KC.Data.Clean.cx = 1)) none"; print "    Term.synthesizeSyntheticMVarsNoPostponing"; print "    instantiateMVars e"; print "  liftCoreM <| addDecl (.thmDecl { name := `KC.Claims.clean_euler, levelParams := [], type := ty, value := mkConst ``True.intro })"; next } { print }'
mkdir -p "$d/lean/inside" "$d/lean/steps"; cp -R "$LEANH/inside/." "$d/lean/inside/"
KC_LEAN_DIR=$d/lean bash "$LEANH/steps/lean.sh" > "$d/lean.out" 2>&1; LRC=$?
ra=$(pyjson "$d/lean/captures/results.json" "import json, sys; print([c['result'] for c in json.load(open(sys.argv[1]))['claims'] if c['name'] == 'KC.Claims.clean_euler'][0])" 2>/dev/null)
if [ "$ra" = accepted ]; then pass "forged olean: route (a) ACCEPTS the forged clean_euler (the hole)"; else fail "forged olean: route (a) result is '$ra' (the plant is meant to pass route a)"; fi
run_audit "$d"
expect_not_established "forged olean"
if [ "$(rget "[r['mode'] + ':' + r['result'] for r in d['replays']]")" = "['default:rejected', 'paranoid:rejected']" ]; then pass "forged olean: both replays reject"; else fail "forged olean: both replays reject"; fi
if [ "$(claim_of clean_euler result)" != accepted ]; then pass "forged olean: clean_euler is not accepted"; else fail "forged olean: clean_euler accepted"; fi

echo "failures: $fails"
[ "$fails" -eq 0 ]
