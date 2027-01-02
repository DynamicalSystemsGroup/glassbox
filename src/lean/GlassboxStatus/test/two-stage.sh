#!/bin/bash
# Runs the planted-claims table as the product runs it: two containers per row. Run on the HOST (it starts the containers).
#   stage 1  `glassbox-status elaborate`: the claim mounted read-only at /work, one writable volume at /out, no network
#   stage 2  `glassbox-status judge`: a fresh container, /in = stage 1's volume mounted READ-ONLY, the claim read-only as data,
#            a tmpfs as its only writable place, no network; its standard output is the reply
# then the oracle (gbs-expect, Lean) reads the replies. Only glassbox-u1-prefixed objects are made, and each is removed.
# usage: two-stage.sh <image> <cache volume> <worktree> <results dir (host, empty or new)> [row id ...]
# The cache volume must be readable by the container user (the image of the test runs as root; U6's procedure chmods it).
set -u
IMAGE=$1; CACHE=$2; WT=$3; RES=$4; shift 4
ONLY=" $* "
PKG=/work/src/lean/GlassboxStatus
BINVOL=glassbox-u1-bin
LPSH='LP=""; for d in /cache/project/.lake/packages/*/.lake/build/lib/lean; do LP="$LP:$d"; done; export LEAN_PATH="${LP#:}"'
mkdir -p "$RES"
trap 'docker volume rm -f "$BINVOL" >/dev/null 2>&1' EXIT

docker volume create "$BINVOL" > /dev/null
echo "== build (one container)"
docker run --rm --name glassbox-u1-build --network none -v "$WT":/work:ro -v "$BINVOL":/pkg "$IMAGE" bash -c \
  "rm -rf /tmp/b && cp -R $PKG /tmp/b && cd /tmp/b && lake build 2>&1 | tail -n 3 && cp .lake/build/bin/* /pkg/" || exit 1

table=$(grep -v '^#' "$WT/src/lean/GlassboxStatus/test/expected.txt" | grep -v '^$')
while IFS= read -r line; do
  id=$(echo "$line" | awk -F' [|] ' '{print $1}')
  file=$(echo "$line" | awk -F' [|] ' '{print $2}')
  decl=$(echo "$line" | awk -F' [|] ' '{print $3}')
  envs=$(echo "$line" | awk -F' [|] ' '{print $4}')
  decl=${decl%%=*}
  if [ "$ONLY" != "  " ] && [[ "$ONLY" != *" $id "* ]]; then continue; fi
  claim="$PKG/test/claims/$file.lean"
  envargs=(); if [ "$envs" != "-" ]; then IFS=',' read -ra kv <<< "$envs"; for e in "${kv[@]}"; do envargs+=(-e "$e"); done; fi
  vol="glassbox-u1-ho-$id"
  docker volume create "$vol" > /dev/null
  docker run --rm --name "glassbox-u1-s1-$id" --network none --cpus 4 --memory 8g --pids-limit 1024 \
    -v "$WT":/work:ro -v "$CACHE":/cache:ro -v "$BINVOL":/pkg:ro -v "$vol":/out -e GLASSBOX_STATUS_SCRATCH=/out ${envargs[@]+"${envargs[@]}"} \
    "$IMAGE" bash -c "$LPSH; exec timeout -k 5 1700 /pkg/glassbox-status elaborate '$claim' '$decl'" > /dev/null 2> "$RES/$id.s1.err"
  echo "stage1 rc=$?" > "$RES/$id.rc"
  docker run --rm --name "glassbox-u1-s2-$id" --network none --cpus 4 --memory 8g --pids-limit 1024 --read-only --tmpfs /scratch \
    -v "$WT":/work:ro -v "$CACHE":/cache:ro -v "$BINVOL":/pkg:ro -v "$vol":/in:ro \
    -e GLASSBOX_STATUS_SCRATCH=/scratch -e GLASSBOX_STATUS_HANDOFF=/in/handoff ${envargs[@]+"${envargs[@]}"} \
    "$IMAGE" bash -c "$LPSH; exec timeout -k 5 1700 /pkg/glassbox-status judge '$decl' '$claim'" > "$RES/$id.json" 2> "$RES/$id.s2.err"
  echo "stage2 rc=$?" >> "$RES/$id.rc"
  docker volume rm -f "$vol" > /dev/null
done <<< "$table"

# the oracle, in a container, over the replies (streamed in: the host directory is not mounted)
if [ "$ONLY" != "  " ]; then
  tbl=$(grep -v '^#' "$WT/src/lean/GlassboxStatus/test/expected.txt" | grep -v '^$' | awk -F' [|] ' -v only="$ONLY" 'index(only, " " $1 " ") > 0')
else
  tbl=""
fi
tar c -C "$RES" . 2>/dev/null | docker run -i --rm --name glassbox-u1-oracle --network none -v "$WT":/work:ro -v "$BINVOL":/pkg:ro "$IMAGE" bash -c \
  "mkdir -p /tmp/res && tar x -C /tmp/res 2>/dev/null; T=$PKG/test/expected.txt; if [ -n \"$ONLY\" ] && [ \"$ONLY\" != '  ' ]; then grep -v '^#' \$T | grep -v '^\$' | awk -F' [|] ' -v only='$ONLY' 'index(only, \" \" \$1 \" \") > 0' > /tmp/t.txt; T=/tmp/t.txt; fi; /pkg/gbs-expect \$T /tmp/res /work/docs/design/contracts/lean-status-fake $PKG/test/proposed"
