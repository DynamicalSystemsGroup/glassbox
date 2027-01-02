#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U4): step `planted-claims`. The four planted claims (sorry, user axiom, native_decide, partial def) and two
# extra plants (implemented_by, extern) through the Lean emitter, inside the container: each must come out with the status and floor
# item Lean gives, never plain proved; and the partial def claim must FAIL against an emitter that runs only `#print axioms`.
set -eu
. "$SPIKE_DIR/image/lib.sh"
in_container bash /work/spikes/walking-skeleton/lean-status/inside/run-claims.sh planted
