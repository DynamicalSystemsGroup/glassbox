#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U3): runs INSIDE the container. Build with warnings denied, test, then measure.
# rustfmt and clippy are not in the image (rustup minimal profile): Tier 0's fmt and clippy are not run here; see pool/log.md.
set -eu
export CARGO_TARGET_DIR=/tmp/glassbox-pool-target
export RUSTFLAGS="-D warnings"
cd /work/spikes/walking-skeleton/pool
cargo build --offline --all-targets
echo "== cargo test"
cargo test --offline -- --test-threads=2
if [ "${POOL_MODE:-all}" = "test-only" ]; then exit 0; fi
echo "== measure"
mkdir -p /work/spikes/walking-skeleton/results
cargo run --offline --release --bin measure -- /work/spikes/walking-skeleton/results/pool.json
