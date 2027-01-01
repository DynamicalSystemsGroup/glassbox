#!/bin/sh
# Reload the watchdog's launchd agent when what it runs has changed: an event, not a person, does the reload.
#
# Run by the launchd agent glassbox-watchdog-reload (launchd/glassbox-watchdog-reload.plist), whose WatchPaths fire
# when the watchdog's worktree changes org/tools/scheduled, and once at load. It renders the committed template
# launchd/glassbox-watchdog.plist with this machine's values, and when the rendering, watchdog.py or watchdog.py.lock
# differs from the last successful reload (or the installed plist was edited), it installs the rendering in
# ~/Library/LaunchAgents and reloads the agent: bootout, then bootstrap, retried. The watchdog plist sets RunAtLoad, so
# a pass starts at once, and any new approval it needs (keychain access for gh, say) is asked for then.
#
# What it may load is fixed here, not by the repository: the rendered plist must carry exactly the expected Label, no
# Program key, and ProgramArguments equal to the allow-listed shape (uv running the worktree's watchdog.py, or /bin/sh
# running this script). So a change merged to dev can change when the agent runs, never what it runs: watchdog.py
# already runs hourly from this worktree. Before loading, it also requires a clean worktree whose HEAD is on origin/dev,
# and a successful import check of watchdog.py (`--help`).
#
# Settings, from the environment: HOME, GLASSBOX_UV (the absolute path of uv), GLASSBOX_WORKTREE (the watchdog's
# dedicated worktree of dev). It touches only its two labels, their two plist files, and ~/.glassbox/watchdog-reload.*
# (a failed reload is also appended to ~/.glassbox/watchdog-failures.log). It refuses, loading nothing, on a missing
# setting, a setting that is not an absolute path of plain characters, a leftover placeholder, a lint failure, a foreign Label or command, a dirty or off-dev worktree, or a failed
# import check.
#
# One-time install, by the chief engineer: run this script with --install-trigger (same settings). It installs and
# loads glassbox-watchdog-reload itself, whose RunAtLoad then runs this script once, reloading the watchdog. A change
# to the trigger's own plist is installed only by running --install-trigger again.
set -eu

die() {
	printf 'reload_watchdog: %s\n' "$*" >&2
	exit 1
}

[ -n "${HOME:-}" ] || die "HOME is not set"
[ -n "${GLASSBOX_UV:-}" ] || die "GLASSBOX_UV is not set"
[ -n "${GLASSBOX_WORKTREE:-}" ] || die "GLASSBOX_WORKTREE is not set"
for value in "$HOME" "$GLASSBOX_UV" "$GLASSBOX_WORKTREE"; do
	case "$value" in
	/*) ;;
	*) die "settings must be absolute paths; nothing changed" ;;
	esac
	case "$value" in
	*[!A-Za-z0-9/._\ -]*) die "a setting holds a character other than letters, digits, space and / . _ -; nothing changed" ;;
	esac
done

SCHED="$GLASSBOX_WORKTREE/org/tools/scheduled"
AGENTS="$HOME/Library/LaunchAgents"
STATE_DIR="$HOME/.glassbox"
STATE="$STATE_DIR/watchdog-reload.state"
LOG="$STATE_DIR/watchdog-reload.log"
FAILURES="$STATE_DIR/watchdog-failures.log"
UV_DIR=$(dirname "$GLASSBOX_UV")
DOMAIN="gui/$(id -u)"
ATTEMPTS=5
WAIT="${GLASSBOX_RELOAD_WAIT:-2}"

mkdir -p "$STATE_DIR" "$AGENTS"
TMP=$(mktemp "$STATE_DIR/watchdog-reload.XXXXXX")
trap 'rm -f "$TMP"' EXIT

log() {
	printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >>"$LOG"
}

# render TEMPLATE: write the template with this machine's values into $TMP, refusing a leftover placeholder or a
# plist that fails lint.
render() {
	[ -f "$1" ] || die "no template at $1; nothing changed"
	# The settings were checked above to hold no sed or XML special character, so they substitute literally.
	sed -e "s|__UV_DIR__|$UV_DIR|g" -e "s|__UV__|$GLASSBOX_UV|g" \
		-e "s|__HOME__|$HOME|g" -e "s|__WORKTREE__|$GLASSBOX_WORKTREE|g" "$1" >"$TMP"
	if grep -q '__[A-Z][A-Z_]*__' "$TMP"; then
		die "a placeholder is left after rendering $1; nothing changed"
	fi
	plutil -lint "$TMP" >/dev/null 2>&1 || die "plutil lint failed for the rendering of $1; nothing changed"
}

# strings_after KEY: the <string> values that follow <key>KEY</key> in $TMP, up to the next <key> at that depth, one
# per line (the plists here have one string per line).
strings_after() {
	awk -v key="<key>$1</key>" '
		index($0, key) { on = 1; next }
		on && /<key>/ { exit }
		on && /<string>/ { s = $0; sub(/.*<string>/, "", s); sub(/<\/string>.*/, "", s); print s }
		on && /<\/array>/ { exit }
	' "$TMP"
}

