#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U1): test for `run.sh env` (R1). Runs it once expecting exit 0 and the printed facts, then with
# each planted failure expecting a non-zero exit and the named message. Written before env/steps/env.sh.
# Prior art: spikes/demo-sign-loss/env/test_env.sh (WP23), copied and re-tested. Bash 3.2 compatible.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
SPIKE=$(cd "$HERE/.." && pwd)
RUN="$SPIKE/run.sh"
SCRATCH=$(mktemp -d "${TMPDIR:-/tmp}/glassbox-wp25-envtest.XXXXXX")
trap 'rm -rf "$SCRATCH"' EXIT
ENV_OUT="$SCRATCH/env-run.json"; export ENV_OUT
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

# the facts the run prints must equal the pins (read from the run's output, not assumed)
want() {
  if printf '%s' "$out" | grep -qF -- "$1"; then pass "prints: $1"; else fail "output lacks: $1"; fi
}
want "image digest: sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6"
want "image architecture: arm64"
want "uname -m: aarch64"
want "version 4.37.0"
want "mathlib rev (lake-manifest.json in the volume): b19a33db3379b26e9dd8e640ee93c4f0548fca0a"
want "write probe on the volume: refused"
want "network interfaces in the container: lo,"
want "toolchain bin:"
want "export tool in the toolchain bin:"
want "python: "
want "uv.lock sha256: "
want "locked package: knowledgecomplex 0.2.0 "
want "locked package: pyshacl "

expect_fail "wrong digest" digest-mismatch EXPECT_IMAGE_DIGEST=sha256:0000000000000000000000000000000000000000000000000000000000000000
expect_fail "writable mount" mount-writable ENV_PLANT_MOUNT=rw
expect_fail "network on" network-on ENV_PLANT_NETWORK=on
expect_fail "wrong arch" arch-mismatch EXPECT_ARCH=x86_64
expect_fail "wrong lean" lean-version-mismatch EXPECT_LEAN=v4.36.0
expect_fail "wrong mathlib rev" mathlib-rev-mismatch EXPECT_MATHLIB_REV=0000000000000000000000000000000000000000
expect_fail "file too large" file-too-large EXPECT_MAX_BYTES=1

# a lockfile edited after locking: a scratch copy of the real lock with one byte appended, and one with a hash digit changed
cp "$SPIKE/uv.lock" "$SCRATCH/lock-appended"
printf '# edited after locking\n' >> "$SCRATCH/lock-appended"
expect_fail "lockfile edited (line appended)" lock-hash-mismatch ENV_LOCK_FILE="$SCRATCH/lock-appended"
sed 's/sha256:a/sha256:b/' "$SPIKE/uv.lock" > "$SCRATCH/lock-digit"
if cmp -s "$SPIKE/uv.lock" "$SCRATCH/lock-digit"; then fail "lock plant made no change (test bug)"; else
  expect_fail "lockfile edited (a package hash changed)" lock-hash-mismatch ENV_LOCK_FILE="$SCRATCH/lock-digit"
fi
expect_fail "wrong lock pin" lock-hash-mismatch EXPECT_LOCK_SHA256=0000000000000000000000000000000000000000000000000000000000000000

# no container of ours is left behind
left=$(docker ps -a --filter "name=glassbox-wp25-env" --format '{{.Names}}' 2>&1)
if [ -z "$left" ]; then pass "no glassbox-wp25-env container left"; else fail "containers left: $left"; fi

[ "$fails" -eq 0 ] && { echo "test_env: all passed"; exit 0; }
echo "test_env: $fails failure(s)"; exit 1
