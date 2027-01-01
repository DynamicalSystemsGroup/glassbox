#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U2): runs INSIDE the container. First the scan over the real spike tree (must be clean), then each planted
# case of server/planted/cases.txt, made in a scratch directory (never in the repository). Every case states what the scan must do;
# any difference is a FAIL and the script exits 1.
set -u
here=$(cd "$(dirname "$0")" && pwd)
spike=$(cd "$here/../.." && pwd)
scratch=$(mktemp -d /tmp/glassbox-nsp.XXXXXX) || exit 2
trap 'rm -rf "$scratch"' EXIT
fails=0

echo "== the real tree: $spike"
out=$(bash "$here/scan.sh" "$spike" 2>&1); rc=$?
if [ "$rc" -eq 0 ]; then
  echo "PASS real tree: clean, exit 0"
else
  echo "FAIL real tree: exit $rc"; printf '%s\n' "$out"; fails=$((fails + 1))
fi

echo "== planted cases"
n=0
while IFS= read -r line; do
  case "$line" in ''|'#'*) continue ;; esac
  name=${line%%@@*}; rest=${line#*@@}
  dest=${rest%%@@*}; rest=${rest#*@@}
  expect=${rest%%@@*}; content=${rest#*@@}
  n=$((n + 1))
  root="$scratch/$name"; mkdir -p "$root/$(dirname "$dest")"
  case "$content" in
    symlink:*)
      target=${content#symlink:}
      mkdir -p "$root/$(dirname "$dest")/$(dirname "$target")"
      printf 'x = 1\n' > "$root/$(dirname "$dest")/$target"
      ln -s "$target" "$root/$dest" ;;
    *) printf '%s\n' "$content" > "$root/$dest" ;;
  esac
  out=$(bash "$here/scan.sh" "$root" 2>&1); rc=$?
  if [ "${expect%%:*}" = flag ]; then
    pat=${expect#flag:}
    # a finding for exactly this path, from exactly the named pattern
    if [ "$rc" -ne 0 ] && printf '%s\n' "$out" | grep -F "status-compared $dest:" | grep -qF ": $pat: "; then
      echo "PASS $name: flagged by $pat, exit $rc"
    else
      echo "FAIL $name: wanted a finding for $dest from $pat, got exit $rc"; printf '%s\n' "$out"; fails=$((fails + 1))
    fi
  else
    if [ "$rc" -eq 0 ]; then echo "PASS $name: clean, exit 0"; else echo "FAIL $name: wanted exit 0, got $rc"; printf '%s\n' "$out"; fails=$((fails + 1)); fi
  fi
done < "$here/../planted/cases.txt"
echo "== every pattern has a planted case that names it (so deleting the pattern turns that case red)"
while IFS= read -r line; do
  case "$line" in ''|'#'*) continue ;; esac
  lang=${line%%@@*}; lang=${lang%%:*}; rest=${line#*@@}; pname=${rest%%@@*}
  case "$lang" in rs) ext=rs ;; py) ext=py ;; sh) ext=sh ;; *) ext=$lang ;; esac
  if grep -E "^[^#@]*@@[^@]*\.${ext}@@flag:${pname}@@" "$here/../planted/cases.txt" > /dev/null; then
    echo "PASS pattern $lang/$pname has a case"
  else
    echo "FAIL pattern $lang/$pname has no planted case that names it"; fails=$((fails + 1))
  fi
done < "$here/scan-patterns.txt"
echo "== $n planted cases, $fails failure(s)"
[ "$fails" -eq 0 ]
