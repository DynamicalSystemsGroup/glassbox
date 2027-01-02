#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U2): test for the `reflect` step (R6, R8). Written before the reflector.
#   1. steps/reflect.sh exits 0 twice and the two runs give byte-identical records (same SHA-256 for every file).
#   2. reflection.json has the fields of R6 and R8 (name, pin, variables, quantification, hypotheses, relation as a tree,
#      SymPy string, three semantic attachments, id and version, SHA-256 of the captured type text, trust note).
#   3. the recorded SHA-256 is the SHA-256 of the recorded type text, recomputed here with sha256sum, not by the reflector.
#   4. magnitude.json reflects the same relation; the four fixtures give `unsupported` with the construct named, and the
#      sqrt of a non-square gives the zero-on-negatives reason.
#   5. no model client in reflect/ (import scan over the Lean and shell sources too).
# Runs Lean once per step run, in turn (one process at a time). Bash 3.2 compatible.
set -u
unset PYTHONDONTWRITEBYTECODE
HERE=$(cd "$(dirname "$0")" && pwd)
SPIKE_DIR=$(cd "$HERE/.." && pwd)
export SPIKE_DIR
export REPO_ROOT=$(cd "$SPIKE_DIR/../.." && pwd)
export IMAGE=glassbox-skeleton CACHE_VOLUME=glassbox-skeleton-mathlib
export UV_PYTHON_PREFERENCE=only-managed
OUT=$HERE/out
fails=0
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; fails=$((fails + 1)); }
has() { grep -qF -- "$2" "$1" 2>/dev/null; }
# jq-free JSON access through the uv-managed interpreter: pj FILE EXPR (EXPR sees the parsed record as r).
# The eval runs only expressions written in this test file, on records this test produced; nothing external reaches it.
pj() { uv run --offline --project "$SPIKE_DIR" python -I -c 'import json,sys; r=json.load(open(sys.argv[1])); print(eval(sys.argv[2]))' "$1" "$2" 2>&1; }

FILES="reflection.json magnitude.json cancellation.json unsupported-sqrt-shift.json unsupported-exp.json unsupported-exists.json unsupported-nat.json unsupported-bad-mul.json unsupported-bad-pow-sqrt.json unsupported-bad-abs.json unsupported-bad-le.json unsupported-shadow.json unsupported-subscript.json unsupported-poison-t1.json unsupported-poison-t2.json unsupported-poison-t3.json unsupported-poison-t5.json unsupported-poison-loc1.json origin-mathlib-evil.json reflection.modules.txt"

# ---- 1. two runs, identical records
rm -rf "$OUT"
out1=$(bash "$HERE/steps/reflect.sh" 2>&1); rc1=$?
if [ "$rc1" -eq 0 ]; then pass "reflect.sh exits 0 (first run)"; else fail "reflect.sh exits 0 (first run, rc=$rc1): $(printf '%s' "$out1" | tail -5)"; fi
first=$(cd "$OUT" 2>/dev/null && for f in $FILES; do sha256sum "$f"; done 2>&1)
out2=$(bash "$HERE/steps/reflect.sh" 2>&1); rc2=$?
if [ "$rc2" -eq 0 ]; then pass "reflect.sh exits 0 (second run)"; else fail "reflect.sh exits 0 (second run, rc=$rc2): $(printf '%s' "$out2" | tail -5)"; fi
second=$(cd "$OUT" 2>/dev/null && for f in $FILES; do sha256sum "$f"; done 2>&1)
if [ -n "$first" ] && [ "$first" = "$second" ] && ! printf '%s' "$first" | grep -q 'No such file'; then
  pass "two runs give byte-identical records (same SHA-256 for all twenty files)"
  printf '%s\n' "$first" | sed 's/^/  /'
else fail "two runs give byte-identical records"; fi
for f in $FILES; do
  if [ -s "$OUT/$f" ]; then pass "out/$f written"; else fail "out/$f written"; fi
done

