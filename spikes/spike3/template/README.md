# <project name>: a glassbox repository

This repository is the system of record for work done with glassbox: the Lean work,
the Python work, and how they relate. You own it and hold all access to it: glassbox
commits only on `glassbox/<session>` branches in its own clone; you push the starting
point to it, fetch the session branch back, and merge. glassbox never writes your
branches or your upstream. Anything that
cannot be rebuilt from a commit is not saved work. A commit saves; it never says the
work is what you meant: that is a Confirm, recorded in `links/` and `record/`.

| Path | Holds | Written by |
|---|---|---|
| `glassbox.toml` | layout version and the pinned service image | the template |
| `lean/` | the Lean project: your claims (`Work/`), imported libraries (one `lean_lib` each, vendored unmodified) | glassbox (on session branches): projection, construction, import |
| `python/` | your inputs (`inputs/`), reflections (`reflections/`, generated, never edited by hand), checks (`checks/`); `pyproject.toml` + `uv.lock` pin the environment | you, and glassbox (on session branches): reflection |
| `links/` | one file per element or collection: which Lean declaration, which Python files, level, Lean status, validation status, who confirmed | glassbox (on session branches) |
| `record/` | the loop record: one human-readable file per pass | glassbox (on session branches) |
| `scripts/rebuild.sh` | rebuilds from a clean clone inside the pinned image and checks every link against Lean | — |

Pins: Lean through `lean/lean-toolchain` (and `lake-manifest.json` once there are
dependencies); Python through `python/pyproject.toml` and the committed `python/uv.lock`;
everything else through the image digest in `glassbox.toml`.

## Working with glassbox (git)

```bash
git remote add glassbox <the session's git URL>       # once per session
git push glassbox HEAD:refs/heads/start/<session>     # the starting point
git fetch glassbox                                    # bring back glassbox/<session>
git merge glassbox/<session>                          # your call, when you want it
```
Without a direct git connection, the same moves happen as bundles through glassbox's
MCP tools. Work is saved once the session branch is in this repository.
