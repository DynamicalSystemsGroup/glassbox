#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U1): `run.sh env` (R1). Prints and checks, against the pins: the image id and architecture,
# `uname -m`, `lean --version`, the Mathlib rev read from the volume's /cache/project/lake-manifest.json (parsed as JSON),
# the read-only mount (from /proc/mounts and a refused write probe), the network being off (interfaces inside), which
# export tool is in the toolchain bin (listed, not downloaded), the Python interpreter, the lockfile's hash, and each
# locked package with its hashes. A mismatch prints `ENV-FAIL <name>: ...` and the exit is 1.
#
# The container: `--rm --pull never --network none`, named glassbox-wp25-env-<pid>, volume `:ro`, time-bounded, started
# under a trap that removes exactly that container. Only short reads run in it (version queries, ls, cat); never an
# elaboration or a Mathlib import. It is not started at all if the image id is not the pin.
# Prior art: spikes/demo-sign-loss/env/steps/env.sh (WP23), copied and changed (manifest parsed as JSON, lock checks).
#
# Test overrides (environment): EXPECT_IMAGE_DIGEST EXPECT_IMAGE_ARCH EXPECT_ARCH EXPECT_LEAN EXPECT_MATHLIB_REV
# EXPECT_MAX_BYTES EXPECT_LOCK_SHA256, ENV_LOCK_FILE (a lockfile to check instead of the spike's), ENV_OUT (json record),
# and the plants ENV_PLANT_MOUNT=rw (volume mounted writable) and ENV_PLANT_NETWORK=on (default network).
# Bash 3.2 compatible.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
REPO_ROOT=${REPO_ROOT:-$(cd "$SPIKE_DIR/../.." && pwd)}
IMAGE=${IMAGE:-glassbox-skeleton}
CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}
EXPECT_IMAGE_DIGEST=${EXPECT_IMAGE_DIGEST:-sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6}
EXPECT_IMAGE_ARCH=${EXPECT_IMAGE_ARCH:-arm64}
EXPECT_ARCH=${EXPECT_ARCH:-aarch64}
EXPECT_LEAN=${EXPECT_LEAN:-v4.37.0}
EXPECT_MATHLIB_REV=${EXPECT_MATHLIB_REV:-b19a33db3379b26e9dd8e640ee93c4f0548fca0a}
EXPECT_MAX_BYTES=${EXPECT_MAX_BYTES:-1048576}
# the lock as locked (U1 added pytest in a dev group; relocked once with the network)
EXPECT_LOCK_SHA256=${EXPECT_LOCK_SHA256:-d5f4779208a0144570f5864cfc41f58519863a8c911f72bbc30b11277f473d14}
LOCK_FILE=${ENV_LOCK_FILE:-$SPIKE_DIR/uv.lock}
TIMEOUT=${ENV_CONTAINER_TIMEOUT:-120}
export UV_PYTHON_PREFERENCE=only-managed
HELPERS="$SPIKE_DIR/env/steps/helpers.py"
. "$SPIKE_DIR/hygiene/policy.sh"     # policy_docker_run: the one mount policy (R10)
refused=0

errs=0
fail() { echo "ENV-FAIL $1: $2"; errs=$((errs + 1)); }
jesc() { printf '%s' "$1" | tr -d '\r' | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | tr '\n\t' '  '; }
sha256f() { if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1; else sha256sum "$1" | cut -d' ' -f1; fi; }

command -v docker >/dev/null 2>&1 || { echo "ENV-FAIL no-docker: docker is not on PATH"; exit 1; }

