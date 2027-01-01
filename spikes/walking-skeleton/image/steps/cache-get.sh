#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U1): fetches Mathlib's prebuilt cache into the named volume, inside the container, and logs it.
# Refuses to log "no compilation" if any Mathlib module was built. Fetches binary cache content: only with the ACE's approval.
set -eu
. "$SPIKE_DIR/image/lib.sh"
bash "$SPIKE_DIR/image/steps/env-check.sh" --static --allow-no-manifest --root "$SPIKE_DIR" --toolchain "$REPO_ROOT/lean-toolchain" || { echo "cache-get: refused, pins not complete" >&2; exit 1; }
docker volume create "$CACHE_VOLUME" > /dev/null
# The evidence env-check reads: a results file written by this run (an old one is removed first), also when Mathlib was built.
results="$RESULTS_DIR/cache-get.txt"
rm -f "$results"
out=$(in_container sh /work/spikes/walking-skeleton/image/inside/cache-get.sh 2>&1) || { echo "$out"; exit 1; }
echo "$out"
n=$(printf '%s\n' "$out" | sed -n 's/^MATHLIB_COMPILE_LINES=//p')
secs=$(printf '%s\n' "$out" | sed -n 's/^CLEAN_TO_RESULT_SECONDS=//p')
manifest="$SPIKE_DIR/lean-project/lake-manifest.json"
if command -v sha256sum > /dev/null 2>&1; then mhash=$(sha256sum "$manifest" | awk '{print $1}'); else mhash=$(shasum -a 256 "$manifest" | awk '{print $1}'); fi
mkdir -p "$RESULTS_DIR"
printf 'MATHLIB_COMPILE_LINES=%s\nMANIFEST_SHA256=%s\n' "${n:-unknown}" "$mhash" > "$results"
if [ "$n" != 0 ]; then echo "cache-get: $n Mathlib build lines: Mathlib was compiled; not logging" >&2; exit 1; fi
log_line "- $(date -u +%Y-%m-%d): cache fetch: no compilation (0 Mathlib build lines in the output of the cache fetch); volume glassbox-skeleton-mathlib kept after the run; clean to first Lean result on Mathlib: ${secs}s (input to TC-5)"
