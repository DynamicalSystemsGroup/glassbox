#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U0): `run.sh env` (R1). In a container from the image with --network none and the Mathlib
# volume mounted read-only, prints and checks the image digest, uname -m, lean --version, the Mathlib rev actually in the
# volume, the read-only mount and the network being off (each from inside), probes which checkers are present (no
# download, ever), and writes audit/env.json. Any mismatch prints `ENV-FAIL <name>: ...` and the exit is 1.
# Test overrides (environment): EXPECT_IMAGE_DIGEST EXPECT_ARCH EXPECT_LEAN EXPECT_MATHLIB_REV EXPECT_MAX_BYTES,
# ENV_OUT (where to write the json), and the plants ENV_PLANT_MOUNT=rw (volume mounted writable) and ENV_PLANT_NETWORK=on (default network).
# Only light checks run: version queries, ls, --help; never an elaboration or a Mathlib import. Bash 3.2 compatible.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
REPO_ROOT=${REPO_ROOT:-$(cd "$SPIKE_DIR/../.." && pwd)}
IMAGE=${IMAGE:-glassbox-skeleton}
CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}
EXPECT_IMAGE_DIGEST=${EXPECT_IMAGE_DIGEST:-sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6}
EXPECT_ARCH=${EXPECT_ARCH:-aarch64}
EXPECT_LEAN=${EXPECT_LEAN:-v4.37.0}
EXPECT_MATHLIB_REV=${EXPECT_MATHLIB_REV:-b19a33db3379b26e9dd8e640ee93c4f0548fca0a}
EXPECT_MAX_BYTES=${EXPECT_MAX_BYTES:-1048576}
OUT=${ENV_OUT:-$SPIKE_DIR/audit/env.json}
mkdir -p "$(dirname "$OUT")"

