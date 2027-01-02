#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U6): step `library-process` (R8). Runs the checks, the planted attempts and the figures INSIDE one container of the
# glassbox-skeleton image with its network disabled and no mount but the repository and the Mathlib cache volume (read-only), and writes
# results/library-process.json under the spike's results directory. Bash 3.2 compatible (the host may be macOS): no `timeout` command, so a
# watchdog kills the docker client (the pid this script started) and the named container when LP_BOUND seconds pass or the script is interrupted.
# env: LP_WARM (warm runs per cell, default 3), LP_BOUND (seconds, default 5400).
# Containment checks made here, on the host side:
#   mounts: the container is CREATED, its mounts are read with `docker inspect` BEFORE it starts, and they must be exactly the repository (the
#           worktree, at /work, read-write) and the cache volume (at /cache, read-only); anything else, and the container is removed, never started, exit 1.
#   host:   a listing of the repository tree (every file but .git and results/library-process.json, with size and modification time) is taken before
#           and after; any difference is a change to the host and the step exits 1.
# Inside the container: the attempts run under a sentinel listener and a write watch (inside/containment.sh).
# Test hooks (used by `run.sh containment-test`): LP_TEST=containment runs only the planted breach named by LP_PLANT (socket, write-outside,
# host-write, extra-mount) under watch.
set -eu
warm=${LP_WARM:-3}
bound=${LP_BOUND:-5400}
name="glassbox-library-process-$$"
image_id=$(docker image inspect "$IMAGE" --format '{{.Id}}')
docker_cpus=$(docker info --format '{{.NCPU}}')
docker_mem=$(docker info --format '{{.MemTotal}}')
echo "library-process: image $IMAGE id $image_id, container runtime $docker_cpus CPUs, $docker_mem bytes, warm $warm, bound ${bound}s, container $name"

# the repository tree, as a listing: path, size, modification time (macOS and Linux stat differ)
tree_listing() {
  if stat -f %m "$REPO_ROOT" > /dev/null 2>&1; then fmt='%N %z %m'; flag=-f; else fmt='%n %s %Y'; flag=-c; fi
  (cd "$REPO_ROOT" && find . -name .git -prune -o -path ./spikes/walking-skeleton/results/library-process.json -prune -o -type f -exec stat "$flag" "$fmt" {} + | LC_ALL=C sort)
}
# every symlink, fifo, socket and device node of the tree (`find -type f` does not list them, and a host that followed a symlink left in the output would copy
# the file it names): none may appear, and the results file, if it exists, must be a regular file
special_listing() {
  (cd "$REPO_ROOT" && find . -name .git -prune -o \( -type l -o -type p -o -type s -o -type b -o -type c \) -print | LC_ALL=C sort)
}
results_file="$REPO_ROOT/spikes/walking-skeleton/results/library-process.json"
before=$(mktemp "${TMPDIR:-/tmp}/glassbox-lp-before.XXXXXX")
after=$(mktemp "${TMPDIR:-/tmp}/glassbox-lp-after.XXXXXX")
sbefore=$(mktemp "${TMPDIR:-/tmp}/glassbox-lp-sbefore.XXXXXX")
safter=$(mktemp "${TMPDIR:-/tmp}/glassbox-lp-safter.XXXXXX")
trap 'rm -f "$before" "$after" "$sbefore" "$safter"' EXIT
tree_listing > "$before"
special_listing > "$sbefore"
# a results file that is already a symlink or a non-regular file is refused BEFORE anything runs (the write would go to the file the link names)
if [ -L "$results_file" ] || { [ -e "$results_file" ] && [ ! -f "$results_file" ]; }; then
  echo "library-process: FAIL (results): $results_file is a symlink or not a regular file; refused before the container is created"
  exit 1
fi

extra=""
if [ "${LP_PLANT:-}" = extra-mount ]; then extra="-v glassbox-u6-extra:/extra"; fi

# shellcheck disable=SC2086
docker create --rm --init --name "$name" --network none \
  -v "$CACHE_VOLUME:/cache:ro" -v "$REPO_ROOT:/work" $extra -w /work \
  -e LP_WARM="$warm" -e LP_TEST="${LP_TEST:-}" -e LP_PLANT="${LP_PLANT:-}" \
  -e GB_IMAGE_ID="$image_id" -e GB_IMAGE_BASE="debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c" \
  -e GB_DOCKER_CPUS="$docker_cpus" -e GB_DOCKER_MEM="$docker_mem" \
  "$IMAGE" bash /work/spikes/walking-skeleton/lean-real/inside/library-process.sh > /dev/null

mounts=$(docker inspect "$name" --format '{{range .Mounts}}{{.Type}} {{.Destination}} rw={{.RW}}{{if eq .Type "volume"}} {{.Name}}{{end}}{{"\n"}}{{end}}' | sed '/^$/d' | LC_ALL=C sort)
expected=$(printf 'bind /work rw=true\nvolume /cache rw=false %s\n' "$CACHE_VOLUME" | LC_ALL=C sort)
echo "library-process: mounts of $name:"; echo "$mounts" | sed 's/^/   /'
if [ "$mounts" != "$expected" ]; then
  echo "library-process: FAIL (mounts): not exactly the repository (/work, read-write) and the cache volume (/cache, read-only); expected:"
  echo "$expected" | sed 's/^/   /'
  docker rm -f "$name" > /dev/null 2>&1 || true
  exit 1
fi
echo "library-process: mounts are exactly the repository and the cache volume (read-only)"

docker start -a "$name" &
pid=$!
echo "library-process: docker client pid $pid"
cleanup() { kill "$pid" 2>/dev/null || true; docker kill "$name" > /dev/null 2>&1 || true; }
trap 'cleanup; rm -f "$before" "$after" "$sbefore" "$safter"; exit 143' INT TERM
( sleep "$bound"; echo "library-process: TIMEOUT after ${bound}s, killing pid $pid and container $name" >&2; cleanup ) &
wd=$!
set +e
wait "$pid"
rc=$?
set -e
kill "$wd" 2>/dev/null || true

tree_listing > "$after"
if ! diff "$before" "$after" > /dev/null; then
  echo "library-process: FAIL (host): the repository tree changed during the step (outside results/library-process.json):"
  diff "$before" "$after" | sed 's/^/   /'
  rc=1
else
  echo "library-process: no regular file of the repository tree outside .git (pruned at any depth) and results/library-process.json changed its path, size or modification time (not checked: .git, hard links, a content edit that keeps size and mtime)"
fi
special_listing > "$safter"
if ! diff "$sbefore" "$safter" > /dev/null; then
  echo "library-process: FAIL (special files): a symlink, fifo, socket or device node appeared in the output (it is not followed, not copied):"
  diff "$sbefore" "$safter" | sed 's/^/   /'
  rc=1
else
  echo "library-process: no symlink, fifo, socket or device node appeared in the tree"
fi
if [ -L "$results_file" ] || { [ -e "$results_file" ] && [ ! -f "$results_file" ]; }; then
  echo "library-process: FAIL (results): $results_file is a symlink or not a regular file"
  rc=1
fi
echo "library-process: exit $rc"
exit "$rc"