# ---- 2. the fields of the primary record
R=$OUT/reflection.json
chk() { # chk DESCRIPTION EXPR EXPECTED
  got=$(pj "$R" "$2")
  if [ "$got" = "$3" ]; then pass "$1"; else fail "$1 (got: $got; expected: $3)"; fi
}
chk "declaration name" 'r["declaration"]' "Real.sqrt_sq_eq_abs"
chk "source pin: the Mathlib revision is read, 40 hex digits" 'len(r["source_pin"]["mathlib_rev"]) == 40 and all(c in "0123456789abcdef" for c in r["source_pin"]["mathlib_rev"])' "True"
chk "source pin: module and Lean version" '(r["source_pin"]["module"], r["source_pin"]["lean_version"])' "('Mathlib.Analysis.Real.Sqrt', '4.37.0')"
chk "variables with domains" '[(v["name"], v["domain"]) for v in r["variables"]]' "[('x', 'Real')]"
chk "quantification is forall" 'r["quantification"]' "forall"
chk "hypotheses are none" 'r["hypotheses"]' "[]"
chk "relation is a tree: Eq(sqrt(pow(x, 2)), abs(x))" '(r["relation"]["op"], r["relation"]["args"][0]["op"], r["relation"]["args"][0]["args"][0]["op"], r["relation"]["args"][1]["op"])' "('Eq', 'sqrt', 'pow', 'abs')"
chk "pow exponent is the numeral 2" 'r["relation"]["args"][0]["args"][0]["args"][1] == {"op": "num", "value": 2}' "True"
chk "SymPy string for the loader" 'r["sympy"]' "Eq(sqrt(x**2), Abs(x))"
chk "attachments are not empty and name the three items" 'sorted(a["id"] for a in r["attachments"])' "['nonneg-root-convention', 'radicand-scope', 'real-domain']"
chk "reflection id and version present" 'bool(r["reflection_id"]) and bool(r["reflection_version"])' "True"
chk "primary trust note: no claim file loaded, fixed named instances, unkeyed self-hash, no proof status" '[s in r["trust"] for s in ("loaded no claim file", "fixed named Mathlib or Lean core instances", "not whatever instance synthesis finds", "unkeyed self-hash (integrity, not authenticity)", "carries no proof status")]' "[True, True, True, True, True]"
chk "primary trust note does not claim to share the claim file's process" '"shares the process with the claim file" in r["trust"]' "False"
chk "origin of a Mathlib constant" 'r["origin"]' "pinned Mathlib"
chk "record_sha256 recomputed outside Lean (sorted keys, compact, UTF-8)" 'r["record_sha256"] == __import__("hashlib").sha256(__import__("json").dumps({k: v for k, v in r.items() if k != "record_sha256"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()' "True"
# the inputs of the primary reflection: the modules its environment loaded
chk "primary: loaded modules outside core/Mathlib are exactly the reflector" 'r["loaded_modules_outside_core_mathlib"]' "['Reflect']"
chk "primary: loaded_modules_sha256 is the SHA-256 of the newline-joined sorted list in the sidecar" 'r["loaded_modules_sha256"] == __import__("hashlib").sha256(open("'"$OUT"'/reflection.modules.txt", encoding="utf-8").read().rstrip("\n").encode()).hexdigest()' "True"
chk "primary: the sidecar is sorted, has loaded_modules_count lines, names the reflector and Mathlib.Analysis.Real.Sqrt" '(lambda L: L == sorted(L) and len(L) == r["loaded_modules_count"] and "Reflect" in L and "Mathlib.Analysis.Real.Sqrt" in L and not any(m.startswith(("SignLoss", "Fixtures", "PoisonFixtures")) for m in L))(open("'"$OUT"'/reflection.modules.txt", encoding="utf-8").read().split("\n")[:-1])' "True"
chk "type_text printed with universes and full names" '"@Eq.{1} Real" in r["type_text"]' "True"
chk "no timestamp or path in the record" 'any(k in r for k in ("timestamp","time","date","path"))' "False"
# the attachments' words
for w in "0 on negative" "nonnegative root" "Real numbers"; do
  if has "$R" "$w"; then pass "attachments say: $w"; else fail "attachments say: $w"; fi
done

# ---- 3. the hash is of the text, recomputed outside the reflector
pj "$R" 'r["type_text"]' > "$OUT/.type_text.tmp"
want=$(pj "$R" 'r["type_sha256"]')
# pj's print adds a newline the text does not have
got=$(printf '%s' "$(cat "$OUT/.type_text.tmp")" | sha256sum | awk '{print $1}')
rm -f "$OUT/.type_text.tmp"
if [ -n "$want" ] && [ "$want" = "$got" ]; then pass "type_sha256 is the SHA-256 of type_text (recomputed with sha256sum)"; else fail "type_sha256 is the SHA-256 of type_text (recorded $want, recomputed $got)"; fi

