# Build

The container definition, the pins (toolchain versions, image digests) and the clean-clone rebuild script. Mathlib
is never built on a developer's machine; the image carries the Lean toolchain and a read-only volume carries Mathlib's
prebuilt cache.

## The product image

Definition: [`image/Dockerfile`](image/Dockerfile). Every pin is on [`pins.md`](pins.md) and is checked by
`build/ci/pin_check.py` (rule R7). The names the relay and the tests use:

| What | Name |
|---|---|
| Image | `glassbox-lean:v4.37.0` (the tag is the Lean version of `lean-toolchain`; it moves with that file) |
| Mathlib cache volume | `glassbox-mathlib-cache`, mounted at `/cache`; the Lake project is `/cache/project` |
| Stage that fills the cache (not shipped) | `fill`, built as `glassbox-lean-fill` |

What the image is: the pinned Debian base (by the digest of its multi-arch index, so linux/arm64 and linux/amd64
each resolve to their own manifest), a non-root user (uid 10001, `glassbox`), and the Lean toolchain at `/opt/lean`
(on `PATH`). It has no Python, no uv, no bubblewrap, no git, no compiler and no network tool; the toolchain is
the release archive for the architecture (`tar.zst`, about 660 MB), fetched by URL in a build stage and checked against
the sha256 pinned in `image/installers.txt` before it is extracted (there is no elan). Lean's own sandbox is absent (S0/WP26-F16, F27),
so the container policy (no network, a read-only root, dropped capabilities) is the only sandbox.

Build (a fetch: see "What a build costs"):

    docker build --build-arg LEAN_TOOLCHAIN="$(cat lean-toolchain)" -t glassbox-lean:v4.37.0 build/image

Run it the way the relay will:

    docker run --rm --network none --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges \
      -e HOME=/tmp -v glassbox-mathlib-cache:/cache:ro glassbox-lean:v4.37.0 lean --version

Lean finds Mathlib through `LEAN_PATH`, set to each package's built library under `/cache/project/.lake/packages/*/`
`.lake/build/lib/lean`. `lake env` is not used on the status path: Lake runs `git` to verify each package against the
manifest, and the image has no git (`image/check.sh` runs the probe this way).

## The Mathlib cache

The cache is a Docker volume, filled once from Mathlib's prebuilt files for the revision the repository pins, and
mounted read-only at run time (`-v glassbox-mathlib-cache:/cache:ro`); no run writes to it.

