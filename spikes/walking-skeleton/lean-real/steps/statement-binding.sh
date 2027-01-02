#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U6): step `statement-binding`. The planted statement rewrite (a global macro_rules in the claim file) must not be accepted in
# either form, and the control must be: inside the container, network disabled, cache volume read-only (lean-real/test/expected-binding.txt).
set -eu
exec docker run --rm --init --name "glassbox-statement-binding-$$" --network none \
  -v "$CACHE_VOLUME:/cache:ro" -v "$REPO_ROOT:/work" -w /work -e LP_TEST=binding \
  "$IMAGE" bash /work/spikes/walking-skeleton/lean-real/inside/library-process.sh
