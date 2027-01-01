#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U2): the no-status-parse scan. `scan.sh ROOT` looks at every Rust, Python and shell source under ROOT (the spike
# directory, or a scratch copy of its layout) for a line that compares, matches or parses a status value (patterns in
# scan-patterns.txt, the words in scan-words.txt). Each finding is printed as `status-compared PATH:LINE: NAME: TEXT` and any
# finding, or any symbolic link, makes it exit 1. A text scan against our own agents, not a security boundary.
#
# Not scanned: Lean sources (Lean computes status; that is the point), build output, and TEST CODE in exactly two places, named
# in exempt() below: lean-status/test/ (the emitter's own tests, which must name statuses) and server/tests/ (this crate's tests).
# The exemption is an exact path prefix: a directory or file that only looks like test code is scanned.
set -u
root=${1:?usage: scan.sh ROOT}
here=$(cd "$(dirname "$0")" && pwd)
words=$(cat "$here/scan-words.txt")
root=${root%/}

exempt() { # $1: path relative to ROOT
  case "$1" in
    lean-status/test/*) return 0 ;;
    server/tests/*) return 0 ;;
  esac
  return 1
}

plang=(); pname=(); pere=()
while IFS= read -r line; do
  case "$line" in ''|'#'*) continue ;; esac
  lang=${line%%@@*}; rest=${line#*@@}; name=${rest%%@@*}; ere=${rest#*@@}
  plang+=("$lang"); pname+=("$name"); pere+=("${ere//@W@/$words}")
done < "$here/scan-patterns.txt"

found=0
prune=( \( -name target -o -name .venv -o -name .lake -o -name results -o -name node_modules -o -name .git \) -prune -o )

# A symbolic link could carry a file into or out of the exempt directories: none is allowed.
while IFS= read -r -d '' l; do
  echo "status-compared ${l#"$root"/}: symlink: symbolic links are not allowed in the scanned tree"
  found=1
done < <(find "$root" "${prune[@]}" -type l -print0)

while IFS= read -r -d '' f; do
  rel=${f#"$root"/}
  if exempt "$rel"; then continue; fi
  case "$f" in *.rs) lang=rs ;; *.py) lang=py ;; *.sh|*.bash) lang=sh ;; *) continue ;; esac
  for i in "${!pere[@]}"; do
    [ "${plang[$i]}" = "$lang" ] || continue
    hits=$(grep -nE -e "${pere[$i]}" -- "$f" | grep -vE '^[0-9]+:[[:space:]]*(//|#)')
    if [ -n "$hits" ]; then
      while IFS= read -r h; do
        echo "status-compared $rel:${h%%:*}: ${pname[$i]}: ${h#*:}"
      done <<< "$hits"
      found=1
    fi
  done
done < <(find "$root" "${prune[@]}" -type f \( -name '*.rs' -o -name '*.py' -o -name '*.sh' -o -name '*.bash' \) -print0)

[ "$found" -eq 0 ]