Fill it (a download; it refuses to run without the chief engineer's approval, `GLASSBOX_FETCH_APPROVED=yes`):

    GLASSBOX_FETCH_APPROVED=yes build/image/cache-fill.sh build/image/project

[`image/project/`](image/project) is the checked-in Lake project the cache is filled from (Mathlib at the commit
`lake-manifest.json` pins; rule R7 keeps that commit in step with `pins.md` and with `lean-toolchain`); it is replaced
by the repository's own manifest at M1. In general, `PROJECT_DIR` holds the Lake project (`lakefile.toml`, `lake-manifest.json`, `lean-toolchain`) whose manifest pins
Mathlib's revision; its `lean-toolchain` must equal the repository's. The script builds the `fill` stage, copies the
project into the volume, runs `lake exe cache get` (which downloads prebuilt files, never compiles Mathlib, and fails
the fill if its output shows a Mathlib build line), and ends with `chmod -R a+rX` so the image's non-root user can read
the files (the cache unpacks them mode 0600). Then run `build/image/check.sh glassbox-lean:v4.37.0`.

To refresh the cache, remove the volume and fill a new one; never write into a volume that runs mount.

## What a build costs

What the walking skeleton measured on linux/arm64, for the same toolchain and cache (not a benchmark):

| Input | Size | Time |
|---|---|---|
| Base image layer | 28,154,115 bytes compressed | seconds |
| Lean v4.37.0 archive (tar.zst) | 663,738,242 bytes on aarch64, 661,249,391 on x86_64 (the skeleton's elan download was the 1,017,495,917-byte zip); about 3.5 GB unpacked | minutes |
| Mathlib cache | 9,211 files; 7.79 GB unpacked in the volume (the compressed download was not measured) | about 2 minutes |
| Whole image build | the skeleton's, with Rust, uv and a REPL, took 2 min 49 s; the product image has none of those | |
| Clean to first Lean result on Mathlib | 44 s to 105 s with the image built and the volume empty | |

## Checks

`build/image/check.sh IMAGE [CACHE_VOLUME]` runs the image as above and prints `PASS` or `FAIL` for each of:
`non-root`, `no-network`, `read-only-root`, `cache-read-only`, `toolchain-version`, `no-python`, `no-bwrap`, `no-git`
(no such executable or link anywhere on the image's filesystem), `no-tools-on-path` (no python, pip, git, uv or bwrap
resolves on `PATH`), `no-packages` (the package database lists no python, git or bubblewrap package) and
`mathlib-probe` (its header says what each certifies). `build/image/tests/` shows each failing against a wrong image or
a relaxed run flag and passing against a good one; those tests need Docker and local stand-in images, and skip without
them. They are run by hand (no gate check or CI job runs them) and do not depend on how they are invoked: every Docker
object they create is named with the process id (`glassbox-u6-<pid>-...`), so two xdist workers never share a name,
and each test holds a file lock in the temporary directory, so only one runs containers at a time, across workers and
across invocations (`-n 2` gives the same 13 passes as a serial run, just not faster). `build/ci/tests/
test_image_tests_isolation.py` pins both by reading the module.

**Where the guarantee is.** The claim that the shipped image has no Python, git or bubblewrap (S0/WP26-R4's citation) is
this run-time check on the built image, the three absence properties above, and it runs in CI once the image builds
there. Rule R7 of the pin checker is a text hint over the Dockerfile (base by digest, a non-root last user, python, uv
and bubblewrap in any stage, git in any stage the last stage builds from, every installer hashed); it names the common
spellings only (`python3*`, `python3-minimal`, `python3-pip`, `git`, `git-core`) and is not a proof.

## The first real build (linux/arm64, measured)

From commit 679caf3, built first time: image `glassbox-lean:v4.37.0`, id `5fc529a6e8c1`, 3.65 GB; `check.sh` 11 of 11
`PASS`. The cache fill from an empty volume downloaded 9,211 files through Mathlib's own tool, and the volume holds
151,369 files, 7.8 GB (the unpacked files plus the package clones). Compressed, the volume is 2,202,773,006 bytes
(`tar` piped through `zstd -3`, about 6 minutes on the same Mac): it fits GitHub's 10 GB per-repository cache limit on
each architecture, two entries together are 4.4 GB.

## CI: the image workflow

Two jobs of [`.github/workflows/ci.yml`](../.github/workflows/ci.yml), both `permissions: contents: read`: `changes`, a
helper that decides from the paths whether the image has work to do, and `image`, which `needs: changes`. (The gate reads
`ci.yml` only, so the jobs live there, not in a workflow file of their own.) On each of `ubuntu-24.04` (linux/amd64) and
`ubuntu-24.04-arm` (linux/arm64) the `image` job: frees disk by removing preinstalled toolchains it does not use, each by exact path (`/usr/share/dotnet`,
`/usr/local/lib/android`, `/opt/ghc`, `/usr/local/share/boost`, `/opt/hostedtoolcache/CodeQL`); prints `df -h` before and
after; stops with a message unless 24 GB are free (`build/ci/require_free_disk.sh`: the image layers about 7.3 GB, the
cache 7.8 GB, about 1 GB of download and scratch, half again as margin); builds `glassbox-lean:v4.37.0`; fills
`glassbox-mathlib-cache` from `build/image/project`; runs `check.sh`; and writes the image id to `GLASSBOX_IMAGE_ID` in
`$GITHUB_ENV`, so later steps of the same job (the integration test of S0/WP26-U4) can use it. Nothing is pushed or
published. Its downloads are the approved list only: the base image by digest, the Lean archive at the pinned hash, the
Mathlib cache through its own tool, and apt in the non-shipped stages.

It runs on a manual trigger (`workflow_dispatch`, which `ci.yml` now has), on every push to `main`, and on a push or pull
request that changes `build/`, `src/`, `tests/slice/` or `ci.yml` itself (`build/ci/image_changed.sh`, tested in `build/ci/tests/test_image_job.py`); a records-only
push does not run it. A push whose range cannot be read runs it. CI runs the rest on both architectures as before: rule
R7, and the installer's fail-closed tests (`test_install_pinned.py`, no Docker).

**The volume is cached between runs** with `actions/cache` (pinned at v6.1.0 by commit SHA). It holds one `tar.zst` of
the volume, about 2.2 GB on arm64 (inside the 10 GB limit; amd64's size is unmeasured). The key is per architecture and
carries the hash of the manifest (so the Mathlib revision), the Dockerfile, `installers.txt` and `cache-fill.sh`; there
is no fallback key, so a near miss refills instead of restoring a volume made from other pins. On a hit the job restores
the volume as root (`--user 0`, so file modes survive) and skips the fill; on a miss it fills, exports the volume, and
the action saves it after a successful job only. Either way the job then verifies, as root, that a write through a
`:ro` mount is refused and that the project is there, and then runs `check.sh`, so a hit must pass the same checks as a
fill. Neither the restore nor the export has run anywhere yet; the first CI run on each architecture is a miss, the
second is the test of a hit.

**The amd64 path is untested here.** The first CI run on `ubuntu-24.04` is its test; nothing on the builder's machine
proves it. If it fails, read in this order: the `Require free disk space` step (space, not the image); `Build the image`
(the amd64 archive URL and its pinned sha256 in `installers.txt` for `x86_64`, `tar --zstd` on the archive, the base
digest resolving to an amd64 manifest, `lean --version` on the bare base); `Fill the Mathlib cache volume` (whether
Mathlib's cache exists for amd64 at the pinned commit, the file mode of the unpacked files); `Check the image` (which
named property printed `FAIL`). The arm64 job is the same steps and was run by hand first.
