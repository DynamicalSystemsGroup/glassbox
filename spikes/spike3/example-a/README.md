# Example A: "n - 1 + 1 = n" (practitioner-first)

A worked example of what glassbox would commit to a user's repository after three
passes of the loop. Spike 3, hand-made: no glassbox exists yet.

- `lean/`: the Lean work (the formal object).
- `python/`: the Python work: the user's inputs, reflections, checks.
- `links/`: how they relate, with Lean status and validation status per element.
- `record/`: the loop record, one human-readable file per pass.
- `scripts/rebuild.sh`: rebuilds everything from the repository alone, inside the
  pinned image, and checks every link against Lean.
