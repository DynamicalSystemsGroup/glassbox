#!/bin/sh
# THROWAWAY SPIKE (S0/WP7-U1): runs INSIDE the container. Makes the Lake project in the cache volume, resolves Mathlib at
# the manifest's pin, and fetches Mathlib's prebuilt cache. Mathlib is never compiled here.
set -eu
src=/work/spikes/walking-skeleton/lean-project
p=/cache/project
start=$(date +%s)
mkdir -p "$p"
cp "$src/lean-toolchain" "$src/lakefile.toml" "$src/GlassboxProbe.lean" "$p/"
[ -f "$src/lake-manifest.json" ] && cp "$src/lake-manifest.json" "$p/"
cd "$p"
[ -f lake-manifest.json ] || lake update
lake exe cache get > /cache/cache-get.out 2>&1
tail -n 5 /cache/cache-get.out
cp lake-manifest.json "$src/lake-manifest.json"
echo "MATHLIB_COMPILE_LINES=$(grep -cE '(Built|Compiling) Mathlib' /cache/cache-get.out || true)"
probe_start=$(date +%s)
lake env lean GlassboxProbe.lean
echo "PROBE_SECONDS=$(( $(date +%s) - probe_start ))"
echo "CLEAN_TO_RESULT_SECONDS=$(( $(date +%s) - start ))"