# ---- 4. magnitude, cancellation and the unsupported fixtures
M=$OUT/magnitude.json
if [ "$(pj "$M" 'r["declaration"]')" = "magnitude" ] && [ "$(pj "$M" 'r["sympy"]')" = "Eq(sqrt(x**2), Abs(x))" ]; then pass "magnitude.json: same relation"; else fail "magnitude.json: same relation"; fi
C=$OUT/cancellation.json
if [ "$(pj "$C" 'r["hypotheses"][0]["sympy"]')" = "Le(0, x)" ] && [ "$(pj "$C" 'r["sympy"]')" = "Eq(sqrt(x**2), x)" ]; then pass "cancellation.json: hypothesis 0 <= x carried"; else fail "cancellation.json: hypothesis 0 <= x carried"; fi

u() { # u FILE CONSTRUCT REASON-WORD
  f=$OUT/$1
  if [ "$(pj "$f" 'r.get("unsupported")')" = "$2" ]; then pass "$1: unsupported names $2"; else fail "$1: unsupported names $2 (got: $(pj "$f" 'r.get("unsupported")'))"; fi
  if [ "$(pj "$f" "'$3' in r['reason']")" = "True" ]; then pass "$1: reason mentions '$3'"; else fail "$1: reason mentions '$3'"; fi
  if [ "$(pj "$f" '"relation" in r or "sympy" in r')" = "False" ]; then pass "$1: no relation guessed"; else fail "$1: no relation guessed"; fi
done_=1
}
u unsupported-sqrt-shift.json Real.sqrt "0 on negative"
u unsupported-exp.json Real.exp "not in the supported fragment"
u unsupported-exists.json Exists "not in the supported fragment"
u unsupported-nat.json "domain Nat" "Nat"
# instances are checked (each fixture is a true statement about a non-standard instance; none may reflect as a real operation)
u unsupported-bad-mul.json "non-standard instance HMul.hMul" "fixed named instance"
u unsupported-bad-pow-sqrt.json "non-standard instance HPow.hPow" "fixed named instance"
u unsupported-bad-abs.json "non-standard instance abs" "fixed named instance"
u unsupported-bad-le.json "non-standard instance LE.le" "fixed named instance"
# binders: a shadowing x must not merge with the first, and a name that is not a plain identifier is refused
u unsupported-shadow.json "shadowed binder" "shadow"
u unsupported-subscript.json "non-plain binder name" "plain identifier"
# poisoned instances: declared as real instances in a module the claim run would import (a priority-2000 Mul, an order-dual
# lattice, a later default-priority Add, an always-True LE, a local instance). The reference is a fixed named instance, never
# whatever synthesis returns, so each must be refused.
u unsupported-poison-t1.json "non-standard instance HMul.hMul" "fixed"
u unsupported-poison-t2.json "non-standard instance abs" "fixed"
u unsupported-poison-t3.json "non-standard instance HAdd.hAdd" "fixed"
u unsupported-poison-t5.json "non-standard instance LE.le" "fixed"
u unsupported-poison-loc1.json "non-standard instance HAdd.hAdd" "fixed"
# origin by exact module identity: `MathlibEvil` (no dot) and `Mathlib.Evil` (not in the pinned package) are not pinned Mathlib
for f in origin-mathlib-evil.json; do
  if [ "$(pj "$OUT/$f" 'r["origin"]')" = "unknown module (code)" ] && [ "$(pj "$OUT/$f" '"repository" in r["source_pin"]')" = "False" ] && [ "$(pj "$OUT/$f" 'r["sympy"]')" = "Eq(sqrt(x**2), Abs(x))" ]; then
    pass "$f: origin is unknown module (code), no mathlib4 URL"
  else fail "$f: origin is unknown module (code), no mathlib4 URL (got $(pj "$OUT/$f" 'r["origin"]'))"; fi
done
# the claim records, the poison records and the evil records say they share the process with code that is not pinned
for f in magnitude.json cancellation.json unsupported-poison-t1.json origin-mathlib-evil.json; do
  if [ "$(pj "$OUT/$f" '"shares the process with the claim file" in r["trust"] and "loaded no claim file" not in r["trust"]')" = "True" ]; then
    pass "$f: trust says it shares the process with the claim file's code"
  else fail "$f: trust says it shares the process with the claim file's code"; fi
