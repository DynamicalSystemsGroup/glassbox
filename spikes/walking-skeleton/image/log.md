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
- 2027-01-01: cache fetch: no compilation (0 Mathlib build lines in the output of the cache fetch); volume glassbox-skeleton-mathlib kept after the run; clean to first Lean result on Mathlib: 105s (input to TC-5)
- 2027-01-01: Lean Beam commands in the pinned toolchain: beam-daemon lean-beam lean-beam-mcp 

## 2027-01-01: images built, cache fetched

Run by the PM under the user's approval (OD-34), inside the container runtime, from this worktree; every fetch was checked against its pin and none failed. Raw output kept in the PM's scratch logs, not in the repository.

- uname -m: aarch64
  (the image's `uname -m`, from `docker run --rm --entrypoint uname glassbox-skeleton -m`; linux/arm64)
- `run.sh image-build`: exit 0, started 13:12:49Z, 2m49s, all pins passed (start time and duration from the PM's run, not reviewer-verified). Image `glassbox-skeleton`, id c7e8f2d1fffb, 4,943,667,189 bytes (4.94 GB), architecture arm64.
- Image layers (`docker history`, read only): Debian base 97.2 MB; apt packages 322 MB; the three pinned installers (uv, elan, rustup-init with Rust 1.92.0 minimal) 680 MB; the Lean v4.37.0 toolchain through elan 3.55 GB (its download archive for linux aarch64 is 1,017,495,917 bytes, so it unpacks to about 3.5 times that); the REPL clone and build 294 MB; the pinned-installer list copy 2.63 kB. Download sizes of each piece as downloaded were not printed by the tool; only the Lean archive's size is known, from the release asset (see the earlier section).
- `run.sh cache-get`: exit 0, 13:15:45Z to about 13:17:40Z (times from the PM's run, not reviewer-verified). 9,211 Mathlib cache files downloaded, then decompressed into the volume `glassbox-skeleton-mathlib`, which holds 7.787 GB on disk (volume size from the PM's run, not reviewer-verified). MATHLIB_COMPILE_LINES=0. The 'Built Cache' lines in the output (67 targets) build the small cache tool, not Mathlib. The probe file `GlassboxProbe.lean` ran in 15 s. Clean to first Lean result on Mathlib (the TC-5 input): 105 s as `cache-get` measured it (from its start, with the image already built and the volume empty).
- `run.sh beam-name`: exit 0. The toolchain ships `beam-daemon`, `lean-beam` and `lean-beam-mcp`.
- Limit: the tool did not print the per-file or total bytes of the Mathlib cache download. The compressed download size was not measured; the 7.787 GB is the unpacked volume (by spike 2's precedent it also holds the Mathlib and dependency source checkouts; not itemised here).
- Generated: `spikes/walking-skeleton/lean-project/lake-manifest.json`, pinning Mathlib at commit b19a33db3379b26e9dd8e640ee93c4f0548fca0a (inputRev v4.37.0) and its dependencies (plausible at a8bf4891aaf66ddc65658bd750547a9bf92d24e9, inherited).
- Findings:
  - The steps could not run in the order the scripts gave: `image-build`'s gate required the manifest that only `cache-get` makes, and `cache-get` needs the image. Fixed by `ba10ea9` (the image-build gate allows a missing manifest; the full `env-check` still requires it), with a planted case for each half.
  - The first full `env-check` after the build gave one finding, `uname-unlogged`, because the log had no `uname -m:` line; this section supplies it. `env-check` reads the log for it, which makes a fresh `uname -m` record a manual step after each build.
  - The image is 4.94 GB, most of it the Lean toolchain (3.55 GB); the volume is 7.79 GB. Together they are about 12.7 GB of disk for one arch, to be weighed against the 8 GB container figure of the benchmark in S0/WP7c (that limit is memory, not disk).
  - No Mathlib module was compiled (zero build lines); I did not check whether `lake update`'s own cache hook, which spike 2 saw, fetched part of the 9,211 files.
- 2027-01-01: cache fetch: no compilation (0 Mathlib build lines in the output of the cache fetch); volume glassbox-skeleton-mathlib kept after the run; clean to first Lean result on Mathlib: 44s (input to TC-5)
  (This is the second `cache-get` run, about 13:28Z on the rebuilt image; the time is from the PM's run, not reviewer-verified. Both runs downloaded 9,211 files, with MATHLIB_COMPILE_LINES=0 each time, a probe of 15 s and 25 s respectively. The difference between 105 s and 44 s is unexplained; network speed is a candidate and was not measured. Neither is a benchmark.)

## 2027-01-01: Limits of the checks

- The `lake build` and `git clone` scans in `env-check` are text scans against our own agents, not a security boundary. They parse the phrasings we write (options and `-d DIR` before the subcommand, `cd` before a command, `git -C DIR` or `-c k=v` before `clone`). Phrasing gaps beyond those are known limits, not guarantees.
- The real guarantees are the pins (every fetch checked against its pinned hash or digest, failing closed, shown by `install-pinned-planted`) and the results file's Mathlib compile count of 0, bound to the manifest's hash.
- The results file `results/cache-get.txt` carries no run id and no time, so it is not tied to one run.
- `docker volume inspect` shows that the cache volume exists, not what it contains.
- elan and rustup fetch toolchains after they are installed, by their own logic, and `lake update` fetches sources: none of that is inside the pin guarantee.
- Known phrasing gaps in the text scans, found by review and not fixed (the scans are not a security boundary):
  - `ENV REPL_COMMIT=main` after the pinned ARG passes `clone-unpinned`, although an ENV overrides an ARG inside a RUN.
  - `git checkout '$REPL_COMMIT'` in single quotes (a literal string) passes, because the scan strips quotes before it parses.
  - A results file with a good first `MANIFEST_SHA256` line and a garbage second line passes: only the first line counts, and the hash that counts is still checked.
  - `docker build --build-arg REPL_COMMIT=...` is not seen by the scan.
- The rule as built: every `git checkout` in the Dockerfile must use a pinned commit ARG, so a later unit's Dockerfile may not add any other checkout.
