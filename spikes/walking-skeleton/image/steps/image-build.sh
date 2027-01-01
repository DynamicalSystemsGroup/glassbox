#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U1): builds the image `glassbox-skeleton` (the Lean and Rust builds run in the container).
# Refuses while any digest or hash is a placeholder. Fetches release content: only with approval.
# The gate allows a missing lake-manifest.json: cache-get makes it, and it needs this image first. The full
# `run.sh env-check`, run after cache-get, still requires it.
#   --check-only   run the gate and stop before any docker command (used by env-check-planted)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
bash "$here/env-check.sh" --static --allow-no-manifest --root "$SPIKE_DIR" --toolchain "$REPO_ROOT/lean-toolchain"
if [ "${1:-}" = "--check-only" ]; then exit 0; fi
. "$SPIKE_DIR/image/lib.sh"
docker build --platform "${PLATFORM:-linux/arm64}" --tag "$IMAGE" \
  --build-arg "LEAN_TOOLCHAIN=$(tr -d '\n' < "$REPO_ROOT/lean-toolchain")" \
  --file "$SPIKE_DIR/image/Dockerfile" "$SPIKE_DIR/image"
