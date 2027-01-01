# Pins

One page that answers "what is pinned, and what is not yet". A pin is bumped only by a deliberate change that edits
the file and, where a value is repeated, every place that repeats it, in one commit. The pin checker in `build/ci/`
reads this page and fails when a pin file it knows is missing from it.

## Phase 0 and due by M1 (D-2)

Phase 0 delivers `dev`, CI, `lean-toolchain` and `uv.lock`, with the Python and uv pins that give `uv.lock` its
meaning and the actions' SHAs. `Cargo.lock`, `lake-manifest.json` and the image's recorded digest per architecture are
due by M1: S0/WP10 owns the image's arrival, and the first crates and the first Lean package own the other two. The
mission's D-2 (`org/missions/1/mission.yaml`) is the authority for this split.

## Pins

| Pin | File | What it fixes | How it is bumped | Due |
|---|---|---|---|---|
| Lean toolchain | `lean-toolchain` | the Lean release, `leanprover/lean4:v4.37.0`, the one the spikes pinned; the newest patch with an upstream REPL tag | one toolchain bump moves Lean, Mathlib and every Lean-side dependency together, as one reviewed change | phase 0 |
| Python version | `.python-version` | the exact interpreter uv provides, `3.12.12`; Python is never the host's | edit the file to the newest 3.12 patch uv provides, then `uv lock --check` | phase 0 |
| Python range | `requires-python` in the root `pyproject.toml` and in each member's (today `org/tools/pyproject.toml`) | the interpreters the lock is resolved for, `>=3.12`; a member's value must equal the root's | edit the root and every member together, then `uv lock` | phase 0 |
| uv version | `[tool.uv] required-version` in the root `pyproject.toml`, `==0.9.18`; the same value is `version:` of the uv setup action in `.github/workflows/ci.yml` | the uv that resolves and runs everything | edit both places together, then `uv lock --check` | phase 0 |
| Python lock | `uv.lock` (the one root lock of the uv workspace; `org/tools` is a member) | every Python distribution and hash; `spikes/` keep their own, separate locks | `uv lock`, never by hand; a changed dependency is a reviewed change | phase 0 |
| Actions | `uses:` in `.github/workflows/ci.yml` | each action by full commit SHA, its version in a comment | replace the SHA and the comment together, deliberately | phase 0 |
| Hosted runners | `runs-on` in `.github/workflows/ci.yml`: `ubuntu-24.04` (linux/amd64) and `ubuntu-24.04-arm` (linux/arm64) | the runner's operating-system release, by explicit label, never `-latest` | a deliberate edit of the label, recorded on this page | phase 0 |
| Rust lock | `Cargo.lock` | the Rust dependencies | `cargo update`, reviewed | M1, with the first crates |
| Lean packages | `lake-manifest.json` | the Lean package revisions, Mathlib included | `lake update`, with `lean-toolchain` moving in step | M1, with the first Lean package |
| Image digests | the image definition's recorded digest per architecture (S0/WP10) | the container image on linux/arm64 and linux/amd64 | rebuilt reproducibly and re-recorded | M1, S0/WP10 |

## What cannot be pinned by digest

The hosted runner's image (`ubuntu-24.04`, `ubuntu-24.04-arm`) cannot be pinned by digest: the provider rebuilds it
on its own schedule. It is fixed only by its versioned label. No container is used in phase 0, so no container image
is pinned by digest yet; once one is, it is pinned by digest and listed above.

## Checks

`uv lock --check` runs at the root. The pin checker (`build/ci/`) fails when `.python-version` contradicts
`requires-python`, when a member's `requires-python` differs from the root's, when a second `uv.lock` exists outside
`spikes/`, when `lean-toolchain` is absent or not of the form `leanprover/lean4:v<x.y.z>`, or when a pin file it knows
is not listed here.

## Exceptions: pinned by version, not by hash

In phase 0 four inputs are fixed by a version or a label, not by a hash: the lychee binary (`lycheeVersion: v0.24.2`,
downloaded by its action as a version-tagged tarball, with no checksum), the uv binary that the uv setup action fetches
(`version: "0.9.18"`), the uv-managed CPython (`3.12.12`, downloaded by uv), and the hosted runner image (its label). The
Python wheels are not among them: `uv.lock` pins each by hash.

A fifth input is not pinned at all: the host-job step of `ci.yml` (`Host-job tests`) runs `uv run --no-project
--managed-python --with pytest --with pyyaml --with jsonschema`, and those three packages resolve to whatever version is
newest on the day, outside `uv.lock`. It is a known limit, recorded here until the pin-check hardening unit pins them
(by version in the command, or in a lock of their own).
