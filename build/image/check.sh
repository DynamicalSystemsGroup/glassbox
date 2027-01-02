#!/bin/bash
# The run-time check of the product image (S0/WP26-U6).
#
#   build/image/check.sh IMAGE [CACHE_VOLUME]
#
# Runs IMAGE the way the relay will run it (no network, read-only root, the Mathlib cache volume mounted read-only,
# every capability dropped) and prints one line per property, `PASS <name>` or `FAIL <name>: <why>`. Exit 0 when every
# property passes, 1 when one fails, 2 for a usage error. The properties, and the sentence each pass certifies:
#
#   non-root           the image's default user is not uid 0
#   no-network         the container sees no network interface but loopback
#   read-only-root     the root filesystem is mounted read-only and a write to it fails
#   cache-read-only    the cache volume is mounted read-only and a write to it fails
#   toolchain-version  `lean --version` reports the version of the repository's lean-toolchain
#   no-python          no python, pip, uv or pypy executable or link exists anywhere on the image's filesystem
#   no-bwrap           no bwrap or bubblewrap executable exists anywhere on the image's filesystem
#   no-git             no git executable exists anywhere on the image's filesystem
#   no-tools-on-path   none of python, python3, pip, pip3, git, uv, uvx or bwrap resolves on the image's PATH
#   no-packages        the image's package database lists no python, libpython, git, bubblewrap or bwrap package
#   mathlib-probe      Lean elaborates `import Mathlib.Tactic` and a `norm_num` proof against the cache volume
#
# Each container is named glassbox-u6-chk-<pid>-<n>, runs in the background under a deadline, and is removed by an
# exit trap that kills only the pids this script started. GLASSBOX_CHECK_SABOTAGE (network, rw-root or rw-cache)
# relaxes one run flag; the tests use it to show the matching property fails. Nothing is pulled or downloaded.
set -u

image=${1:-}
volume=${2:-glassbox-mathlib-cache}
[ -n "$image" ] || { echo "usage: check.sh IMAGE [CACHE_VOLUME]" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
toolchain=$(cat "$here/../../lean-toolchain")
want=${toolchain##*:v}
deadline=${GLASSBOX_CHECK_DEADLINE:-300}
sabotage=${GLASSBOX_CHECK_SABOTAGE:-}

pids=""
names=""
cleanup() {
  for p in $pids; do kill "$p" 2> /dev/null; done
  for n in $names; do docker rm -f "$n" > /dev/null 2>&1; done
}
trap cleanup EXIT
trap 'exit 130' INT TERM

n=0
out=""
rc=0
# run_in CMD: one container, flags as the relay runs it; sets $out (stdout and stderr) and $rc.
run_in() {
  n=$((n + 1))
  local name="glassbox-u6-chk-$$-$n" net=none ro="--read-only" cache="ro" f
  f=$(mktemp "${TMPDIR:-/tmp}/glassbox-u6-chk.XXXXXX")
  [ "$sabotage" = network ] && net=bridge
  [ "$sabotage" = rw-root ] && ro=""
  [ "$sabotage" = rw-cache ] && cache="rw"
  names="$names $name"
  # shellcheck disable=SC2086
  docker run --rm --name "$name" --network "$net" $ro --tmpfs /tmp --cap-drop ALL \
    --security-opt no-new-privileges -e HOME=/tmp -v "$volume:/cache:$cache" \
    "$image" sh -c "$1" > "$f" 2>&1 &
  local pid=$! waited=0
  pids="$pids $pid"
  while kill -0 "$pid" 2> /dev/null; do
    if [ "$waited" -ge "$deadline" ]; then
      kill "$pid" 2> /dev/null
      docker rm -f "$name" > /dev/null 2>&1
      out="deadline of ${deadline}s passed"
      rc=124
      rm -f "$f"
      return
    fi
    sleep 1
    waited=$((waited + 1))
  done
  wait "$pid"
  rc=$?
  out=$(cat "$f")
  rm -f "$f"
}

failed=0
report() { # report NAME OK WHY
  if [ "$2" = yes ]; then echo "PASS $1"; else echo "FAIL $1: $3"; failed=1; fi
}
oneline() { printf '%s' "$1" | tr '\n' ' ' | cut -c1-200; }

# non-root
run_in 'id -u'
if [ "$rc" = 0 ] && [ "$out" != 0 ] && [ -n "$out" ]; then report non-root yes ""; else report non-root no "uid is '$(oneline "$out")' (rc $rc)"; fi

# no-network: only lo under /sys/class/net
run_in 'ls /sys/class/net'
if [ "$rc" = 0 ] && [ "$out" = lo ]; then report no-network yes ""; else report no-network no "interfaces: '$(oneline "$out")' (rc $rc)"; fi

# read-only-root: the mount says ro and a write fails
run_in 'grep -q "^[^ ]* / [^ ]* ro[ ,]" /proc/self/mountinfo 2>/dev/null || awk '"'"'$2=="/" {print $4}'"'"' /proc/mounts | grep -q "^ro" || { echo "root mount is not ro"; exit 1; }; if touch /glassbox-probe 2>/dev/null; then echo "write to / succeeded"; exit 1; fi'
if [ "$rc" = 0 ]; then report read-only-root yes ""; else report read-only-root no "$(oneline "$out")"; fi

# cache-read-only: the mount says ro; a write attempt is made only to prove it fails
run_in 'awk '"'"'$2=="/cache" {print $4}'"'"' /proc/mounts | grep -q "^ro" || { echo "/cache is not mounted ro"; exit 1; }; if touch /cache/glassbox-probe 2>/dev/null; then echo "write to /cache succeeded"; exit 1; fi'
if [ "$rc" = 0 ]; then report cache-read-only yes ""; else report cache-read-only no "$(oneline "$out")"; fi

# toolchain-version
run_in 'lean --version'
case "$out" in
  *"version $want"*) report toolchain-version yes "" ;;
  *) report toolchain-version no "want version $want, got '$(oneline "$out")' (rc $rc)" ;;
