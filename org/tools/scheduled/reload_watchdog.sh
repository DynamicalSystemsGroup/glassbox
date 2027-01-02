#!/bin/sh
# Reload the watchdog's launchd agent when what it runs has changed: an event, not a person, does the reload.
#
# Run by the launchd agent glassbox-watchdog-reload (launchd/glassbox-watchdog-reload.plist), whose WatchPaths fire
# when the watchdog's worktree changes org/tools/scheduled, and once at load. When watchdog.py, watchdog.py.lock or the
# plist below differs from the last successful reload (or the installed plist was edited), it installs the plist in
# ~/Library/LaunchAgents and reloads the agent: bootout, then bootstrap, retried. The watchdog plist sets RunAtLoad, so
# a pass starts at once, and any new approval it needs (keychain access for gh, say) is asked for then.
#
# What is installed is this script's own plist (watchdog_plist, trigger_plist below), never the committed template. The
# template must render to exactly that plist, byte for byte from its <plist> line down, or the script refuses: the
# template is checked for drift, not trusted. The script is repository code run with the chief engineer's privileges,
# as watchdog.py is already, hourly, from the same worktree; it adds no privilege. It adds timing (a reload seconds after
# a change, at most once a minute), and it runs itself before any of its checks, so its own text is not checked. Before
# a reload it requires a clean worktree whose HEAD is on origin/dev, and a successful `watchdog.py --help`.
#
# Settings, from the environment: HOME, GLASSBOX_UV (the absolute path of uv), GLASSBOX_WORKTREE (the watchdog's
# dedicated worktree of dev), each an absolute path of letters, digits, space and / . _ - with no .. component. It
# touches only its two labels, their two plist files, and ~/.glassbox/watchdog-reload.* (a failed reload is also
# appended to ~/.glassbox/watchdog-failures.log, the watchdog's own failures log). It refuses, loading nothing, on a
# missing or malformed setting, a template that differs from its plist, a lint failure, a dirty or off-dev worktree, or
# a failed import check.
#
# Limits: after a bootstrap that fails all its attempts the agent stays unloaded until the next change under
# org/tools/scheduled (the trigger has no timer); the failure is logged and the exit is non-zero, and the stand-up's
# heartbeat check is the backstop. A reload during a watchdog pass ends that pass (it commits nothing; RunAtLoad starts
# another). A change to the trigger's own plist is installed only by running --install-trigger again.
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
for value in "$HOME" "$GLASSBOX_UV" "$GLASSBOX_WORKTREE"; do
	case "$value" in
	/*) ;;
	*) die "settings must be absolute paths; nothing changed" ;;
	esac
	case "$value" in
	*[!A-Za-z0-9/._\ -]*) die "a setting holds a character other than letters, digits, space and / . _ -; nothing changed" ;;
	esac
	case "/$value/" in
	*/../*) die "a setting has a .. component; nothing changed" ;;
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
BODY=$(mktemp "$STATE_DIR/watchdog-reload.XXXXXX")
trap 'rm -f "$TMP" "$BODY"' EXIT

log() {
	printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >>"$LOG"
}

header() {
	cat <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
EOF
}

# The plists this script installs, from their <plist> line down. The settings were checked above, so they substitute
# literally; a test keeps each equal to its committed template's rendering.
watchdog_plist() {
	cat <<EOF
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>glassbox-watchdog</string>
  <key>ProgramArguments</key>
  <array>
    <string>$GLASSBOX_UV</string>
    <string>run</string>
    <string>--script</string>
    <string>--locked</string>
    <string>--offline</string>
    <string>$SCHED/watchdog.py</string>
    <string>--root</string>
    <string>$GLASSBOX_WORKTREE</string>
    <string>--sync</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>HOME</key>
    <string>$HOME</string>
    <key>PATH</key>
    <string>$UV_DIR</string>
  </dict>
  <key>WorkingDirectory</key>
  <string>$GLASSBOX_WORKTREE</string>
  <key>StartInterval</key>
  <integer>3600</integer>
  <key>RunAtLoad</key>
  <true/>
  <key>StandardOutPath</key>
  <string>$HOME/.glassbox/watchdog.log</string>
  <key>StandardErrorPath</key>
  <string>$HOME/.glassbox/watchdog.log</string>
</dict>
</plist>
EOF
}

trigger_plist() {
	cat <<EOF
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>glassbox-watchdog-reload</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/sh</string>
    <string>$SCHED/reload_watchdog.sh</string>
  </array>
  <key>EnvironmentVariables</key>
  <dict>
    <key>HOME</key>
    <string>$HOME</string>
    <key>PATH</key>
    <string>/usr/bin:/bin</string>
    <key>GLASSBOX_UV</key>
    <string>$GLASSBOX_UV</string>
    <key>GLASSBOX_WORKTREE</key>
    <string>$GLASSBOX_WORKTREE</string>
  </dict>
  <key>WatchPaths</key>
  <array>
    <string>$SCHED</string>
    <string>$SCHED/launchd</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>ThrottleInterval</key>
  <integer>60</integer>
  <key>StandardOutPath</key>
  <string>$HOME/.glassbox/watchdog-reload.log</string>
  <key>StandardErrorPath</key>
  <string>$HOME/.glassbox/watchdog-reload.log</string>
</dict>
</plist>
EOF
}

# prepare TEMPLATE PLIST_FUNCTION: refuse unless TEMPLATE renders, from its <plist> line down, to exactly the script's
# plist; then write the script's header and plist into $TMP and lint it.
prepare() {
	[ -f "$1" ] || die "no template at $1; nothing changed"
	sed -e "s|__UV_DIR__|$UV_DIR|g" -e "s|__UV__|$GLASSBOX_UV|g" \
		-e "s|__HOME__|$HOME|g" -e "s|__WORKTREE__|$GLASSBOX_WORKTREE|g" "$1" |
		sed -n '/^<plist version="1.0">$/,$p' >"$BODY"
	"$2" | cmp -s - "$BODY" || die "the template $1 differs from the plist this script installs; nothing changed"
	{
		header
		"$2"
	} >"$TMP"
	plutil -lint "$TMP" >/dev/null 2>&1 || die "plutil lint failed for the plist of $1; nothing changed"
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
# recorded in the watchdog's failures log.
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
		[ "$n" -lt "$ATTEMPTS" ] && sleep "$WAIT"
	done
	printf '%s reload_watchdog: launchctl bootstrap failed %s times for %s; the agent is not loaded\n' \
		"$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$ATTEMPTS" "$1" >>"$FAILURES"
	die "launchctl bootstrap failed $ATTEMPTS times for $1; recorded in $FAILURES"
}

if [ "${1:-}" = "--install-trigger" ]; then
	prepare "$SCHED/launchd/glassbox-watchdog-reload.plist" trigger_plist
	reload glassbox-watchdog-reload
	log "installed glassbox-watchdog-reload"
	exit 0
fi

prepare "$SCHED/launchd/glassbox-watchdog.plist" watchdog_plist
FINGERPRINT=$(cat "$TMP" "$SCHED/watchdog.py" "$SCHED/watchdog.py.lock" | cksum | tr -s ' ' '-')
if [ -f "$STATE" ] && [ "$(cat "$STATE")" = "$FINGERPRINT" ] && cmp -s "$TMP" "$AGENTS/glassbox-watchdog.plist"; then
	exit 0
fi
verify_worktree
reload glassbox-watchdog
printf '%s\n' "$FINGERPRINT" >"$STATE"
log "reloaded glassbox-watchdog (fingerprint $FINGERPRINT); RunAtLoad starts a pass now"
