# THROWAWAY SPIKE (S0/WP7-U1): sourced by steps that run containers. run.sh sets IMAGE, CACHE_VOLUME, REPO_ROOT, SPIKE_DIR.
# Every container runs with --rm and a glassbox- name; the only mounts are the repository (the worktree) at /work and the
# named cache volume at /cache. NETWORK=none gives a container with its network disabled.
in_container() {
  docker run --rm --name "glassbox-$(basename "$0" .sh)-$$" ${NETWORK:+--network "$NETWORK"} -v "$CACHE_VOLUME:/cache" -v "$REPO_ROOT:/work" -w /work "$IMAGE" "$@"
}
# Append one line to this unit's log.
log_line() { printf '%s\n' "$*" >> "$SPIKE_DIR/image/log.md"; }
