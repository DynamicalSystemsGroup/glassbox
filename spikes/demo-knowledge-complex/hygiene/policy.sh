#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP25-U9, R10): sourced by every step that starts a container. Bash 3.2 compatible.
# The one launch path: `policy_docker_run --scratch DIR --name N --image I [--workdir W] [--mount SRC DST MODE]...
# [--env K=V]... -- COMMAND...`. A step passes a structured request, never docker flags. hygiene/mountpolicy.py decides and
# writes the only docker argument list it knows (NUL-separated); this function runs `docker` with exactly that list, and only
# if the policy exited 0 and wrote a non-empty list starting `run`. Anything else (a refusal, a crash, an empty or missing or
# exit-0-and-silent policy program, a list that does not start `run`) starts nothing, prints `MOUNT-REFUSED ...` on stderr and
# returns 126. `run.sh hygiene` checks, as a hint, that no `docker run` in the package is written outside this function.
HYGIENE_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

policy_docker_run() {
  _pd_proj=${SPIKE_DIR:-$(cd "$HYGIENE_DIR/.." && pwd)}
  _pd_out=$(mktemp "${TMPDIR:-/tmp}/glassbox-policy.XXXXXX") || { echo "MOUNT-REFUSED no-verdict: no temporary file for the policy's answer" >&2; return 126; }
  _pd_err=$(mktemp "${TMPDIR:-/tmp}/glassbox-policy.XXXXXX") || { rm -f "$_pd_out"; echo "MOUNT-REFUSED no-verdict: no temporary file" >&2; return 126; }
  UV_PYTHON_PREFERENCE=only-managed uv run --frozen --offline --project "$_pd_proj" python -I "$HYGIENE_DIR/mountpolicy.py" "$@" >"$_pd_out" 2>"$_pd_err"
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
