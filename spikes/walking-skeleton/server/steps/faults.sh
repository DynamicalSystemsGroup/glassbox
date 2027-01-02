#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U2): `run.sh faults`. S0/WP7-R3's faults through the server binary, INSIDE the glassbox-skeleton container:
# the four faults each give no_result with a cause and no status; the client text for each shows no_result as neither proved,
# failed, unknown nor open (a planted renderer is caught); the wrong-shape check is structural; a late reply is dropped by
# request id (planted); the recycle and crash events; cancellation. Stand-in REPL and worker binaries of the crate are used.
set -eu
exec docker run --rm --init --name "glassbox-faults-$$" \
  -v "$CACHE_VOLUME:/cache:ro" -v "$REPO_ROOT:/work" -w /work \
  -e SERVER_TEST=faults \
  "$IMAGE" bash /work/spikes/walking-skeleton/server/inside/test.sh
