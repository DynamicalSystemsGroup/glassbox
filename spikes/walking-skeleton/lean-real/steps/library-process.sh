#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U6): step `library-process` (R8). Runs the checks, the planted attempts and the figures INSIDE one container of the
# glassbox-skeleton image with its network disabled and no mount but the repository and the Mathlib cache volume (read-only), and writes
# results/library-process.json under the spike's results directory. Bash 3.2 compatible (the host may be macOS): no `timeout` command, so a
# watchdog kills the docker client (the pid this script started) and the named container when LP_BOUND seconds pass or the script is interrupted.
# env: LP_WARM (warm runs per cell, default 3), LP_BOUND (seconds, default 5400).
# Test hooks of the containment checks (used by `run.sh containment-test`): LP_TEST=containment runs only the planted breach named by LP_PLANT
# (socket, write-outside, host-write, extra-mount) under watch.
# RED VERSION (committed first): the hooks exist, the checks do not.
set -eu
warm=${LP_WARM:-3}
bound=${LP_BOUND:-5400}
name="glassbox-library-process-$$"
image_id=$(docker image inspect "$IMAGE" --format '{{.Id}}')
docker_cpus=$(docker info --format '{{.NCPU}}')
docker_mem=$(docker info --format '{{.MemTotal}}')
echo "library-process: image $IMAGE id $image_id, container runtime $docker_cpus CPUs, $docker_mem bytes, warm $warm, bound ${bound}s, container $name"

extra=""
if [ "${LP_PLANT:-}" = extra-mount ]; then extra="-v glassbox-u6-extra:/extra"; fi

# shellcheck disable=SC2086
docker run --rm --init --name "$name" --network none \
  -v "$CACHE_VOLUME:/cache:ro" -v "$REPO_ROOT:/work" $extra -w /work \
  -e LP_WARM="$warm" -e LP_TEST="${LP_TEST:-}" -e LP_PLANT="${LP_PLANT:-}" \
  -e GB_IMAGE_ID="$image_id" -e GB_IMAGE_BASE="debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c" \
  -e GB_DOCKER_CPUS="$docker_cpus" -e GB_DOCKER_MEM="$docker_mem" \
  "$IMAGE" bash /work/spikes/walking-skeleton/lean-real/inside/library-process.sh &
pid=$!
echo "library-process: docker client pid $pid"
cleanup() { kill "$pid" 2>/dev/null || true; docker kill "$name" > /dev/null 2>&1 || true; }
trap 'cleanup; exit 143' INT TERM
( sleep "$bound"; echo "library-process: TIMEOUT after ${bound}s, killing pid $pid and container $name" >&2; cleanup ) &
wd=$!
set +e
wait "$pid"
rc=$?
set -e
kill "$wd" 2>/dev/null || true
echo "library-process: exit $rc"
exit "$rc"
