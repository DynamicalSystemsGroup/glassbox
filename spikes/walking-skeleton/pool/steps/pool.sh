#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U3): `run.sh pool [test-only]`. Builds, tests and (unless `test-only`) measures the keyed REPL pool
# INSIDE the glassbox-skeleton container (Rust 1.92.0 and the pinned REPL are in the image). The repository is mounted at
# /work; the Mathlib cache volume is mounted READ-ONLY at /cache (the pool only reads the Lake project there). Cargo writes its
# target directory inside the container (/tmp), so nothing is built on the host and nothing is left in the tree.
set -eu
mode=${1:-all}
name="glassbox-pool-$$"
exec docker run --rm --init --name "$name" \
  -v "$CACHE_VOLUME:/cache:ro" -v "$REPO_ROOT:/work" -w /work \
  -e POOL_MODE="$mode" \
  "$IMAGE" bash /work/spikes/walking-skeleton/pool/inside/pool.sh
