#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U2): `run.sh server-test`. Every test of the server crate (the unit tests of its JSON, the faults,
# the passthrough, streaming and concurrency), INSIDE the glassbox-skeleton container.
set -eu
exec docker run --rm --init --name "glassbox-server-test-$$" \
  -v "$CACHE_VOLUME:/cache:ro" -v "$REPO_ROOT:/work" -w /work \
  "$IMAGE" bash /work/spikes/walking-skeleton/server/inside/test.sh
