#!/usr/bin/env bash
# Rebuild the work from the repository alone (only committed files), inside the
# pinned image, then check every link against Lean. Spike 3, throwaway.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
IMAGE="$(sed -n 's/^image = "\(.*\)"/\1/p' "$REPO/glassbox.toml")"
IMAGE_ID="${IMAGE#*@}"   # spike: local image ID; v1: pull name@digest
docker run --rm -v "$REPO:/repo:ro" "$IMAGE_ID" bash -lc '
  set -euo pipefail
  export PATH=/opt/elan/bin:$PATH
  git config --global --add safe.directory "*"
  git clone -q /repo /tmp/rb && cd /tmp/rb
  echo "== commit: $(git rev-parse --short HEAD)"
  (cd lean && lake build 2>&1 | tail -2)
  (cd python && uv sync --frozen -q && shopt -s nullglob; for c in checks/[!_]*.py; do echo "== $c"; uv run -q python -m checks.$(basename $c .py); done)
  echo "== links"; (cd python && PATH=/opt/elan/bin:$PATH uv run -q python -m glassbox_links.check /tmp/rb)
'
