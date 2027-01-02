#!/bin/bash
# Fills the Mathlib cache volume from Mathlib's prebuilt cache (S0/WP26-U6). THIS FETCHES, so it refuses to run until
# the chief engineer has approved the download: set GLASSBOX_FETCH_APPROVED=yes only after that approval.
#
#   build/image/cache-fill.sh PROJECT_DIR [VOLUME]
#
# PROJECT_DIR holds lakefile.toml, lake-manifest.json and lean-toolchain: the Lake project whose manifest pins
# Mathlib's revision (the repository's, from M1). lean-toolchain must equal the repository's. VOLUME defaults to
# glassbox-mathlib-cache. Mathlib is never compiled: `lake exe cache get` downloads prebuilt files, and the script
# fails if its output shows a Mathlib build line. The last step makes the volume readable by the image's non-root user
# (the cache unpacks files mode 0600); at run time the volume is mounted read-only.
set -euo pipefail

[ "${GLASSBOX_FETCH_APPROVED:-}" = yes ] || { echo "cache-fill: refused: a download needs the chief engineer's approval (GLASSBOX_FETCH_APPROVED=yes)" >&2; exit 3; }
project=${1:-}
volume=${2:-glassbox-mathlib-cache}
[ -d "$project" ] || { echo "usage: cache-fill.sh PROJECT_DIR [VOLUME]" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
for f in lakefile.toml lake-manifest.json lean-toolchain; do
  [ -f "$project/$f" ] || { echo "cache-fill: $project/$f is missing" >&2; exit 2; }
done
cmp -s "$project/lean-toolchain" "$root/lean-toolchain" || { echo "cache-fill: the project's lean-toolchain differs from the repository's" >&2; exit 2; }

image=glassbox-lean-fill
name=glassbox-cache-fill-$$
trap 'docker rm -f "$name" > /dev/null 2>&1' EXIT

docker build --target fill --build-arg LEAN_TOOLCHAIN="$(cat "$root/lean-toolchain")" -t "$image" "$here"
docker volume create "$volume" > /dev/null
docker run --rm --name "$name" -v "$volume:/cache" -v "$(cd "$project" && pwd):/src:ro" "$image" sh -c '
  set -eu
  mkdir -p /cache/project
  cp /src/lakefile.toml /src/lake-manifest.json /src/lean-toolchain /cache/project/
  cd /cache/project
  lake exe cache get > /cache/cache-get.out 2>&1
  tail -n 5 /cache/cache-get.out
  if grep -qE "(Built|Compiling) Mathlib" /cache/cache-get.out; then echo "cache-fill: Mathlib was compiled" >&2; exit 1; fi
  chmod -R a+rX /cache
'
echo "cache-fill: done; check it with: build/image/check.sh glassbox-lean:v4.37.0 $volume"
