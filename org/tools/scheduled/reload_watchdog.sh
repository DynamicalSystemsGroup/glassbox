#!/bin/sh
# Reload the watchdog's launchd agent when what it runs has changed: an event, not a person, does the reload.
#
# Run by the launchd agent glassbox-watchdog-reload (launchd/glassbox-watchdog-reload.plist), whose WatchPaths fire
# when the watchdog's worktree changes org/tools/scheduled, and once at load. It renders the committed template
# launchd/glassbox-watchdog.plist with this machine's values, and when the rendering, watchdog.py or watchdog.py.lock
# differs from the last successful reload (or the installed plist was edited), it installs the rendering in
# ~/Library/LaunchAgents and reloads the agent: bootout, then bootstrap. The watchdog plist sets RunAtLoad, so a pass
# starts at once, and any new approval it needs (keychain access for gh, say) is asked for then, not hours later.
#
# Settings, from the environment: HOME, GLASSBOX_UV (the absolute path of uv), GLASSBOX_WORKTREE (the watchdog's
# dedicated worktree of dev). It touches only its two labels, their two plist files, and ~/.glassbox/watchdog-reload.*.
# It refuses, touching nothing, when a setting is missing, a placeholder is left after rendering, or plutil's lint fails.
#
# One-time install, by the chief engineer: run this script with --install-trigger (same settings). It installs and
# loads glassbox-watchdog-reload itself, whose RunAtLoad then runs this script once, reloading the watchdog.
set -eu

die() {
	printf 'reload_watchdog: %s\n' "$*" >&2
	exit 1
}

[ -n "${HOME:-}" ] || die "HOME is not set"
[ -n "${GLASSBOX_UV:-}" ] || die "GLASSBOX_UV is not set"
[ -n "${GLASSBOX_WORKTREE:-}" ] || die "GLASSBOX_WORKTREE is not set"

SCHED="$GLASSBOX_WORKTREE/org/tools/scheduled"
AGENTS="$HOME/Library/LaunchAgents"
STATE_DIR="$HOME/.glassbox"
STATE="$STATE_DIR/watchdog-reload.state"
LOG="$STATE_DIR/watchdog-reload.log"
UV_DIR=$(dirname "$GLASSBOX_UV")
DOMAIN="gui/$(id -u)"

mkdir -p "$STATE_DIR" "$AGENTS"
TMP=$(mktemp "$STATE_DIR/watchdog-reload.XXXXXX")
trap 'rm -f "$TMP"' EXIT

log() {
	printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >>"$LOG"
}

# render TEMPLATE: write the template with this machine's values into $TMP, refusing a leftover placeholder or a
# plist that fails lint.
render() {
	sed -e "s|__UV_DIR__|$UV_DIR|g" -e "s|__UV__|$GLASSBOX_UV|g" -e "s|__HOME__|$HOME|g" \
		-e "s|__WORKTREE__|$GLASSBOX_WORKTREE|g" "$1" >"$TMP"
	if grep -q '__[A-Z][A-Z_]*__' "$TMP"; then
		die "a placeholder is left after rendering $1; nothing changed"
	fi
	plutil -lint "$TMP" >/dev/null 2>&1 || die "plutil lint failed for the rendering of $1; nothing changed"
}

# reload LABEL: install $TMP as LABEL's plist and reload that agent.
reload() {
	target="$AGENTS/$1.plist"
	chmod 644 "$TMP"
	mv "$TMP" "$target"
	launchctl bootout "$DOMAIN/$1" 2>/dev/null || true
	launchctl bootstrap "$DOMAIN" "$target" || die "launchctl bootstrap failed for $1; the next trigger retries"
}

if [ "${1:-}" = "--install-trigger" ]; then
	render "$SCHED/launchd/glassbox-watchdog-reload.plist"
	reload glassbox-watchdog-reload
	log "installed glassbox-watchdog-reload"
	exit 0
fi

render "$SCHED/launchd/glassbox-watchdog.plist"
FINGERPRINT=$(cat "$TMP" "$SCHED/watchdog.py" "$SCHED/watchdog.py.lock" | cksum | tr -s ' ' '-')
if [ -f "$STATE" ] && [ "$(cat "$STATE")" = "$FINGERPRINT" ] && cmp -s "$TMP" "$AGENTS/glassbox-watchdog.plist"; then
	exit 0
fi
reload glassbox-watchdog
printf '%s\n' "$FINGERPRINT" >"$STATE"
log "reloaded glassbox-watchdog (fingerprint $FINGERPRINT); RunAtLoad starts a pass now"
