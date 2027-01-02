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

    GLASSBOX_FETCH_APPROVED=yes build/image/cache-fill.sh PROJECT_DIR

`PROJECT_DIR` holds the Lake project (`lakefile.toml`, `lake-manifest.json`, `lean-toolchain`) whose manifest pins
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
them.

**Where the guarantee is.** The claim that the shipped image has no Python, git or bubblewrap (S0/WP26-R4's citation) is
this run-time check on the built image, the three absence properties above, and it runs in CI once the image builds
there. Rule R7 of the pin checker is a text hint over the Dockerfile (base by digest, a non-root last user, python, uv
and bubblewrap in any stage, git in any stage the last stage builds from, every installer hashed); it names the common
spellings only (`python3*`, `python3-minimal`, `python3-pip`, `git`, `git-core`) and is not a proof.

CI does not build the image yet. The Lean archive is now hash-pinned, but the apt packages of the non-shipped build
stages and Mathlib's cache are fixed by version or by revision, not by hash (`pins.md`, Exceptions), the cache fill is
a download that needs the chief engineer's approval, and a build needs about 0.7 GB of toolchain and a 7.8 GB cache per
architecture. CI runs what the pins do allow: rule R7 and its tests, and the installer's fail-closed tests
(`build/ci/tests/test_install_pinned.py`, no Docker), on both architectures. The image check runs locally on
linux/arm64 and is to move into CI on both architectures when the cache volume has a home in CI.
