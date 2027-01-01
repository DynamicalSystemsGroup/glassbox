#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U2): `run.sh passthrough`. S0/WP7-R2's behavioural check, independent of the source scan, INSIDE the
# glassbox-skeleton container: a stand-in for the Lean-side emitter sends a status value no component has seen (`status-xyz`),
# a floor item likewise and a reflection text with a planted marker, and all three arrive unchanged at the MCP client.
set -eu
exec docker run --rm --init --name "glassbox-passthrough-$$" \
  -v "$CACHE_VOLUME:/cache:ro" -v "$REPO_ROOT:/work" -w /work \
  -e SERVER_TEST=passthrough \
  "$IMAGE" bash /work/spikes/walking-skeleton/server/inside/test.sh
