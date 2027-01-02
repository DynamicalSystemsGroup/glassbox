#!/bin/bash
# Decides whether the image workflow has work to do (S0/WP26-U6). Prints `run=true` or `run=false`; the workflow
# appends that line to $GITHUB_OUTPUT.
#
# Environment: EVENT_NAME (the event), REF (the pushed ref), BEFORE and SHA (the range: the push's before and after,
# or a pull request's base and head). Run from a checkout with enough history to hold BEFORE.
#
# It runs when: the trigger is manual; the push is to main; the range cannot be read (a new branch, an unknown base,
# shallow history: it fails toward running); or a file in the range is under build/, src/ or tests/slice/, or is this
# workflow. A push that only touches records, documents or other workflows does not run it.
set -u
event=${EVENT_NAME:-}
ref=${REF:-}
before=${BEFORE:-}
sha=${SHA:-HEAD}

yes() { echo "run=true"; exit 0; }

[ "$event" = workflow_dispatch ] && yes
[ "$event" = push ] && [ "$ref" = refs/heads/main ] && yes
case "$before" in "" | 0000000000000000000000000000000000000000) yes ;; esac
files=$(git diff --name-only "$before" "$sha" 2> /dev/null) || yes
if printf '%s\n' "$files" | grep -Eq '^(build/|src/|tests/slice/|\.github/workflows/image\.yml$)'; then
  yes
fi
echo "run=false"
