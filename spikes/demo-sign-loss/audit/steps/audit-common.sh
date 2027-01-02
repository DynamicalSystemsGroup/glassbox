#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP23-U7): sourced by audit.sh and comparator.sh. Bash 3.2 compatible.
# Environment overrides (the tests use them; nothing else does):
#   AUDIT_WORK          the directory holding .exports/, reports/, report.json, comparator.json (default: audit/)
#   AUDIT_CLAIMS_SRC    the directory holding Claims.lean and Refutation.lean (default: lean/SignLoss)
#   AUDIT_ROUNDTRIP_SRC the generated Roundtrip.lean (default: reconstruct/out/Roundtrip.lean)
#   AUDIT_REPLAY_TIMEOUT seconds per replay tool (default 2700, 45 minutes)
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
IMAGE=${IMAGE:-glassbox-skeleton}
CACHE_VOLUME=${CACHE_VOLUME:-glassbox-skeleton-mathlib}
AUDIT_DIR=$SPIKE_DIR/audit
AUDIT_INSIDE=$AUDIT_DIR/inside
AUDIT_WORK=${AUDIT_WORK:-$AUDIT_DIR}
AUDIT_CLAIMS_SRC=${AUDIT_CLAIMS_SRC:-$SPIKE_DIR/lean/SignLoss}
AUDIT_ROUNDTRIP_SRC=${AUDIT_ROUNDTRIP_SRC:-$SPIKE_DIR/reconstruct/out/Roundtrip.lean}
AUDIT_REPLAY_TIMEOUT=${AUDIT_REPLAY_TIMEOUT:-2700}
X=$AUDIT_WORK/.exports
# The declarations the audit names (route (b)); inventory.py holds the same list and the test compares the two.
AUDIT_NAMES="magnitude negative_counterexample cancellation unrestricted_false reconstructed roundtrip abs_semantics broken_mapping_refuted broken_mapping_not_general imported_resolves Real.sqrt_sq_eq_abs"
export SPIKE_DIR AUDIT_WORK AUDIT_CLAIMS_SRC AUDIT_ROUNDTRIP_SRC AUDIT_REPLAY_TIMEOUT

pyaudit() { UV_PYTHON_PREFERENCE=only-managed uv run --offline --project "$SPIKE_DIR" python -I "$AUDIT_DIR/inventory.py" "$@"; }

# One Lean or replay process at a time: wait until no other glassbox-wp23-* container runs and the 1-minute load average is at
# most 40 (at most 30 minutes).
wait_idle() {
  waited=0
  while :; do
    others=$(docker ps -q --filter 'name=glassbox-wp23-' | wc -l | tr -d ' ')
    load=$(uptime | sed 's/.*load averages*: *//' | awk '{gsub(",", "", $1); print int($1)}')
    if [ "$others" -eq 0 ] && [ "${load:-0}" -le 40 ]; then return 0; fi
    if [ "$waited" -ge 1800 ]; then echo "audit: the machine stayed busy for 30 minutes (other containers: $others, load $load): not starting" >&2; return 1; fi
    sleep 20; waited=$((waited + 20))
  done
}

# Scratch directories. Every container stage gets a FRESH directory, made by the host and empty, mounted as its only writable path. The
# host never reads, writes or deletes through what a container wrote: it copies out named regular files with `harvest` (which refuses
# symlinks and anything resolving outside the scratch directory, and opens with O_NOFOLLOW), and removes scratch directories with a
# container (`find -delete` unlinks a symlink, it does not follow it), then rmdir on the empty directory it made itself.
SCRATCH_ROOT=$X/scratch.$$
new_scratch() { mkdir -p "$SCRATCH_ROOT/$1"; echo "$SCRATCH_ROOT/$1"; }
harvest() { # harvest SCRATCH DEST "names" [MAXBYTES]
  hv=$(pyaudit harvest --scratch "$1" --dest "$2" --files "$3" --max-bytes "${4:-1048576}"); hrc=$?
  printf '%s\n' "$hv" | grep -v ': ok$'      # say only what was missing, truncated or refused
  [ "$hrc" -eq 0 ] || echo "audit: harvest refused an entry in a scratch directory (see above); the file counts as missing" >&2
  return 0
}
scrub_all() { # scrub_all DIR: empty DIR in a container, then rmdir it
  [ -d "$1" ] || return 0
  docker run --rm --name "glassbox-wp23-audit-scrub-$$" --network none --pull never -v "$1:/s" "$IMAGE" sh -c 'find /s -mindepth 1 -delete' > /dev/null 2>&1
  rmdir "$1" 2> /dev/null
  return 0
}
scrub_run() { # the scratch directories of this run and of any earlier run that was killed
  for old in "$X"/scratch.*; do [ -d "$old" ] && scrub_all "$old"; done
}

