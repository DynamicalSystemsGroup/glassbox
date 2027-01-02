#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U2): runs INSIDE the glassbox-skeleton container. Builds the server crate with warnings denied, then runs
# the named integration test (faults, passthrough, streaming) or, with no name, every test. One test thread: the timing
# assertions compare arrivals, so they must not compete for the CPU with each other.
# rustfmt and clippy are not in the image (rustup minimal profile): Tier 0's fmt and clippy are not run here; see server/log.md.
set -eu
export CARGO_TARGET_DIR=/tmp/glassbox-server-target
export RUSTFLAGS="-D warnings"
cd /work/spikes/walking-skeleton/server
cargo build --offline --all-targets
if [ -n "${SERVER_TEST:-}" ]; then
  cargo test --offline --test "$SERVER_TEST" -- --test-threads=1
else
  cargo test --offline --no-fail-fast -- --test-threads=1
fi
