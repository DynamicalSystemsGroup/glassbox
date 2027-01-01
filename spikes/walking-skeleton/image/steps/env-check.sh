#!/usr/bin/env bash
# THROWAWAY SPIKE (S0/WP7-U1): R1's check. `run.sh env-check` exits 0 only when the image and pins meet R1; every
# finding is printed as `ERR <name>: <text>` and any finding makes it exit 1.
#   --static          skip the checks that need the built image (its `uname -m`, the cache-fetch log line)
#   --allow-no-manifest  do not require lake-manifest.json (for cache-get, which is what makes it)
#   --root DIR        the spike tree to check (default: the spike directory); the planted-input test uses this
#   --toolchain FILE  the repository's lean-toolchain (default: the repository's)
# Bash 3.2 compatible. Reads files; the only command it may run besides is `docker run ... uname -m` on the built image.
set -u
SPIKE_DIR=${SPIKE_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}
ROOT=$SPIKE_DIR
TOOLCHAIN=${REPO_ROOT:-$(cd "$SPIKE_DIR/../.." && pwd)}/lean-toolchain
STATIC=0
NO_MANIFEST_OK=0
while [ $# -gt 0 ]; do
  case "$1" in
    --static) STATIC=1 ;;
    --allow-no-manifest) NO_MANIFEST_OK=1 ;;
    --root) ROOT=$2; shift ;;
    --toolchain) TOOLCHAIN=$2; shift ;;
    *) echo "env-check: unknown argument $1" >&2; exit 2 ;;
  esac
  shift
done

errs=0
err() { echo "ERR $1: $2"; errs=$((errs + 1)); }

is_sha() { printf '%s' "$1" | grep -Eq '^[0-9a-f]{64}$'; }

# Files scanned: everything under the root except the check itself and its test, fixtures, planted inputs, Lake output.
scan_files() {
  (cd "$ROOT" && find . -type f -not -path './.git/*' -not -path '*/.lake/*' -not -path './results/*' \
    -not -path '*/fixtures/*' -not -path '*/planted/*' \
    -not -path './image/steps/env-check.sh' -not -path './image/steps/env-check-planted.sh' | sed 's|^\./||' | sort)
}

# Logical lines (backslash continuations joined) as "lineno<TAB>text", comment-only lines dropped.
logical() {
  awk '
    { if (!cont) { buf = ""; start = NR }
      line = $0
      if (line ~ /\\[ \t]*$/) { sub(/\\[ \t]*$/, "", line); buf = buf line " "; cont = 1; next }
      buf = buf line; cont = 0
      if (buf !~ /^[ \t]*#/) print start "\t" buf }
  ' "$1"
}

# ---- 1. every FROM and COPY --from carries a digest ----
docker_files=$(scan_files | grep -E '(^|/)Dockerfile[^/]*$' || true)
if [ -z "$docker_files" ]; then err no-dockerfile "no Dockerfile under image/"; fi
for f in $docker_files; do
  stages=" "
  while IFS="$(printf '\t')" read -r n text; do
    case "$text" in
      FROM\ *|from\ *)
        ref=$(printf '%s' "$text" | sed -E 's/^[Ff][Rr][Oo][Mm] +(--[^ ]+ +)*//' | awk '{print $1}')
        alias=$(printf '%s' "$text" | awk '{for(i=1;i<NF;i++) if (tolower($i)=="as") print $(i+1)}')
        check_ref=1
        case "$stages" in *" $ref "*) check_ref=0 ;; esac
        [ "$ref" = scratch ] && check_ref=0
        if [ "$check_ref" = 1 ]; then
          case "$ref" in
            *@sha256:*)
              if ! printf '%s' "$ref" | grep -Eq '@sha256:[0-9a-f]{64}$'; then
                err placeholder-digest "$f:$n: FROM $ref: the digest is not a 64-digit sha256 (a placeholder until the digest is fetched)"
              fi ;;
            *) err tag-only-from "$f:$n: FROM $ref has no @sha256: digest" ;;
          esac
        fi
        [ -n "$alias" ] && stages="$stages$alias " ;;
      COPY\ *--from=*)
        ref=$(printf '%s' "$text" | sed -E 's/.*--from=([^ ]+).*/\1/')
        case "$stages" in *" $ref "*) ;; *)
          case "$ref" in *@sha256:[0-9a-f]*) ;; *) err tag-only-from "$f:$n: COPY --from=$ref has no @sha256: digest" ;; esac ;;
        esac ;;
    esac
  done <<EOF
