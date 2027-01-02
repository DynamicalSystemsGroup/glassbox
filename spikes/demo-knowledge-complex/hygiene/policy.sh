#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U3c, R10): sourced by every step that starts a container. Bash 3.2 compatible.
# The one launch path: `policy_docker_run SCRATCH <docker run arguments>` asks hygiene/mountpolicy.py (the one policy, in
# Python) about the intended arguments, and starts the container only if it allows them; otherwise it prints each
# `MOUNT-REFUSED <code>: ...` on stderr, starts nothing and returns 126. SCRATCH is the run's own scratch directory, the
# only place a writable mount may come from ("" allows none). `run.sh hygiene` checks, as a hint, that no `docker run` in
# the package is written outside this function.
HYGIENE_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# mount_policy_check SCRATCH args...: exit 0 if the docker run arguments are allowed, 1 (with the reasons) if not.
mount_policy_check() {
  _mp_scratch=$1; shift
  _mp_proj=${SPIKE_DIR:-$(cd "$HYGIENE_DIR/.." && pwd)}
  if [ -n "$_mp_scratch" ]; then
    UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project "$_mp_proj" python -I "$HYGIENE_DIR/mountpolicy.py" --scratch "$_mp_scratch" -- docker run "$@"
  else
    UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project "$_mp_proj" python -I "$HYGIENE_DIR/mountpolicy.py" -- docker run "$@"
  fi
}

# policy_docker_run SCRATCH args...: check, then (only if allowed) `docker run args...`; 126 if refused.
policy_docker_run() {
  _pd_scratch=$1; shift
  mount_policy_check "$_pd_scratch" "$@" || return 126
  docker run "$@"
}
