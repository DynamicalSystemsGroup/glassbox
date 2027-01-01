#!/usr/bin/env bash
# THROWAWAY SPIKE FIXTURE (S0/WP7): a host-side step; builds run in the container.
set -eu
in_container cargo build --release
in_container sh -c 'cd /cache/project && lake build GlassboxProbe'
docker run --rm --name "glassbox-sample-$$" -v glassbox-skeleton-mathlib:/cache "$IMAGE" uname -m