$(logical "$ROOT/$f")
EOF
done

# ---- 2. installers: version and hash, an aarch64 line for each, and every fetch checks its hash ----
inst="$ROOT/image/installers.txt"
if [ ! -f "$inst" ]; then
  err no-installers "image/installers.txt is missing (each installer needs a name, version, arch, sha256 and url)"
else
  n=0
  while IFS= read -r line; do
    n=$((n + 1))
    case "$line" in ''|\#*) continue ;; esac
    set -- $line
    name=$1; ver=${2:-}; arch=${3:-}; sha=${4:-}; url=${5:-}
    if [ -z "$ver" ] || printf '%s' "$ver" | grep -Eqi 'tbd|placeholder'; then
      err installer-no-version "image/installers.txt:$n: $name has no pinned version"
    fi
    case "$arch" in aarch64|x86_64) ;; *) err installer-arch "image/installers.txt:$n: $name: arch '$arch' is not aarch64 or x86_64" ;; esac
    if printf '%s' "$sha" | grep -qi 'placeholder'; then
      err placeholder-hash "image/installers.txt:$n: $name $arch: the hash is a placeholder (fetch needed)"
    elif ! is_sha "$sha" || [ -z "$url" ] || [ $# -ne 5 ]; then
      err installer-no-hash "image/installers.txt:$n: $name $arch has no sha256 hash (want: name version arch sha256 url)"
    fi
  done < "$inst"
  for need in elan uv rustup-init; do
    grep -Eq "^$need [^ ]+ aarch64 " "$inst" || err installer-missing "image/installers.txt: no aarch64 line for $need (linux/arm64 is first-class)"
    grep -Eq "^$need [^ ]+ x86_64 " "$inst" || err installer-missing "image/installers.txt: no x86_64 line for $need"
  done
fi
for f in $(scan_files | grep -E '(^|/)(Dockerfile[^/]*|image/[^/]+\.sh)$' || true); do
  while IFS="$(printf '\t')" read -r n text; do
    if printf '%s' "$text" | grep -Eq '(^|[^A-Za-z_-])(curl|wget)[[:space:]]+(-[A-Za-z-]|["$]?https?:)|^ADD +https?://'; then
      case "$f" in
        *.sh) grep -Eq 'sha256sum|shasum -a 256' "$ROOT/$f" || err fetch-no-hash "$f:$n: a fetch in a script with no sha256 check anywhere in it" ;;
        *) printf '%s' "$text" | grep -q 'sha256sum' || err fetch-no-hash "$f:$n: a fetch with no sha256sum check in the same command" ;;
      esac
    fi
  done <<EOF
$(logical "$ROOT/$f")
EOF
done

# A git clone in the Dockerfile must be pinned by a 40-digit commit ARG and checked out.
for f in $docker_files; do
  args=$(sed -n -E 's/^ARG ([A-Z_]*COMMIT)=[0-9a-f]{40}$/\1/p' "$ROOT/$f")
  while IFS="$(printf '\t')" read -r n text; do
    printf '%s' "$text" | grep -q 'git clone' || continue
    ok=0
    for a in $args; do
      printf '%s' "$text" | grep -Eq "git checkout[[:space:]]+\"?\\$\{?$a\}?\"?([[:space:]]|\$)" && ok=1
    done
    [ "$ok" = 1 ] || err clone-unpinned "$f:$n: a git clone whose command does not check out a 40-digit commit ARG it names (git checkout \"\$NAME\")"
  done <<EOF
$(logical "$ROOT/$f")
EOF
done

