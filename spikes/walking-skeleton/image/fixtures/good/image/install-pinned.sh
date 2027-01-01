#!/bin/sh
# THROWAWAY SPIKE FIXTURE (S0/WP7): fetches one pinned installer and checks its hash in the same command.
set -eu
curl -fsSLo /tmp/installer "$URL" && echo "$SHA  /tmp/installer" | sha256sum -c -
