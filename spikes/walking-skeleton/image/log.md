# Image and pins log (S0/WP7-U1)

Throwaway spike log for R1. Unit U7 assembles the spike's LOG.md from the units' logs.

## 2027-01-01: definition written, nothing fetched

- Written: the dispatcher `spikes/walking-skeleton/run.sh`, the image definition `spikes/walking-skeleton/image/Dockerfile`, the installer pins `spikes/walking-skeleton/image/installers.txt`, the Lake project `spikes/walking-skeleton/lean-project/lakefile.toml`, and the steps `env-check`, `env-check-planted`, `image-build`, `cache-get` and `beam-name`.
- Not run, because each fetches binary release content and needs the ACE's approval first: `image-build` (base image, installers, Lean toolchain, Rust toolchain), `cache-get` (Mathlib's prebuilt cache), `beam-name`. No image was pulled, no toolchain or cache downloaded, nothing built on the host.
- Still placeholders, refused by `env-check`: the base image's `@sha256:` digest, the six installer hashes (elan, uv and rustup-init, each for aarch64 and x86_64), and the Mathlib commit in `lake-manifest.json` (not yet generated). The versions in `installers.txt` are proposals to confirm at fetch.
- Pins in force: Lean `leanprover/lean4:v4.37.0` (the repository's `lean-toolchain`), Mathlib at the tag v4.37.0 in the Lake project, Rust 1.92.0 (as spike 4 used).
- Names: image `glassbox-skeleton`; cache volume `glassbox-skeleton-mathlib` (the one volume kept after a run); containers `glassbox-<step>-<pid>`, all run with `--rm`.
- Host commands that ran: `run.sh env-check-planted` (reads files in a scratch directory, no container). `run.sh env-check --static` on the real tree exits 1 by design while the placeholders stand.
- Not yet recorded, and required of the full `env-check`: the image's `uname -m`, the cache fetch as "no compilation", the confirmed Lean Beam command name.

## 2027-01-01: pins read as text, nothing downloaded

Reads allowed by the ACE: one registry manifest read and the upstream checksum text files. No image pulled, no archive downloaded, no build, no cache fetch.

- Base image: `docker buildx imagetools inspect debian:bookworm-slim` gave the index digest sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c (the linux/arm64 manifest is sha256:898b9f95fe67a02cfcc6bf94ad4876c4294e434edc9052e858cb430c2af40ec5). The Dockerfile pins the index.
- uv 0.9.18: the hashes are the text of the release's `.sha256` files, URL of each archive plus `.sha256` (github.com/astral-sh/uv/releases/download/0.9.18/): aarch64 f8e23ec7..., x86_64 c2def3db.... Full values in `spikes/walking-skeleton/image/installers.txt`.
- rustup-init 1.28.2: hashes from the `.sha256` file beside each binary (static.rust-lang.org/rustup/archive/1.28.2/<arch>-unknown-linux-gnu/rustup-init.sha256): aarch64 e3853c5a..., x86_64 20a06e64.... Full values in `installers.txt`.
- elan v4.1.2: NO checksum file. The `.sha256` URLs answer 404 and the release API shows `digest: null` for every asset. Stopped: its two hashes remain placeholders and `env-check` still refuses them. Option for the chief engineer: elan v4.5.0 (the latest release) carries API digests (aarch64 sha256:bcbd317a..., x86_64 sha256:797beeb1...), or approve downloading the v4.1.2 archives to hash them (about 5 MB each).
- Versions are not the current releases: the latest are elan v4.5.0 and uv 0.14.0 (GitHub releases API, text). The pins stay at the versions named, which are pins, not claims of being current.
- REPL: the tag v4.37.0 of leanprover-community/repl is commit a82fa1a9e4bbfb669e9d2c36dab876dd0aa68b68 (tags API). The Dockerfile clones it and builds it inside the image (written, not run); `env-check` refuses a clone not pinned by a 40-digit commit.
- Sizes from text (approximate): base image layer 28,154,115 bytes compressed (arm64 manifest); Lean v4.37.0 linux_aarch64 archive 1,017,495,917 bytes (release asset size; elan downloads it); Rust 1.92.0 minimal, not stated; the REPL build, not stated; Mathlib cache, not stated as a download size (spike 2 measured about 7.8 GB on disk for the Mathlib checkout with its cache unpacked).
- Spike 2 found `lake update` itself fetches the cache (its post-update hook), so `cache-get` may fetch during the update step; the step counts Mathlib build lines over both.

## 2027-01-01: elan moved to v4.5.0 (ACE ruling)

- Change: elan 4.1.2 to 4.5.0 in `spikes/walking-skeleton/image/installers.txt` (and the fixture tree). Reason: v4.1.2 publishes no checksum file. v4.5.0 is pinned by the sha256 digests the GitHub release API reports for its two assets (aarch64 bcbd317af7c5b6a14c55cbaa601045f4bd2513ec36ae38cc0764bd894e270695, x86_64 797beeb1244d07a6887942f85b32b5c03339c5a69adbb24ffa6ca747eb6bd5e4). GitHub computes the digest over the asset; `spikes/walking-skeleton/image/install-pinned.sh` still checks it at fetch time. uv stays at 0.9.18 (spike 1). The REPL pin stays a82fa1a9e4bbfb669e9d2c36dab876dd0aa68b68.
- Added a planted case for the `clone-unpinned` finding to `run.sh env-check-planted`. The check already existed, so the case passed at once; no failing run of it was made.
- Still no pull, download or build.
