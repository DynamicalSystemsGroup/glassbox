#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U1): builds the image `glassbox-skeleton` (the Lean and Rust builds run in the container).
# Refuses while any digest or hash is a placeholder. Fetches release content: only with the ACE's approval.
set -eu
. "$SPIKE_DIR/image/lib.sh"
bash "$SPIKE_DIR/image/steps/env-check.sh" --static
docker build --platform "${PLATFORM:-linux/arm64}" --tag "$IMAGE" \
  --build-arg "LEAN_TOOLCHAIN=$(tr -d '\n' < "$REPO_ROOT/lean-toolchain")" \
  --file "$SPIKE_DIR/image/Dockerfile" "$SPIKE_DIR/image"
