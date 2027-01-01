#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U2): the no-status-parse scan. `scan.sh ROOT` looks at every Rust, Python and shell source under ROOT (the spike
# directory, or a scratch copy of its layout) for a line that compares, matches or parses a status value (patterns in
# scan-patterns.txt, the words in scan-words.txt, matched without regard to case). Each finding is printed as
# `status-compared PATH:LINE: NAME: TEXT` and any finding, or any symbolic link, makes it exit 1. A text scan against our own
# agents, not a security boundary.
#
# Not scanned: Lean sources (Lean computes status; that is the point), build output (only `target`, `.venv`, `.lake` and
# `node_modules` directly under a top-level directory of ROOT, and `results` and `.git` at ROOT: a directory of such a name
# anywhere deeper is scanned), and TEST CODE in exactly two places, named in exempt() below: lean-status/test/ (the emitter's own
# tests, which must name statuses) and server/tests/ (this crate's tests). The exemption is an exact path prefix: a directory or
# file that only looks like test code is scanned, and product code cannot pull an exempt file in (`#[path]` and `include!` are findings).
# A pattern's language may carry a path scope (`rs:server/src/`): it then applies only to files under that prefix.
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

plang=(); pscope=(); pname=(); pere=()
while IFS= read -r line; do
  case "$line" in ''|'#'*) continue ;; esac
  lang=${line%%@@*}; rest=${line#*@@}; name=${rest%%@@*}; ere=${rest#*@@}
  scope=""
  case "$lang" in *:*) scope=${lang#*:}; lang=${lang%%:*} ;; esac
  plang+=("$lang"); pscope+=("$scope"); pname+=("$name"); pere+=("${ere//@W@/$words}")
done < "$here/scan-patterns.txt"

found=0
prune=()
for d in "$root"/*/; do
  d=${d%/}
  [ -d "$d" ] || continue
  for b in target .venv .lake node_modules; do prune+=(-path "$d/$b" -prune -o); done
done
prune+=(-path "$root/results" -prune -o -path "$root/.git" -prune -o)

# A symbolic link could carry a file into or out of the exempt directories: none is allowed.
while IFS= read -r -d '' l; do
  echo "status-compared ${l#"$root"/}: symlink: symbolic links are not allowed in the scanned tree"
  found=1
done < <(find "$root" "${prune[@]}" -type l -print0)

while IFS= read -r -d '' f; do
  rel=${f#"$root"/}
  if exempt "$rel"; then continue; fi
  case "$f" in *.rs) lang=rs; comment='//' ;; *.py) lang=py; comment='#' ;; *.sh|*.bash) lang=sh; comment='#' ;; *) continue ;; esac
  for i in "${!pere[@]}"; do
    [ "${plang[$i]}" = "$lang" ] || continue
    if [ -n "${pscope[$i]}" ]; then
      case "$rel" in "${pscope[$i]}"*) ;; *) continue ;; esac
    fi
    hits=$(grep -nEi -e "${pere[$i]}" -- "$f" | grep -vE "^[0-9]+:[[:space:]]*$comment")
    if [ -n "$hits" ]; then
      while IFS= read -r h; do
        echo "status-compared $rel:${h%%:*}: ${pname[$i]}: ${h#*:}"
      done <<< "$hits"
      found=1
    fi
  done
done < <(find "$root" "${prune[@]}" -type f \( -name '*.rs' -o -name '*.py' -o -name '*.sh' -o -name '*.bash' \) -print0)

[ "$found" -eq 0 ]
