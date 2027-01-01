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