sha256_of() { shasum -a 256 "$1" 2>/dev/null | cut -d' ' -f1; }

# acontainer NAME -- docker-run-args...: one fresh container: --rm, a glassbox-wp23-audit-* name, no network, nothing pulled, the
# Mathlib volume read-only. Waits until the machine is idle first.
acontainer() {
  cname=$1; shift
  wait_idle || return 125
  docker run --rm --name "glassbox-wp23-audit-$cname-$$" --network none --pull never -v "$CACHE_VOLUME:/cache:ro" "$@"
}

# assert_gone NAME: the container of acontainer NAME no longer exists.
assert_gone() {
  if [ -n "$(docker ps -a -q --filter "name=^glassbox-wp23-audit-$1-$$\$")" ]; then
    echo "audit: the $1 container is still present: refusing to start the next stage" >&2; return 1
  fi
}

# One run at a time: an flock on $X/lock for the whole run. The lock belongs to the open file description behind fd 9, which this shell
# keeps open until it exits (the python child that takes it inherits the descriptor; the lock stays with the shell).
take_lock() {
  mkdir -p "$X" || return 1
  exec 9> "$X/lock" || return 1
  if ! pyaudit lock --fd 9; then
    echo "audit: another run holds the lock on .exports/lock: not starting (two runs must not share .exports)" >&2
    return 6
  fi
}

# current_inputs FILE: the SHA-256 of every input of an export that is not a source file, as JSON, for the freshness check and the
# manifest: lean/inside/statements.sh, the generated Audit.lean and Statements.lean (regenerated here, byte for byte as the export
# stage writes them), and the image's content digest. Anything that cannot be hashed is the word "unavailable" (the report says so).
AUDIT_LEAN_TEXT='import SignLoss.Claims
import SignLoss.Refutation
import Roundtrip
'
current_inputs() {
  mkdir -p "$X/regen"
  ( . "$SPIKE_DIR/lean/inside/statements.sh"; gen_trusted "$X/regen/Statements.lean" ) 2> /dev/null
  printf '%s' "$AUDIT_LEAN_TEXT" > "$X/regen/Audit.lean"
  h_sh=$(sha256_of "$SPIKE_DIR/lean/inside/statements.sh"); h_au=$(sha256_of "$X/regen/Audit.lean"); h_st=$(sha256_of "$X/regen/Statements.lean")
  img=$(docker image inspect -f '{{.Id}}' "$IMAGE" 2> /dev/null)
  printf '{"statements.sh": "%s", "Audit.lean": "%s", "Statements.lean": "%s", "image": "%s"}\n' \
    "${h_sh:-unavailable}" "${h_au:-unavailable}" "${h_st:-unavailable}" "${img:-unavailable}" > "$1"
}

# replay_checked TOOL EXPORTFILE RECORDEDSHA REPORTDIR: re-hash the export IMMEDIATELY before this replay; on a mismatch no replay runs
# (hash_ok 0, no rc: "no result (export hash mismatch)"). Every replay does its own check, not one check for the run.
replay_checked() {
  tool=$1; file=$2; want=$3; rd=$4
  rm -rf "$rd"; mkdir -p "$rd"
  have=$(sha256_of "$file")
  if [ -n "$want" ] && [ "$have" = "$want" ]; then
    echo 1 > "$rd/hash_ok"
    replay_tool "$tool" "$file" "$rd"
  else
    echo 0 > "$rd/hash_ok"
    echo "audit: the export's SHA-256 changed before the $tool replay: no replay is run (no result)"
  fi
  return 0
}

# replay_tool TOOL EXPORTFILE REPORTDIR: one fresh container, the export mounted read-only (its directory, at /work/in), REPORTDIR
# the one writable mount. The tool's exit code is the container's; the host records it.
replay_tool() {
  tool=$1; file=$2; rd=$3
  mkdir -p "$rd"                        # $rd is made and written by the host only; no container mounts it
  scratch=$(new_scratch "replay-$tool")   # the container's only writable path
  acontainer "replay-$tool" -v "$(dirname "$file"):/work/in:ro" -v "$scratch:/work/report" -v "$AUDIT_INSIDE:/work/inside:ro" \
    -e AUDIT_REPLAY_TIMEOUT="$AUDIT_REPLAY_TIMEOUT" -e EXPORT="/work/in/$(basename "$file")" -w /work "$IMAGE" sh /work/inside/replay.sh "$tool" \
    > "$rd/container.out" 2>&1
  rc=$?
  harvest "$scratch" "$rd" "version.txt command.txt report.txt secs" 1048576   # only these named regular files are copied out
  echo "$rc" > "$rd/rc"       # the container's exit status is the tool's (or docker's own 125-127 when nothing ran)
  echo "audit: replay $tool: exit $rc"
  return 0
}
