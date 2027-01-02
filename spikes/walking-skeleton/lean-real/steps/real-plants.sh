#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U6): step `real-plants`. The real-number claims and the planted claims of R4 through U4's emitter (no export route),
# each compared with the plant table (lean-real/test/expected.txt), inside the container. Not named by the scope; a helper of U6's tests.
set -eu
. "$SPIKE_DIR/image/lib.sh"
in_container bash /work/spikes/walking-skeleton/lean-real/inside/run-plants.sh
