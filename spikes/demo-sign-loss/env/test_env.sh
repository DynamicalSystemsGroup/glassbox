#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U0): test for `run.sh env` (R1). Runs it once expecting exit 0, then with each planted
# failure expecting a non-zero exit and the named message. Written before steps/env.sh. Bash 3.2 compatible.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
RUN="$HERE/../run.sh"
ENV_OUT=$(mktemp "${TMPDIR:-/tmp}/glassbox-wp23-env.XXXXXX"); export ENV_OUT; trap 'rm -f "$ENV_OUT"' EXIT
fails=0
pass() { echo "PASS $1"; }
fail() { echo "FAIL $1"; fails=$((fails + 1)); }

# expect_fail NAME MESSAGE VAR=VALUE...
expect_fail() {
  name=$1; msg=$2; shift 2
  out=$(env "$@" bash "$RUN" env 2>&1); rc=$?
  if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q "ENV-FAIL $msg"; then pass "$name (rc=$rc, message $msg)"
  else fail "$name: rc=$rc, wanted non-zero and 'ENV-FAIL $msg'; got: $(printf '%s' "$out" | tail -3)"; fi
}

out=$(bash "$RUN" env 2>&1); rc=$?
if [ "$rc" -eq 0 ] && printf '%s' "$out" | grep -q 'env: all checks passed'; then pass "clean run (rc=0)"
else fail "clean run: rc=$rc; got: $(printf '%s' "$out" | tail -5)"; fi

expect_fail "wrong digest" digest-mismatch EXPECT_IMAGE_DIGEST=sha256:0000000000000000000000000000000000000000000000000000000000000000
expect_fail "writable mount" mount-writable ENV_PLANT_MOUNT=rw
expect_fail "network on" network-on ENV_PLANT_NETWORK=on
expect_fail "wrong arch" arch-mismatch EXPECT_ARCH=x86_64
expect_fail "wrong lean" lean-version-mismatch EXPECT_LEAN=v4.36.0
expect_fail "wrong mathlib rev" mathlib-rev-mismatch EXPECT_MATHLIB_REV=0000000000000000000000000000000000000000
expect_fail "file too large" file-too-large EXPECT_MAX_BYTES=1

[ "$fails" -eq 0 ] && { echo "test_env: all passed"; exit 0; }
echo "test_env: $fails failure(s)"; exit 1
