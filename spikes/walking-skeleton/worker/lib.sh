# THROWAWAY SPIKE (S0/WP7-U5): sourced by the four steps of the worker (real-claim, no-model, unconfirmed-walk, b9-separation). Bash 3.2 compatible.
# run.sh sets SPIKE_DIR, REPO_ROOT, IMAGE, CACHE_VOLUME. Nothing here writes into the repository: scratch is a directory under ${TMPDIR:-/tmp}, removed on exit.
W="$SPIKE_DIR/worker"
export UV_PYTHON_PREFERENCE=only-managed

# Run a command in the worker's own uv project: the lock is used as it is (--frozen) and nothing is fetched (--offline).
wuv() { uv run --frozen --offline --project "$W" --directory "$W" "$@"; }

# Run a command with the network disabled for it and its children. The image has no Python (a Python there would be a fetch nobody approved), so the
# Python side runs on the host, under the host's own sandbox: sandbox-exec (macOS) or unshare (Linux).
nonet() {
  if command -v sandbox-exec > /dev/null 2>&1; then
    sandbox-exec -p '(version 1)(allow default)(deny network*)' "$@"
  elif command -v unshare > /dev/null 2>&1; then
    unshare -rn "$@"
  else
    echo "worker/lib.sh: no way to disable the network here (no sandbox-exec, no unshare)" >&2
    return 125
  fi
}

wuv_nonet() { nonet uv run --frozen --offline --project "$W" --directory "$W" "$@"; }

SCRATCH=""
scratch_dir() {
  SCRATCH=$(mktemp -d "${TMPDIR:-/tmp}/glassbox-u5.XXXXXX")
  trap 'rm -rf "$SCRATCH"' EXIT
  trap 'rm -rf "$SCRATCH"; exit 143' INT TERM
}

# The facts of the run, in the words the report needs.
env_facts() {
  echo "env: image $IMAGE id $(docker image inspect "$IMAGE" --format '{{.Id}}'), container runtime $(docker info --format '{{.NCPU}}') CPUs and $(docker info --format '{{.MemTotal}}') bytes, host arch $(uname -m)"
  echo "env: host python $(wuv python -c 'import sys; print(sys.version.split()[0])'), uv $(uv --version)"
}

# Build every claim of U6's plant table inside the skeleton image, network disabled, and unpack the exports into $1. The docker client is started in
# the background; a watchdog kills its pid and the named container at EXPORT_BOUND seconds or on interrupt (pid printed).
export_claims() {
  dest=$1
  shift
  bound=${EXPORT_BOUND:-900}
  name="glassbox-worker-export-$$"
  mkdir -p "$dest"
  docker run --rm --init --name "$name" --network none \
    -v "$CACHE_VOLUME:/cache:ro" -v "$REPO_ROOT:/work" -w /work \
    ${GB_PLANT:+-e GB_PLANT="$GB_PLANT"} \
    "$IMAGE" bash /work/spikes/walking-skeleton/worker/inside/export-claims.sh "$@" > "$dest/claims.tar" &
  dpid=$!
  echo "export: docker client pid $dpid, container $name, bound ${bound}s"
  kill_export() { kill "$dpid" 2> /dev/null || true; docker kill "$name" > /dev/null 2>&1 || true; }
  trap 'kill_export; rm -rf "$SCRATCH"; exit 143' INT TERM
  ( sleep "$bound"; echo "export: TIMEOUT after ${bound}s, killing pid $dpid and container $name" >&2; kill_export ) &
  wdpid=$!
  set +e
  wait "$dpid"
  rc=$?
  set -e
  kill "$wdpid" 2> /dev/null || true
  if [ "$rc" != 0 ]; then echo "export: the container step exited $rc" >&2; return 1; fi
  # never `tar -x`: the stream is data from a container, and a symlink or special file in it must be refused, not followed
  if ! wuv python -m checks.safe_untar "$dest/claims.tar" "$dest/out"; then echo "export: the copy-out was refused" >&2; rm -f "$dest/claims.tar"; return 1; fi
  rm -f "$dest/claims.tar"
  for f in "$dest"/out/*; do mv "$f" "$dest/"; done
  rmdir "$dest/out"
  return 0
}