done
# a run that imports the claim or the poison module shows it in the outside list
if [ "$(pj "$OUT/magnitude.json" '"SignLoss.Claims" in r["loaded_modules_outside_core_mathlib"] and "Reflect" in r["loaded_modules_outside_core_mathlib"]')" = "True" ] \
   && [ "$(pj "$OUT/unsupported-poison-t1.json" '"PoisonFixtures" in r["loaded_modules_outside_core_mathlib"]')" = "True" ] \
   && [ "$(pj "$OUT/origin-mathlib-evil.json" '"MathlibEvil" in r["loaded_modules_outside_core_mathlib"]')" = "True" ]; then
  pass "claim, poison and look-alike modules appear in loaded_modules_outside_core_mathlib"
else fail "claim, poison and look-alike modules appear in loaded_modules_outside_core_mathlib"; fi
# the primary run's Lean file imports ONLY the reflector (which imports Mathlib.Analysis.Real.Sqrt) and Mathlib.Analysis.Real.Sqrt
imps=$(grep -E '^import ' "$HERE/lean/RunPrimary.lean" 2>/dev/null | sort | tr '\n' ';')
if [ "$imps" = "import Reflect;" ] || [ "$imps" = "import Mathlib.Analysis.Real.Sqrt;import Reflect;" ]; then pass "RunPrimary.lean imports only the reflector (and Mathlib.Analysis.Real.Sqrt)"; else fail "RunPrimary.lean imports only the reflector (got: $imps)"; fi
if grep -rq 'SignLoss' "$HERE/lean/RunPrimary.lean" "$HERE/lean/Reflect.lean" 2>/dev/null; then
  if grep -E 'SignLoss' "$HERE/lean/Reflect.lean" | grep -qE '^import'; then fail "Reflect.lean imports SignLoss"; else pass "Reflect.lean does not import SignLoss"; fi
else pass "Reflect.lean does not import SignLoss"; fi
# the binding: the record of a mathlib constant and of a claim-file declaration say where they come from
if [ "$(pj "$M" 'r["origin"]')" = "claim file (code)" ] && [ "$(pj "$M" '"repository" in r["source_pin"]')" = "False" ] && [ "$(pj "$M" '"mathlib_rev" in r["source_pin"]')" = "False" ] && [ "$(pj "$M" '"environment_mathlib_rev" in r["source_pin"]')" = "True" ]; then
  pass "magnitude.json: origin is the claim file; no mathlib4 repository on its pin, the Mathlib rev only as the environment pin"
else fail "magnitude.json: origin is the claim file; no mathlib4 repository on its pin"; fi
# hardening: the reflector source is mounted read-only, and only .build is a writable mount (the claim still shares the process: P2)
if grep -q -- '/work/reflect:ro' "$HERE/steps/reflect.sh" && grep -q -- '/reflect/.build:/work/reflect/.build' "$HERE/steps/reflect.sh" && ! grep -q -- '/work/reflect"' "$HERE/steps/reflect.sh"; then
  pass "steps/reflect.sh: reflect/ mounted :ro, reflect/.build the only writable mount"
else fail "steps/reflect.sh: reflect/ mounted :ro, reflect/.build the only writable mount"; fi
# a claim file that tries to rewrite the reflector source in the container must fail
if out=$(docker run --rm --name "glassbox-wp23-reflect-rotest-$$" --network none -v "$SPIKE_DIR/reflect:/work/reflect:ro" -v "$SPIKE_DIR/reflect/.build:/work/reflect/.build" "$IMAGE" sh -c 'echo x >> /work/reflect/lean/Reflect.lean' 2>&1); then
  fail "the reflector source cannot be rewritten from inside the container (the write succeeded)"
else pass "the reflector source cannot be rewritten from inside the container"; fi

# ---- 5. no model client in reflect/
hits=$(grep -rniE '(^|[^a-z])(import|from|require)[^#]*\b(openai|anthropic|claude|langchain|litellm|transformers|cohere|ollama|llama_cpp|google\.generativeai)\b' "$HERE" --include='*.py' --include='*.lean' --include='*.sh' --exclude='test_reflect.sh' 2>/dev/null)
if [ -z "$hits" ]; then pass "no model-client import in reflect/"; else fail "model-client import in reflect/: $hits"; fi

echo "----"
if [ "$fails" -eq 0 ]; then echo "test_reflect.sh: all passed"; exit 0; else echo "test_reflect.sh: $fails failed"; exit 1; fi
