# <project name>: a glassbox repository

This repository is the system of record for work done with glassbox: the Lean work,
the Python work, and how they relate. glassbox commits here; you own it. Anything that
cannot be rebuilt from a commit is not saved work.

| Path | Holds | Written by |
|---|---|---|
| `glassbox.toml` | layout version and the pinned service image | glassbox, at creation |
| `lean/` | the Lean project: your claims (`Work/`), imported libraries (one `lean_lib` each, vendored unmodified) | projection, construction, import |
| `python/` | your inputs (`inputs/`), reflections (`reflections/`, generated, never edited by hand), checks (`checks/`); `pyproject.toml` + `uv.lock` pin the environment | you, and reflection |
| `links/` | one file per element or collection: which Lean declaration, which Python files, level, Lean status, validation status, who confirmed | glassbox |
| `record/` | the loop record: one human-readable file per pass | glassbox |
| `scripts/rebuild.sh` | rebuilds from a clean clone inside the pinned image and checks every link against Lean | — |

Pins: Lean through `lean/lean-toolchain` (and `lake-manifest.json` once there are
dependencies); Python through `python/pyproject.toml` and the committed `python/uv.lock`;
everything else through the image digest in `glassbox.toml`.
