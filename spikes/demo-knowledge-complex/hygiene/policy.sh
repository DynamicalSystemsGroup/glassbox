#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U9, R10): sourced by every step that starts a container. Bash 3.2 compatible.
# The one launch path: `policy_docker_run [--scratch-id ID] --name N --image I [--workdir W] [--mount SRC DST MODE]...
# [--env K=V]... -- COMMAND...`. A step passes a structured request, never docker flags. hygiene/mountpolicy.py decides and
# writes the only docker argument list it knows (NUL-separated); this function runs `docker` with exactly that list, and only
# if the policy exited 0 and wrote a non-empty list starting `run`. Anything else (a refusal, a crash, an empty or missing or
# exit-0-and-silent policy program, a list that does not start `run`) starts nothing, prints `MOUNT-REFUSED ...` on stderr and
# returns 126. `run.sh hygiene` checks, as a hint, that no `docker run` in the package is written outside this function.
HYGIENE_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

# policy_scratch_new PLACE (lean|bridge): the policy makes a fresh scratch directory; sets POLICY_SCRATCH_ID and POLICY_SCRATCH.
# Nothing else makes a scratch: a step never names a scratch path to the policy. Returns 1 (and sets nothing) on any failure.
policy_scratch_new() {
  POLICY_SCRATCH_ID=""; POLICY_SCRATCH=""
  _ps_proj=${SPIKE_DIR:-$(cd "$HYGIENE_DIR/.." && pwd)}
  _ps_out=$(UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project "$_ps_proj" python -I "$HYGIENE_DIR/mountpolicy.py" scratch-new "$1") || {
    echo "MOUNT-REFUSED no-verdict: the policy made no scratch for '$1'" >&2; return 1; }
  _ps_id=$(printf '%s\n' "$_ps_out" | sed -n 1p); _ps_path=$(printf '%s\n' "$_ps_out" | sed -n 2p)
  case "$_ps_id" in "$1".*) ;; *) echo "MOUNT-REFUSED no-verdict: the policy's scratch answer is not an id" >&2; return 1 ;; esac
  [ -n "$_ps_path" ] && [ -d "$_ps_path" ] || { echo "MOUNT-REFUSED no-verdict: the policy's scratch is not a directory" >&2; return 1; }
  POLICY_SCRATCH_ID=$_ps_id; POLICY_SCRATCH=$_ps_path
}

# policy_run_new: the policy makes a run id; sets POLICY_RUN_ID. Every container the policy starts is labelled with this package
# and a run id (F6); a launch that sets no POLICY_RUN_ID still gets one the policy makes for it. Returns 1 on any failure.
policy_run_new() {
  POLICY_RUN_ID=""
  _pr_proj=${SPIKE_DIR:-$(cd "$HYGIENE_DIR/.." && pwd)}
  _pr_id=$(UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project "$_pr_proj" python -I "$HYGIENE_DIR/mountpolicy.py" run-new) || {
    echo "MOUNT-REFUSED no-verdict: the policy made no run id" >&2; return 1; }
  case "$_pr_id" in run.????????) ;; *) echo "MOUNT-REFUSED no-verdict: the policy's run id is not an id" >&2; return 1 ;; esac
  POLICY_RUN_ID=$_pr_id
}

policy_docker_run() {
  _pd_proj=${SPIKE_DIR:-$(cd "$HYGIENE_DIR/.." && pwd)}
  _pd_runid=()
  [ -n "${POLICY_RUN_ID:-}" ] && _pd_runid=(--run-id "$POLICY_RUN_ID")
  _pd_out=$(mktemp "${TMPDIR:-/tmp}/glassbox-policy.XXXXXX") || { echo "MOUNT-REFUSED no-verdict: no temporary file for the policy's answer" >&2; return 126; }
  _pd_err=$(mktemp "${TMPDIR:-/tmp}/glassbox-policy.XXXXXX") || { rm -f "$_pd_out"; echo "MOUNT-REFUSED no-verdict: no temporary file" >&2; return 126; }
  UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project "$_pd_proj" python -I "$HYGIENE_DIR/mountpolicy.py" ${_pd_runid[@]+"${_pd_runid[@]}"} "$@" >"$_pd_out" 2>"$_pd_err"
  _pd_rc=$?
  _pd_args=()
  while IFS= read -r -d '' _pd_a; do _pd_args[${#_pd_args[@]}]=$_pd_a; done < "$_pd_out"
  _pd_refusals=$(grep '^MOUNT-REFUSED' "$_pd_err")
  [ -n "$_pd_refusals" ] && printf '%s\n' "$_pd_refusals" >&2
  rm -f "$_pd_out" "$_pd_err"
  if [ "$_pd_rc" -ne 0 ] || [ "${#_pd_args[@]}" -eq 0 ] || [ "${_pd_args[0]}" != run ]; then
    [ -n "$_pd_refusals" ] || echo "MOUNT-REFUSED no-verdict: the policy (exit $_pd_rc, ${#_pd_args[@]} arguments) did not give a launch to run" >&2
    return 126
  fi
  docker "${_pd_args[@]}"
}