esac

# the three absence checks: one find over the image's own filesystem (-xdev: not /proc, /sys or the volume)
absent() { # absent NAME FIND-EXPRESSION
  run_in "find / -xdev \\( -type l -o \\( -type f -perm /111 \\) \\) \\( $2 \\) -print 2>/dev/null | head -n 5"
  if [ "$rc" = 0 ] && [ -z "$out" ]; then report "$1" yes ""; else report "$1" no "found: $(oneline "$out") (rc $rc)"; fi
}
absent no-python "-name 'python*' -o -name 'pip*' -o -name uv -o -name uvx -o -name 'pypy*'"
absent no-bwrap "-name bwrap -o -name bubblewrap"
absent no-git "-name git"

# no-tools-on-path: the names a script would reach for do not resolve on PATH
run_in 'for c in python python3 pip pip3 git uv uvx bwrap; do command -v "$c" || true; done'
if [ "$rc" = 0 ] && [ -z "$out" ]; then report no-tools-on-path yes ""; else report no-tools-on-path no "on PATH: $(oneline "$out") (rc $rc)"; fi

# no-packages: the package database (not only the files) lists no python, git or bubblewrap package
run_in '[ -s /var/lib/dpkg/status ] || { echo "no package database"; exit 1; }; dpkg-query -W -f "\${Package}\n" | grep -E "^(python|libpython|git($|-)|bubblewrap|bwrap)" || true'
if [ "$rc" = 0 ] && [ -z "$out" ]; then report no-packages yes ""; else report no-packages no "$(oneline "$out") (rc $rc)"; fi

# mathlib-probe: Lean against the cache volume (the project directory the cache procedure writes is /cache/project)
# Lean is run directly with LEAN_PATH over the packages' built libraries: `lake env` runs `git` to verify each package
# against the manifest, and the image has no git (the relay does the same).
run_in 'export LEAN_PATH=$(for d in /cache/project/.lake/packages/*; do printf "%s:" "$d/.lake/build/lib/lean"; done); printf "import Mathlib.Tactic\nexample : (2 : Nat) + 2 = 4 := by norm_num\n" > /tmp/probe.lean && lean /tmp/probe.lean && echo PROBE-OK'
case "$out" in
  *PROBE-OK) report mathlib-probe yes "" ;;
  *) report mathlib-probe no "$(oneline "$out") (rc $rc)" ;;
esac

exit "$failed"