cname="glassbox-wp25-env-$$"
tmp=$(mktemp "${TMPDIR:-/tmp}/glassbox-wp25-env.XXXXXX")
wpid=""; dpid=""
cleanup() {
  [ -n "$wpid" ] && kill "$wpid" 2>/dev/null
  [ -n "$dpid" ] && kill "$dpid" 2>/dev/null
  docker rm -f "$cname" >/dev/null 2>&1
  rm -f "$tmp" "$tmp.timeout"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# ---- host side: the image id (the sha256 of its config; RepoDigests is empty for a local image) and architecture ----
digest=$(docker image inspect "$IMAGE" --format '{{.Id}}' 2>&1) || { fail image-missing "image $IMAGE: $digest"; digest=""; }
imgarch=$(docker image inspect "$IMAGE" --format '{{.Architecture}}' 2>/dev/null)
echo "image: $IMAGE"
echo "image digest: $digest"
echo "image architecture: $imgarch"
[ "$digest" = "$EXPECT_IMAGE_DIGEST" ] || fail digest-mismatch "image $IMAGE is '$digest', expected '$EXPECT_IMAGE_DIGEST'"
[ "$imgarch" = "$EXPECT_IMAGE_ARCH" ] || fail arch-mismatch "image architecture is '$imgarch', expected '$EXPECT_IMAGE_ARCH'"

# ---- host side: the Python world (interpreter, lockfile hash, each locked package with its hashes) ----
lock_sha=$(sha256f "$LOCK_FILE" 2>/dev/null)
echo "uv.lock sha256: $lock_sha"
[ "$lock_sha" = "$EXPECT_LOCK_SHA256" ] || fail lock-hash-mismatch "the lockfile's sha256 is '$lock_sha', expected '$EXPECT_LOCK_SHA256' (edited after locking?)"
if [ -z "${ENV_LOCK_FILE:-}" ]; then
  if ! uv lock --check --offline --project "$SPIKE_DIR" >"$tmp.lockcheck" 2>&1; then
    fail lock-stale "uv lock --check says the lock does not match pyproject.toml: $(tail -2 "$tmp.lockcheck" | tr '\n' ' ')"
  fi
  rm -f "$tmp.lockcheck"
fi
pyout=$(uv run --frozen --offline --project "$SPIKE_DIR" python "$HELPERS" lock "$LOCK_FILE" 2>&1); pyrc=$?
printf '%s\n' "$pyout"
[ "$pyrc" -eq 0 ] || printf '%s\n' "$pyout" | grep -q '^ENV-FAIL' || fail python-check-failed "the lock report exited $pyrc"
printf '%s\n' "$pyout" | grep -q '^ENV-FAIL' && errs=$((errs + $(printf '%s\n' "$pyout" | grep -c '^ENV-FAIL')))

# ---- in the container (not started unless the image id is the pin) ----
mount_opt="$CACHE_VOLUME:/cache:ro"
mount_mode=ro
[ "${ENV_PLANT_MOUNT:-}" = rw ] && { mount_opt="$CACHE_VOLUME:/cache"; mount_mode=scratch-rw; }
# the launch policy writes --network none itself; a step cannot ask for another network. The plant passes the raw flag, to be refused.
net_args="--network none"
net_plant=""
[ "${ENV_PLANT_NETWORK:-}" = on ] && { net_args="--network bridge"; net_plant="--network bridge"; }

inner=$(cat <<'INNER'
TCB=$(ls -d /opt/elan/toolchains/*/bin 2>/dev/null | head -1)
one() { tr -d '\r' | head -1; }
echo "K arch=$(uname -m)"
echo "K lean=$(lean --version 2>&1 | one)"
echo "K git_rev=$(git -c safe.directory='*' -C /cache/project/.lake/packages/mathlib rev-parse HEAD 2>&1 | one)"
echo "K mount=$(grep ' /cache ' /proc/mounts | one)"
echo "K mount_opts=$(grep ' /cache ' /proc/mounts | one | awk '{print $4}')"
if grep ' /cache ' /proc/mounts | awk '{print $4}' | tr ',' '\n' | grep -qx ro; then
  if ( : > /cache/.glassbox-write-probe ) 2>/dev/null; then echo "K write_probe=writable"; rm -f /cache/.glassbox-write-probe; else echo "K write_probe=refused"; fi
else echo "K write_probe=skipped(not ro)"; fi
echo "K ifaces=$(tail -n +3 /proc/net/dev | cut -d: -f1 | tr -d ' ' | tr '\n' ',')"
echo "K toolchain_bin=$TCB"
echo "K toolchain_list=$(ls "$TCB" 2>&1 | tr '\n' ' ')"
echo "K MANIFEST_BEGIN"
cat /cache/project/lake-manifest.json 2>/dev/null
echo
echo "K MANIFEST_END"
INNER
)

if [ "$digest" = "$EXPECT_IMAGE_DIGEST" ]; then
  echo "container: $cname (image $IMAGE, $net_args, volume $mount_opt, time bound ${TIMEOUT}s)"
  policy_docker_run --scratch "" --name "$cname" --image "$IMAGE" --mount "$CACHE_VOLUME" /cache "$mount_mode" $net_plant -- bash -c "$inner" >"$tmp" 2>&1 &
  dpid=$!
  ( i=0; while [ "$i" -lt "$TIMEOUT" ]; do sleep 1; i=$((i + 1)); done; : > "$tmp.timeout"; docker rm -f "$cname" >/dev/null 2>&1 ) &
  wpid=$!
  wait "$dpid"; rc=$?
  kill "$wpid" 2>/dev/null; wpid=""; dpid=""
  [ -e "$tmp.timeout" ] && fail container-timeout "the container ran over ${TIMEOUT}s and was removed"
  if [ "$rc" -eq 126 ] && grep -q '^MOUNT-REFUSED' "$tmp"; then
    refused=1
    echo "container: not started (refused by the mount policy)"
    grep '^MOUNT-REFUSED' "$tmp"
    if grep -q '^MOUNT-REFUSED raw-flag.*--network' "$tmp"; then refname=network-on; else refname=mount-writable; fi
    fail "$refname" "the launch was refused before it started: $(grep '^MOUNT-REFUSED' "$tmp" | tr '\n' ' ')"
  else
    [ "$rc" -eq 0 ] || fail container-failed "docker run exited $rc: $(tail -3 "$tmp" | tr '\n' ' ')"
  fi
else
  echo "container: not started (the image id is not the pin)"
  : > "$tmp"
fi
raw=$(cat "$tmp")
kv() { printf '%s\n' "$raw" | sed -n "s/^K $1=//p" | head -1; }

arch=$(kv arch); lean=$(kv lean); grev=$(kv git_rev); mopts=$(kv mount_opts); probe=$(kv write_probe); ifaces=$(kv ifaces)
tcb=$(kv toolchain_bin); tlist=$(kv toolchain_list)
mrev=$(printf '%s\n' "$raw" | sed -n '/^K MANIFEST_BEGIN$/,/^K MANIFEST_END$/p' | sed '1d;$d' \
  | uv run --frozen --offline --project "$SPIKE_DIR" python "$HELPERS" mathlib-rev 2>/dev/null)
expool=""
for f in $tlist; do case "$f" in *export*) expool="$expool $f" ;; esac; done
expool=${expool# }

echo "uname -m: $arch"
echo "lean --version: $lean"
echo "mathlib rev (lake-manifest.json in the volume): $mrev"
echo "mathlib rev (git HEAD of the checkout in the volume): $grev"
echo "volume mount: $(kv mount)"
echo "write probe on the volume: $probe"
echo "network interfaces in the container: $ifaces"
echo "toolchain bin: $tcb"
echo "toolchain bin listing: $tlist"
if [ -n "$expool" ]; then echo "export tool in the toolchain bin: $expool"; else echo "export tool in the toolchain bin: none (nothing with 'export' in its name)"; fi

if [ "$digest" = "$EXPECT_IMAGE_DIGEST" ] && [ "$refused" = 0 ]; then
  [ "$arch" = "$EXPECT_ARCH" ] || fail arch-mismatch "uname -m is '$arch', expected '$EXPECT_ARCH'"
  case "$lean" in *"version ${EXPECT_LEAN#v},"*) ;; *) fail lean-version-mismatch "lean --version is '$lean', expected $EXPECT_LEAN" ;; esac
  [ "$mrev" = "$EXPECT_MATHLIB_REV" ] || fail mathlib-rev-mismatch "the volume's lake-manifest.json has '$mrev', expected $EXPECT_MATHLIB_REV"
  [ "$grev" = "$EXPECT_MATHLIB_REV" ] || fail mathlib-rev-mismatch "the volume's mathlib checkout is at '$grev', expected $EXPECT_MATHLIB_REV"
  if ! printf '%s' "$mopts" | tr ',' '\n' | grep -qx ro || [ "$probe" != refused ]; then
    fail mount-writable "the volume at /cache is not read-only from inside (options '$mopts', write probe '$probe')"
  fi
  case "$ifaces" in lo,) ;; *) fail network-on "the container has interfaces '$ifaces', expected only lo (network off)" ;; esac
fi

# ---- no committed or uncommitted (not ignored) file over the limit, no .ndjson or .gz ----
while IFS= read -r f; do
  [ -n "$f" ] || continue
  case "$f" in *.ndjson|*.gz) fail file-forbidden "$f is an .ndjson or .gz file"; continue ;; esac
  [ -f "$REPO_ROOT/$f" ] || continue
  n=$(wc -c < "$REPO_ROOT/$f" | tr -d ' ')
  [ "$n" -le "$EXPECT_MAX_BYTES" ] || fail file-too-large "$f is $n bytes, over $EXPECT_MAX_BYTES"
done <<LIST
$(cd "$REPO_ROOT" && git ls-files -co --exclude-standard spikes/demo-knowledge-complex)
LIST

if [ -n "${ENV_OUT:-}" ]; then
  {
    printf '{\n  "schema": "s0-wp25-env-run-1",\n  "ok": %s,\n  "failures": %s,\n' "$([ "$errs" -eq 0 ] && echo true || echo false)" "$errs"
    printf '  "image": {"digest": "%s", "architecture": "%s"},\n' "$(jesc "$digest")" "$(jesc "$imgarch")"
    printf '  "uname_m": "%s", "lean": "%s",\n' "$(jesc "$arch")" "$(jesc "$lean")"
    printf '  "mathlib_rev_manifest": "%s", "mathlib_rev_git": "%s",\n' "$(jesc "$mrev")" "$(jesc "$grev")"
    printf '  "mount_options": "%s", "write_probe": "%s", "interfaces": "%s",\n' "$(jesc "$mopts")" "$(jesc "$probe")" "$(jesc "$ifaces")"
    printf '  "toolchain_bin_listing": "%s", "export_tool": "%s",\n' "$(jesc "$tlist")" "$(jesc "$expool")"
    printf '  "uv_lock_sha256": "%s"\n}\n' "$lock_sha"
  } > "$ENV_OUT"
fi

# the container was --rm; make sure exactly ours is gone
left=$(docker ps -a --filter "name=$cname" --format '{{.Names}}' 2>/dev/null)
[ -z "$left" ] || { docker rm -f "$cname" >/dev/null 2>&1; echo "container $cname removed by the trap"; }

if [ "$errs" -eq 0 ]; then echo "env: all checks passed"; exit 0; fi
echo "env: $errs failure(s)"; exit 1