# ---- 3. the Lean and Mathlib pins agree with the repository's lean-toolchain ----
if [ ! -f "$TOOLCHAIN" ]; then err no-toolchain "repository lean-toolchain not found at $TOOLCHAIN"; else
  want=$(sed -E 's|^leanprover/lean4:||' "$TOOLCHAIN" | tr -d ' \n')
  lp="$ROOT/lean-project"
  if [ -f "$lp/lean-toolchain" ]; then
    [ "$(tr -d ' \n' < "$lp/lean-toolchain")" = "$(tr -d ' \n' < "$TOOLCHAIN")" ] || err toolchain-mismatch "lean-project/lean-toolchain differs from the repository's lean-toolchain"
  else err toolchain-mismatch "lean-project/lean-toolchain is missing"; fi
  if [ -f "$lp/lakefile.toml" ]; then
    rev=$(grep -E '^rev *=' "$lp/lakefile.toml" | head -1 | sed -E 's/^rev *= *"([^"]*)".*/\1/')
    [ "$rev" = "$want" ] || err mathlib-rev-mismatch "lean-project/lakefile.toml Mathlib rev '$rev' is not the toolchain's $want"
  else err mathlib-rev-mismatch "lean-project/lakefile.toml is missing"; fi
  if [ -f "$lp/lake-manifest.json" ]; then
    flat=$(tr -d '\n' < "$lp/lake-manifest.json")
    obj=$(printf '%s' "$flat" | grep -oE '"rev": *"[0-9a-f]{40}"[^}]*"name": *"mathlib"[^}]*"inputRev": *"[^"]*"' | head -1)
    if [ -z "$obj" ]; then err mathlib-manifest "lean-project/lake-manifest.json has no mathlib entry with a 40-digit rev"
    else
      inrev=$(printf '%s' "$obj" | sed -E 's/.*"inputRev": *"([^"]*)"/\1/')
      [ "$inrev" = "$want" ] || err mathlib-rev-mismatch "lake-manifest.json Mathlib inputRev '$inrev' is not the toolchain's $want"
    fi
  else
    [ "$NO_MANIFEST_OK" = 1 ] || err mathlib-manifest-missing "lean-project/lake-manifest.json is missing (made by lake update in the container; it pins the Mathlib commit)"
  fi
fi

# ---- 4. no Mathlib build, no Mathlib clone outside lake ----
for f in $(scan_files); do
  case "$f" in *.sh|*.md|*.toml|*.txt|*/Dockerfile*|Dockerfile*|*.json|*.yaml|*.yml) ;; *) continue ;; esac
  while IFS="$(printf '\t')" read -r n text; do
    if printf '%s' "$text" | grep -Eiq 'lake[[:space:]]+build[^#]*mathlib|git[[:space:]]+clone[^#]*mathlib'; then
      err mathlib-build "$f:$n: builds or clones Mathlib outside the cache route"
    fi
    # A bare `lake build` (no target) builds a project's default targets, which may include Mathlib. In scripts and the
    # Dockerfile it is refused, with one named exemption: a Dockerfile command that works in the REPL's checkout directory.
    case "$f" in *.sh|*/Dockerfile*|Dockerfile*)
      if printf '%s' "$text" | grep -Eq 'lake[[:space:]]+build([[:space:]]+-[^[:space:];&|)"'"'"']+)*[[:space:]]*($|[;&|)"'"'"'])'; then
        case "$f" in */Dockerfile*|Dockerfile*) printf '%s' "$text" | grep -q '/opt/repl' && continue ;; esac
        err mathlib-build "$f:$n: a bare lake build (no target) could build Mathlib; name a target (the only exemption is the REPL build under /opt/repl in a Dockerfile)"
      fi ;;
    esac
  done <<EOF
$(logical "$ROOT/$f")
EOF
done

# ---- 5. no Lean or Rust build on the host ----
build_re='(^|[^A-Za-z_-])(cargo[[:space:]]+(build|test|run|check|clippy|install)|lake[[:space:]]+(build|exe|update)|rustc)([[:space:]]|$)'
for f in $(scan_files); do
  case "$f" in */inside/*|*/Dockerfile*|Dockerfile*|image/install-pinned.sh) continue ;; esac
  case "$f" in *.sh) mode=all ;; *.md) mode=transcript ;; *) continue ;; esac
  while IFS="$(printf '\t')" read -r n text; do
    if [ "$mode" = transcript ]; then case "$text" in '$ '*|'    $ '*) ;; *) continue ;; esac; fi
    if printf '%s' "$text" | grep -Eq "$build_re"; then
      printf '%s' "$text" | grep -Eq 'in_container|docker (run|exec)' || err host-build "$f:$n: a Lean or Rust build command outside the container"
    fi
  done <<EOF
$(logical "$ROOT/$f")
EOF
done