# allow LABEL EXPECTED_ARGS: refuse unless $TMP names exactly LABEL, has no Program key, and its ProgramArguments are
# exactly EXPECTED_ARGS (newline-separated).
allow() {
	[ "$(grep -c '<key>Label</key>' "$TMP")" = 1 ] || die "the rendering must have exactly one Label; nothing changed"
	label=$(strings_after Label | head -n 1)
	[ "$label" = "$1" ] || die "the rendering's Label is '$label', not '$1'; nothing changed"
	if grep -q '<key>Program</key>' "$TMP"; then
		die "the rendering has a Program key; nothing changed"
	fi
	[ "$(strings_after ProgramArguments)" = "$2" ] || die "the rendering's ProgramArguments are not the allowed command for $1; nothing changed"
}

# verify_worktree: refuse unless the worktree is clean, its HEAD is on origin/dev, and watchdog.py imports.
verify_worktree() {
	[ -z "$(git -C "$GLASSBOX_WORKTREE" status --porcelain)" ] || die "the worktree has uncommitted changes; nothing changed"
	git -C "$GLASSBOX_WORKTREE" merge-base --is-ancestor HEAD origin/dev 2>/dev/null ||
		die "the worktree's HEAD is not on origin/dev; nothing changed"
	(cd "$GLASSBOX_WORKTREE" && "$GLASSBOX_UV" run --script --locked --offline "$SCHED/watchdog.py" --help >/dev/null 2>&1) ||
		die "watchdog.py failed its import check (--help); nothing changed"
}

# reload LABEL: install $TMP as LABEL's plist and reload that agent, retrying the bootstrap; a final failure is
# recorded where the watchdog's failures are.
reload() {
	target="$AGENTS/$1.plist"
	chmod 644 "$TMP"
	mv "$TMP" "$target"
	launchctl bootout "$DOMAIN/$1" 2>/dev/null || true
	n=0
	while [ "$n" -lt "$ATTEMPTS" ]; do
		if launchctl bootstrap "$DOMAIN" "$target"; then
			return 0
		fi
		n=$((n + 1))
		sleep "$WAIT"
	done
	printf '%s reload_watchdog: launchctl bootstrap failed %s times for %s; the agent is not loaded\n' \
		"$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$ATTEMPTS" "$1" >>"$FAILURES"
	die "launchctl bootstrap failed $ATTEMPTS times for $1; recorded in $FAILURES"
}

WATCHDOG_ARGS="$GLASSBOX_UV
run
--script
--locked
--offline
$SCHED/watchdog.py
--root
$GLASSBOX_WORKTREE
--sync"
TRIGGER_ARGS="/bin/sh
$SCHED/reload_watchdog.sh"

if [ "${1:-}" = "--install-trigger" ]; then
	render "$SCHED/launchd/glassbox-watchdog-reload.plist"
	allow glassbox-watchdog-reload "$TRIGGER_ARGS"
	reload glassbox-watchdog-reload
	log "installed glassbox-watchdog-reload"
	exit 0
fi

render "$SCHED/launchd/glassbox-watchdog.plist"
allow glassbox-watchdog "$WATCHDOG_ARGS"
FINGERPRINT=$(cat "$TMP" "$SCHED/watchdog.py" "$SCHED/watchdog.py.lock" | cksum | tr -s ' ' '-')
if [ -f "$STATE" ] && [ "$(cat "$STATE")" = "$FINGERPRINT" ] && cmp -s "$TMP" "$AGENTS/glassbox-watchdog.plist"; then
	exit 0
fi
verify_worktree
reload glassbox-watchdog
printf '%s\n' "$FINGERPRINT" >"$STATE"
log "reloaded glassbox-watchdog (fingerprint $FINGERPRINT); RunAtLoad starts a pass now"
