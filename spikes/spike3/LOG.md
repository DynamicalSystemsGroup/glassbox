# Spike 3 log: what a glassbox repository holds (throwaway)

Question: what must the user's repository hold so that the Lean work, the Python work
and the relations between them all persist, and anything not committed can be
rebuilt? Method: hand-make the repositories glassbox would produce for two worked
examples, back a template out of them, and check that each rebuilds from a clean
clone inside the pinned image. No glassbox code exists; everything here is by hand.

## Setup

- Image `glassbox-spike` (from spike 2): Lean v4.37.0 via elan at `/opt/elan`, uv,
  no system `python3`. Pinned in each repository's `glassbox.toml` by its local image
  ID (`sha256:a4603a7e…`). It has never been pushed, so it has **no repository
  digest**: pinning by `name@sha256` needs a registry (v1 work).
- uv 0.9.18 on the host for `uv lock`; inside the image, `uv sync --frozen` uses only
  the committed `uv.lock`.
- `scripts/rebuild.sh` mounts the repository read-only, `git clone`s it inside the
  container (so only committed files are used), runs `lake build`, `uv sync --frozen`,
  every check, and `glassbox_links.check`.

## Example A: practitioner-first, a refused projection then a confirmed one

- Claim c2, "n - 1 + 1 = n" for a count n. Pass 1 projects to `∀ n : Nat, …`; Lean
  refutes it at n = 0 (kept as `c2_v1_false`, a proved negation). Pass 2 re-expresses
  with 1 ≤ n; `omega` proves it; reflection and check agree on 0–49 wherever the premise
  holds. Pass 3 confirms the body of work.
- **Learned:** a refused projection is still work worth keeping. The link file for it
  carries `superseded_by`, so the history of how intent and the formal object were
  aligned stays readable.
- **Happened:** `parse_expr("Eq(…)", evaluate=False)` still evaluates `Eq` and returns
  `True` for this claim, so the user's input lost its structure. **Did:** parse each
  side unevaluated and build `Eq(…, evaluate=False)`. Then the check compared the
  unevaluated `0 + 1` with `1` structurally and reported 49 false gaps. **Did:**
  `.doit()` before comparing. **Learned:** Ingest needs a careful, tested way to keep
  the user's expressions unevaluated; this bites both the record and the checks.

## Example B: someone else's Lean, Confirms at three levels

- A stand-in for someone else's Lean project (`their-lean`, own git history) was
  imported by vendoring its files unmodified, with provenance (source, commit, SHA-256
  of each file) in the collection's link. Nothing went through Python.
- Reflections for all four theorems; a faithfulness check runs Lean's own `#eval` on a
  91-point grid and compares it with the reflected `Int` division: no mismatches, while
  Python's `//` would be wrong at 14 points (negative divisors). `mean_of_none`
  (total / 0 = 0) holds in Lean by its junk value; in plain Python it raises
  `ZeroDivisionError`.
- Confirms: two elements confirmed, one refused, one left `not-yet`; the neighbourhood
  (the two bounds) confirmed; the body of work refused although every theorem is
  proved. **Learned:** "Lean status composes, validation status doesn't" can be written
  down in files and checked: the checker recomputes Lean status for collections and
  never touches validation status.

## The link checker catches drift

`glassbox_links/check.py` (~70 lines) reads `links/*.md`, checks every named path, asks
Lean for `#print axioms` on every named declaration, and recomputes collection status.
Three deliberate breakages, each caught:
1. proof replaced by `sorry`, link still `proved` → "marked proved but rests on sorry";
2. declaration renamed, link not updated → Lean: unknown constant;
3. a member set to `open`, collection still `proved` → "members compose to open".

## The template

Backed out of the two examples: `glassbox.toml`, `lean/` (toolchain, lakefile with a
`Work` library and a slot per vendored import), `python/` (pyproject + uv.lock, inputs,
reflections, checks, the link checker), `links/` (format README + a `work`
body-of-work collection), `record/` (format README), `scripts/rebuild.sh`, a README
saying who writes what. A new repository made from it rebuilt cleanly.
- **Happened:** Docker (Colima) cannot mount `/tmp`; and an empty `checks/` broke the
  shell glob; and `links/README.md` has no front matter. All fixed.

## What this settles, and what it leaves open

- Persisting all three kinds of work is cheap and plain: text files, git, two
  lockfiles and an image digest. The relations are the new part and need a format
  (proposal: one Markdown file with YAML front matter per element or collection).
- Rebuild-from-commit works end to end for small projects: about 10 s each here.
- Open: Mathlib-sized dependencies (the rebuild would need the cache, ~minutes);
  pushing the image and pinning a real digest; whether reflections are committed or
  regenerated (committed here, marked generated); importing by Lake `require` at a
  commit instead of vendoring; how the orchestrator writes links atomically with the
  Lean and Python changes they describe (one commit per pass did it here).

## Git experiment: three clones (upstream, client, service)

Plain git, local bare and working repositories in the scratchpad.
1. Service clones the client and pushes back to the client's checked-out branch:
   **refused** (`receive.denyCurrentBranch`).
2. Service pushes its own branch `glassbox/s1` while the user commits on `main`:
   works; the user merges.
3. Hosted case: the client adds the service as a remote, pushes `main` to it, the
   service commits on `glassbox/s2`, the client fetches it back: works, with the client
   starting every exchange.
4. Service clones the upstream directly while the client has an unpushed commit: the
   service's start is **stale** (it lacks the unpushed commit), silently.
**Learned:** the client-side repository is the hub; one writer per branch; the client
starts each exchange; each session records its starting commit; merging is the user's;
the upstream is optional and read-only for the service.
**Not tested** (do not cite this spike for them): bundles, authentication, two
concurrent sessions from one starting commit, resuming on another server, or merging
`links/` and `record/` across parallel branches (`users.md` §8 item 22).