# ---- 6. every name the spike creates starts glassbox- ----
check_name() { # file line value
  v=$(printf '%s' "$3" | tr -d "\"'")
  case "$v" in '$'*|glassbox-*) ;; *) err name-prefix "$1:$2: '$v' does not start with glassbox-" ;; esac
}
for f in $(scan_files); do
  case "$f" in *.sh) ;; *) continue ;; esac
  while IFS="$(printf '\t')" read -r n text; do
    printf '%s' "$text" | grep -q 'docker' || continue
    for v in $(printf '%s' "$text" | grep -oE -- '--name[= ]+["'"'"']?[^ "'"'"']+' | sed -E 's/^--name[= ]+//'); do check_name "$f" "$n" "$v"; done
    for v in $(printf '%s' "$text" | grep -oE 'volume create +["'"'"']?[^ "'"'"']+' | sed -E 's/^volume create +//'); do check_name "$f" "$n" "$v"; done
    for v in $(printf '%s' "$text" | grep -oE 'network create +["'"'"']?[^ "'"'"']+' | sed -E 's/^network create +//'); do check_name "$f" "$n" "$v"; done
    if printf '%s' "$text" | grep -Eq 'docker +(buildx +)?build'; then
      for v in $(printf '%s' "$text" | grep -oE -- '(-t|--tag)[= ]+["'"'"']?[^ "'"'"']+' | sed -E 's/^(-t|--tag)[= ]+//'); do check_name "$f" "$n" "$v"; done
    fi
    for v in $(printf '%s' "$text" | grep -oE -- '(-v|--volume)[= ]+["'"'"']?[^ "'"'"':]+:' | sed -E 's/^(-v|--volume)[= ]+//; s/:$//'); do
      case "$(printf '%s' "$v" | tr -d "\"'")" in /*|.*|'~'*) ;; *) check_name "$f" "$n" "$v" ;; esac
    done
  done <<EOF
$(logical "$ROOT/$f")
EOF
done
if [ -f "$ROOT/run.sh" ]; then
  for var in IMAGE CACHE_VOLUME; do
    grep -Eq "^(export )?$var=glassbox-" "$ROOT/run.sh" || err name-prefix "run.sh: $var is not defined as a glassbox- name"
  done
fi

# ---- 7. what needs the built image and the log ----
if [ "$STATIC" -eq 0 ]; then
  log="$ROOT/image/log.md"
  image=${IMAGE:-glassbox-skeleton}
  if ! command -v docker >/dev/null 2>&1 || ! docker image inspect "$image" >/dev/null 2>&1; then
    err image-not-built "the image $image does not exist (run.sh image-build)"
  else
    arch=$(docker run --rm --name "glassbox-envcheck-$$" --network none "$image" uname -m 2>&1)
    case "$arch" in
      aarch64|x86_64)
        mkdir -p "$ROOT/results" && echo "$arch" > "$ROOT/results/env-check-uname.txt"
        grep -q "uname -m: $arch" "$log" 2>/dev/null || err uname-unlogged "image/log.md has no line 'uname -m: $arch'" ;;
      *) err uname "the image's uname -m gave '$arch'" ;;
    esac
  fi
  # The cache fetch rests on the results file `run.sh cache-get` writes, not on log text.
  res="$ROOT/results/cache-get.txt"
  if [ ! -f "$res" ]; then
    err cache-results-missing "results/cache-get.txt does not exist (run.sh cache-get writes it)"
  else
    [ "$(sed -n 's/^MATHLIB_COMPILE_LINES=//p' "$res")" = 0 ] || err cache-compiled "results/cache-get.txt: MATHLIB_COMPILE_LINES is not 0 (Mathlib was built, or the count is missing)"
    mf="$ROOT/lean-project/lake-manifest.json"
    if [ -f "$mf" ]; then
      if command -v sha256sum >/dev/null 2>&1; then now=$(sha256sum "$mf" | awk '{print $1}'); else now=$(shasum -a 256 "$mf" | awk '{print $1}'); fi
      [ "$(sed -n 's/^MANIFEST_SHA256=//p' "$res")" = "$now" ] || err cache-manifest-stale "results/cache-get.txt holds another manifest hash than lean-project/lake-manifest.json now has (rerun run.sh cache-get)"
    fi
  fi
  # The volume is asked for by its exact name.
  if command -v docker >/dev/null 2>&1; then
    docker volume inspect glassbox-skeleton-mathlib >/dev/null 2>&1 || err volume-missing "docker volume inspect glassbox-skeleton-mathlib failed: the cache volume does not exist"
  else
    err volume-missing "docker is not available to inspect the cache volume glassbox-skeleton-mathlib"
  fi
fi

if [ "$errs" -eq 0 ]; then
  if [ "$STATIC" -eq 1 ]; then echo "env-check: static checks passed (image and log checks skipped by --static)"; else echo "env-check: passed"; fi
  exit 0
fi
echo "env-check: $errs finding(s)"
exit 1