errs=0
fail() { echo "ENV-FAIL $1: $2"; errs=$((errs + 1)); }
jesc() { printf '%s' "$1" | tr -d '\r' | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' | tr '\n\t' '  '; }

command -v docker >/dev/null 2>&1 || { echo "ENV-FAIL no-docker: docker is not on PATH"; exit 1; }

# ---- host side: the image digest (the image id is the sha256 of its config; RepoDigests is empty for a local build) ----
digest=$(docker image inspect "$IMAGE" --format '{{.Id}}' 2>&1) || { fail image-missing "image $IMAGE: $digest"; digest=""; }
echo "image: $IMAGE"
echo "image digest: $digest"
[ "$digest" = "$EXPECT_IMAGE_DIGEST" ] || fail digest-mismatch "image $IMAGE is '$digest', expected '$EXPECT_IMAGE_DIGEST'"

# ---- in the container ----
mount_opt="$CACHE_VOLUME:/cache:ro"
[ "${ENV_PLANT_MOUNT:-}" = rw ] && mount_opt="$CACHE_VOLUME:/cache"
net_args="--network none"
[ "${ENV_PLANT_NETWORK:-}" = on ] && net_args="--network bridge"

inner=$(cat <<'INNER'
TC=$(dirname "$(readlink -f "$(command -v lean)")" 2>/dev/null)
TCB=$(ls -d /opt/elan/toolchains/*/bin 2>/dev/null | head -1)
one() { tr -d '\r' | head -1; }
echo "K arch=$(uname -m)"
echo "K lean=$(lean --version 2>&1 | one)"
echo "K manifest_rev=$(tr -d '\n' < /cache/project/lake-manifest.json | grep -oE '"rev": *"[0-9a-f]{40}"[^}]*"name": *"mathlib"' | head -1 | grep -oE '[0-9a-f]{40}')"
echo "K git_rev=$(git -c safe.directory='*' -C /cache/project/.lake/packages/mathlib rev-parse HEAD 2>&1 | one)"
echo "K mount=$(grep ' /cache ' /proc/mounts | one)"
echo "K mount_opts=$(grep ' /cache ' /proc/mounts | one | awk '{print $4}')"
if grep ' /cache ' /proc/mounts | awk '{print $4}' | tr ',' '\n' | grep -qx ro; then
  if ( : > /cache/.glassbox-write-probe ) 2>/dev/null; then echo "K write_probe=writable"; rm -f /cache/.glassbox-write-probe; else echo "K write_probe=refused"; fi
else echo "K write_probe=skipped(not ro)"; fi
echo "K ifaces=$(tail -n +3 /proc/net/dev | cut -d: -f1 | tr -d ' ' | tr '\n' ',')"
echo "K toolchain_bin=$TCB"
# tool presence: T name|path|command|first line of what it printed
S=$(printf '\037')
t() { printf 'T %s%s%s%s%s%s%s\n' "$1" "$S" "$2" "$S" "$3" "$S" "$(printf '%s' "$4" | one)"; }
absent() { printf 'T %s%s%s%s%s%sabsent\n' "$1" "$S" "" "$S" "$2" "$S"; }
if [ -x "$TCB/leanexport" ]; then t leanexport "$TCB/leanexport" "leanexport --help" "$(timeout 15 "$TCB/leanexport" --help </dev/null 2>&1)"; else absent leanexport "ls $TCB/leanexport"; fi
if command -v lean4export >/dev/null 2>&1; then t lean4export "$(command -v lean4export)" "lean4export --help" "$(timeout 15 lean4export --help </dev/null 2>&1)"; else absent lean4export-standalone "command -v lean4export"; fi
if lean --help 2>&1 | grep -qi -- '--export'; then t lean-export-mode "$(command -v lean)" "lean --help, grep -i export" "present"; else absent lean-export-mode "lean --help, grep -i export"; fi
if [ -x "$TCB/leanchecker" ]; then
  t leanchecker "$TCB/leanchecker" "leanchecker --from-export /nonexistent.ndjson" "$(timeout 15 "$TCB/leanchecker" --from-export /nonexistent.ndjson </dev/null 2>&1)"
else absent leanchecker "ls $TCB/leanchecker"; fi
if [ -x "$TCB/leanchecker-paranoid" ]; then
  t leanchecker-paranoid "$TCB/leanchecker-paranoid" "leanchecker-paranoid --from-export /nonexistent.ndjson" "$(timeout 15 "$TCB/leanchecker-paranoid" --from-export /nonexistent.ndjson </dev/null 2>&1)"
else absent leanchecker-paranoid "ls $TCB/leanchecker-paranoid"; fi
if [ -x "$TCB/lean4lean" ]; then
  t lean4lean "$TCB/lean4lean" "lean4lean --import /nonexistent.ndjson" "$(timeout 15 "$TCB/lean4lean" --import /nonexistent.ndjson </dev/null 2>&1 | tail -1)"
else absent lean4lean "ls $TCB/lean4lean"; fi
for x in nanoda_bin con-leche con-ron; do
  if [ -x "$TCB/$x" ]; then t "$x" "$TCB/$x" "$x --help, first line" "$(timeout 15 "$TCB/$x" --help </dev/null 2>&1 | grep -v '^$' | head -1)"; else absent "$x" "ls $TCB/$x"; fi
done
t lake "$(command -v lake)" "lake --version" "$(timeout 15 lake --version 2>&1)"
for sub in check comparator; do
  if lake --help 2>&1 | grep -qE "^ +$sub "; then t "lake-$sub" "$(command -v lake)" "lake $sub --help, first line" "$(timeout 15 lake $sub --help 2>&1 | head -1)"; else absent "lake-$sub" "lake --help | grep $sub"; fi
done
lake check --help 2>&1 | grep -q -- "--from-export" && t lake-check-from-export "$(command -v lake)" "lake check --help, grep from-export" "present"
lake check --help 2>&1 | grep -q -- "--paranoid" && t lake-check-paranoid "$(command -v lake)" "lake check --help, grep paranoid" "present"
if command -v bwrap >/dev/null 2>&1; then t bwrap "$(command -v bwrap)" "bwrap --version" "$(bwrap --version 2>&1)"; else absent bwrap "command -v bwrap"; fi
INNER
)

raw=$(docker run --rm --name "glassbox-wp23-env-$$" $net_args -v "$mount_opt" "$IMAGE" bash -c "$inner" 2>&1)
rc=$?
if [ "$rc" -ne 0 ]; then fail container-failed "docker run exited $rc: $(printf '%s' "$raw" | tail -3)"; fi
kv() { printf '%s\n' "$raw" | sed -n "s/^K $1=//p" | head -1; }

arch=$(kv arch); lean=$(kv lean); mrev=$(kv manifest_rev); grev=$(kv git_rev); mopts=$(kv mount_opts); probe=$(kv write_probe); ifaces=$(kv ifaces)
echo "uname -m: $arch"
echo "lean --version: $lean"
echo "mathlib rev (lake-manifest.json in the volume): $mrev"
echo "mathlib rev (git HEAD of the checkout in the volume): $grev"
echo "volume mount: $(kv mount)"
echo "write probe on the volume: $probe"
echo "network interfaces in the container: $ifaces"

[ "$arch" = "$EXPECT_ARCH" ] || fail arch-mismatch "uname -m is '$arch', expected '$EXPECT_ARCH'"
case "$lean" in *"version ${EXPECT_LEAN#v},"*) ;; *) fail lean-version-mismatch "lean --version is '$lean', expected $EXPECT_LEAN" ;; esac
[ "$mrev" = "$EXPECT_MATHLIB_REV" ] || fail mathlib-rev-mismatch "the volume's lake-manifest.json has '$mrev', expected $EXPECT_MATHLIB_REV"
[ "$grev" = "$EXPECT_MATHLIB_REV" ] || fail mathlib-rev-mismatch "the volume's mathlib checkout is at '$grev', expected $EXPECT_MATHLIB_REV"
if ! printf '%s' "$mopts" | tr ',' '\n' | grep -qx ro || [ "$probe" != refused ]; then
  fail mount-writable "the volume at /cache is not read-only from inside (options '$mopts', write probe '$probe')"
fi
case "$ifaces" in lo,) ;; *) fail network-on "the container has interfaces '$ifaces', expected only lo (network off)" ;; esac

# ---- R1: no committed file over 1 MB, no .ndjson or .gz (tracked or not yet tracked, and not ignored) ----
size_bad=""
while IFS= read -r f; do
  [ -n "$f" ] || continue
  case "$f" in *.ndjson|*.gz) fail file-forbidden "$f is an .ndjson or .gz file" ; continue ;; esac
  [ -f "$REPO_ROOT/$f" ] || continue
  n=$(wc -c < "$REPO_ROOT/$f" | tr -d ' ')
  [ "$n" -le "$EXPECT_MAX_BYTES" ] || fail file-too-large "$f is $n bytes, over $EXPECT_MAX_BYTES"
done <<LIST
$(cd "$REPO_ROOT" && git ls-files -co --exclude-standard spikes/demo-sign-loss)
LIST

# ---- audit/env.json ----
{
  printf '{\n'
  printf '  "schema": "s0-wp23-env-1",\n'
  printf '  "date_utc": "%s",\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf '  "ok": %s,\n' "$([ "$errs" -eq 0 ] && echo true || echo false)"
  printf '  "failures": %s,\n' "$errs"
  printf '  "image": {"name": "%s", "digest": "%s", "expected": "%s"},\n' "$(jesc "$IMAGE")" "$(jesc "$digest")" "$(jesc "$EXPECT_IMAGE_DIGEST")"
  printf '  "uname_m": "%s",\n' "$(jesc "$arch")"
  printf '  "lean_version": "%s",\n' "$(jesc "$lean")"
  printf '  "mathlib": {"manifest_rev": "%s", "git_head": "%s", "expected": "%s"},\n' "$(jesc "$mrev")" "$(jesc "$grev")" "$(jesc "$EXPECT_MATHLIB_REV")"
  printf '  "volume": {"name": "%s", "mount_options": "%s", "write_probe": "%s"},\n' "$(jesc "$CACHE_VOLUME")" "$(jesc "$mopts")" "$(jesc "$probe")"
  printf '  "network": {"docker_flag": "%s", "interfaces": "%s"},\n' "$(jesc "$net_args")" "$(jesc "$ifaces")"
  printf '  "toolchain_bin": "%s",\n' "$(jesc "$(kv toolchain_bin)")"
  printf '  "tools": [\n'
  first=1
  printf '%s\n' "$raw" | sed -n 's/^T //p' | while IFS="$(printf '\037')" read -r name path cmd out; do
    [ "$first" = 1 ] || printf ',\n'; first=0
    pres=true; [ "$out" = absent ] && pres=false
    printf '    {"tool": "%s", "present": %s, "path": "%s", "command": "%s", "first_output_line": "%s"}' "$(jesc "$name")" "$pres" "$(jesc "$path")" "$(jesc "$cmd")" "$(jesc "$out")"
  done
  printf '\n  ]\n}\n'
} > "$OUT"
echo "wrote $OUT"

if [ "$errs" -eq 0 ]; then echo "env: all checks passed"; exit 0; fi
echo "env: $errs failure(s)"; exit 1
