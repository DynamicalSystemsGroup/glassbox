#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U4): step `smoke`. The smoke claim `n - 1 + 1 = n` through the Lean emitter, inside the container:
# with `0 < n` it is proved, without it the reply quotes Lean's own counterexample at n = 0. Exits 0 only if every expectation met.
set -eu
. "$SPIKE_DIR/image/lib.sh"
in_container bash /work/spikes/walking-skeleton/lean-status/inside/run-claims.sh smoke
