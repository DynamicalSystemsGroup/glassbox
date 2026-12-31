---
id: S0/WP15
title: CI on both architectures, and the phase-0 pins
type: T8
subsystem: S0
status: draft
approval: office of the ACE (the ACE for S0's), in the register
acceptance: office of the ACE (the ACE for S0's), in ops/records/S0/WP15.yaml and the register
goals:
  - {id: S0/WP15-G1, text: "every push to `dev`, every pull request into `dev` and every milestone pull request into `main` is checked by `records.py check` and a link check, natively on linux/arm64 and on linux/amd64, with a red result when either finds a defect"}
  - {id: S0/WP15-G2, text: "the pins that can exist in phase 0 are committed and checked, so tier 2 (CI green on the exact commit, both architectures) replaces tier 1 as the standing acceptance check (`org/PROTOCOL.md` §7)"}
  - {id: S0/WP15-G3, text: "the pipeline is reproducible and hermetic: pinned inputs only, Python only through uv, no secret read, nothing published, no image pushed"}
non_goals:
  - "the image definition, its recorded digest per architecture, the OCI archive or reproducible build, and the clean-clone rebuild script in the image (S0/WP10, due by M1; R-13's rebuild runs in CI once WP10 lands)"
  - "`Cargo.lock`, `lake-manifest.json` and the Mathlib pin (D-2: due by M1, with the first crates and the first Lean package); no Rust or Lean tier 0 jobs while no crate or Lean package exists"
  - "the vocabulary check, the attribution-line check and the documentation site's build and link check (R-42's, a T10 package); this package's link check is for the repository's own markdown only"
  - "scheduled workflows, the end-to-end runs, MCP conformance, the release workflow, any publishing step, `CODEOWNERS` and dependency updates (`.github/README.md` lists them as to come, each in its own package)"
  - "the failure notification to the ACE's inbox and the red-`dev` alarm (the watchdog, S0/WP1a); CI only goes red"
  - "the records tool itself, its file-name check included (S0/WP2a); this package runs it and tests that it turns CI red, and does not change it"
  - "repository settings, branch protection and secrets (the chief engineer's acts, requested below, never done here); GitHub Actions is already enabled"
  - "creating the uv workspace root and the member `org/tools` (S0/WP2a's U1); this package adds pins on top of it and never changes its members or their dependencies"
deliverables:
  - {id: S0/WP15-D1, path: .github/workflows/ci.yml, serves: [S0/WP15-G1, S0/WP15-G3]}
  - {id: S0/WP15-D2, path: build/pins.md, serves: [S0/WP15-G2]}
  - {id: S0/WP15-D3, path: "lean-toolchain, .python-version, and the pins (`required-version`, `requires-python`) in the root `pyproject.toml`; the one root `uv.lock` stays as `uv` rewrites it", serves: [S0/WP15-G2]}
  - {id: S0/WP15-D4, path: build/ci/, serves: [S0/WP15-G2, S0/WP15-G3]}
  - {id: S0/WP15-D5, path: .github/README.md, serves: [S0/WP15-G1]}
requirements:
  - id: S0/WP15-R1
    text: "CI runs on a push to `dev`, on a pull request into `dev` or `main`, and on a push to a throwaway `ci-trial/**` branch, and runs the same steps natively on linux/arm64 (the hosted runner `ubuntu-24.04-arm`) and linux/amd64 (`ubuntu-24.04`), with no emulation and no step skipped or allowed to fail on either; each leg checks out with `fetch-depth: 0`, because `records.py check` and the worklog replay read history"
    traces_to: [R-14, MG1]
    verified_by: "a workflow run on a `ci-trial/**` branch of a fresh clone is green with both legs present, and each leg's log prints `uname -m` as `aarch64` and `x86_64`; a check over `ci.yml` finds no `continue-on-error` and no `if:` on the matrix"
    validated_by: "linux/arm64 is first-class: a defect that appears on one architecture only turns the run red, and tier 2 can be read from the run"
  - id: S0/WP15-R2
    text: "CI runs `uv run org/tools/records.py check` over every record, from the repository root of a clean clone; this is the exact string of S0/WP2a-R16, copied word for word, and the run is red when it fails"
    traces_to: [R-29, MG9]
    verified_by: "a planted defect on a `ci-trial/**` branch (one record that breaks its schema) turns both legs red with `check`'s message in the log; the same branch without the defect is green"
    validated_by: "a broken record can no longer reach `dev` unseen, which is what the worklog's completeness (R-29) and the work records' trustworthiness rest on"
  - id: S0/WP15-R3
    text: "CI runs a link check, lychee pinned by commit SHA and run with `--offline --include-fragments`, over the tracked markdown: every relative link target and every heading anchor it names resolves, and external URLs are not fetched (no network flake turns `dev` red). The boundary with `records.py check`: `check` owns file names written in prose (`org/PROTOCOL.md` §1) and the records' cross-references; the link check owns markdown link syntax, `[text](target#anchor)`. A target written both ways is flagged by both, which is allowed; neither tool is changed for the other *(default)*"
    traces_to: [R-29, MG9]
    verified_by: "a planted dead relative link and a planted dead anchor, each alone on a `ci-trial/**` branch, turn both legs red naming file and line; a planted missing file name in prose turns the `records.py check` step red (WP2a's behaviour, observed here); the unplanted tree is green"
    validated_by: "a reader following any link in the front doors or the context documents reaches its target; the documents stay readable as the as-built record (D-1)"
  - id: S0/WP15-R4
    text: "the phase-0 pins are committed: `lean-toolchain` (the Lean release `org/missions/1/MISSION.md` names, v4.37.x), the Python version (`.python-version` and `requires-python`), the uv version (`required-version` in `pyproject.toml`, the same value in CI), and the one root `uv.lock` of the uv workspace (root `pyproject.toml`, with `org/tools` a member, created by S0/WP2a's U1); CI fails when `uv lock --check` fails at the root, when a second `uv.lock` or a member pin outside `spikes/` disagrees with the root's, or when any of these disagree with each other"
    traces_to: [R-13, MG1, MG4]
    verified_by: "`uv lock --check` green in CI; the pin check (R5) goes red on a fixture where `.python-version` contradicts `requires-python`, on one where a member's `requires-python` differs from the root's, on one with a second `uv.lock`, and on one where `lean-toolchain` is absent or not of the form `leanprover/lean4:v<x.y.z>`"
    validated_by: "a later clone resolves the same Python, uv and Lean toolchain (the base the rebuild in the image, R-13, starts from)"
  - id: S0/WP15-R5
    text: "The workflow is pinned and hermetic: every `uses:` is a full commit SHA with its version in a comment; runner labels are explicit versions, never `-latest`; every container image, where one is used, is by digest (none is in phase 0); the token is read-only; no `secrets.` is referenced; no step publishes, pushes an image or pushes a ref; Python is only ever reached through `uv` (no `setup-python`, no bare `python` or `pip` in a step). A small checker in `build/ci/` enforces each, with its own tests"
    traces_to: [R-13, R-14, MG1]
    verified_by: "the checker's tests, each red first on a planted fixture (a tag-pinned action, a `-latest` runner, a `secrets.` reference, a `pip install`, a missing `permissions:`), then green on `ci.yml`; the checker runs as a CI step on both legs"
    validated_by: "a run today and a run in a year use the same actions and the same toolchain, or CI fails loudly at the pin that moved"
  - id: S0/WP15-R7
    text: "CI runs the host-job tests of S0/WP1a, `org/tools/scheduled/tests/`, on both architectures, through uv, and is red when one fails"
    traces_to: [S0/WP1a-R9, R-31, MG9]
    verified_by: "the step is in `ci.yml` and runs the directory by the command S0/WP1a states; a planted failing test copied to a `ci-trial/**` branch turns both legs red; the unplanted tree is green"
    validated_by: "the watchdog's checks keep their fixtures green on every change, on the machines the work runs on and the one it is built on"
  - id: S0/WP15-R8
    text: "CI runs `uv run pytest org/tools/tests`, from the repository root of a clean clone, on both architectures, and is red when either leg fails; this is the exact string of S0/WP2a-R16's suite command, copied word for word"
    traces_to: [S0/WP2a-R16, R-13, R-14, MG4]
    verified_by: "both legs' logs show the suite's command and its pass count, equal on the two; the toolchain test's wheel check (all locked distributions have linux/arm64 and linux/amd64 wheels or are pure Python) runs on both"
    validated_by: "this is the evidence S0/WP2a-R16 defers to this package: the tool that guards the records builds the same way on both architectures"
  - id: S0/WP15-R9
    text: "CI runs the two pytest suites, `org/tools/tests` and `org/tools/scheduled/tests`, as separate steps, never in one pytest invocation: both directories hold a `conftest.py`, and one run over both fails at collection with an ImportError on the `conftest` module name (found by the delivery PM at the WP1a-U3 merge, 2026-12-31)"
    traces_to: [S0/WP15-R7, S0/WP15-R8, R-31]
    verified_by: "`ci.yml` has two steps, one per directory, each run through uv; the logs show both pass counts (107 and 60 at the time of writing, or what they are then)"
    validated_by: "a new suite added under either directory cannot turn the other's step red by a name collision"
  - id: S0/WP15-R6
    text: "`build/pins.md` lists every pin: its file, what it fixes, how it is bumped, and whether it is phase 0's or due by M1, stating exactly D-2's split: phase 0 delivers `dev`, CI, `lean-toolchain` and `uv.lock` (with the Python and uv pins they need, and the actions' SHAs); `Cargo.lock`, `lake-manifest.json` and the image's digests are due by M1, and S0/WP10 and the first crates own their arrival"
    traces_to: [R-13, MG4]
    verified_by: "the checker (R5) fails when a pin file it knows is not listed in `build/pins.md`; a reviewer reads the page against D-2 in `org/missions/1/mission.yaml`"
    validated_by: "the chief engineer or any later PM can answer 'what is pinned, and what is not yet' from one page"
blast_zone:
  - ".github/workflows/**"
  - ".github/README.md"
  - "build/pins.md"
  - "build/ci/**"
  - "lean-toolchain"
  - ".python-version"
  - "pyproject.toml"
  - "uv.lock"
factoring:
  boundaries: []
  capabilities_touched:
    - {capability: "CI and pins (shared files)", owner: S0}
    - {capability: "records check", owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - ".github/workflows/**, lean-toolchain, pyproject.toml and uv.lock are `shared_files` kept by S0 (`org/records.yaml`); this is S0's own work, edited through units, and the ACE's approval of this scope approves them"
    - "root `pyproject.toml` and `uv.lock` (the ACE's decision: a root uv workspace with `org/tools` as a member and one root `uv.lock`): S0/WP2a's U1 creates the workspace root stub and the lock; this package adds only the `required-version` and `requires-python` pins on top of it and never edits a member's dependencies. It starts after WP2a's U1 lands"
    - "add `.python-version` to `shared_files` in `org/records.yaml` (the ACE's change; until then it is edited as part of this package)"
    - "the chief engineer's acts (requests, never done here; no unit waits on them): if he wants them, require this workflow's checks on `dev` and `main` and require actions pinned by SHA (repository settings); decide whether pull requests from forks run without approval. GitHub Actions is already enabled"
team:
  - {role: build-engineer, units: 4, points: 6}
  - {role: reviewer, units: 4, points: 2}
depends_on: [S0/WP2a, S0/WP1a]
---

# S0/WP15 — CI on both architectures, and the phase-0 pins

## Purpose

Make `dev` safe to build on: every change to the records or the documents is checked by a pipeline nobody has to
remember to run, on both architectures glassbox supports, with every input it uses pinned. This is the second
half of D-2's phase-0 part (S0/WP1a created `dev`); it is split from S0/WP2 under OD-24 and is one of the
conditions of `phase-0-accepted`. When it is accepted, tier 2 of `org/PROTOCOL.md` §7 is live and tier 1 stops
standing in for it.

Which pins are phase 0's (D-2): `dev` (WP1a), CI (this package), `lean-toolchain`, `uv.lock` (with the Python and uv
versions that give `uv.lock` its meaning) and the actions' SHAs. Due by M1, not here: `Cargo.lock`,
`lake-manifest.json`, and the image's recorded digest per architecture (S0/WP10; R-13's rebuild then joins this
pipeline as a job). No container is used in phase 0, so no runner container is pinned by digest; the hosted runner's
image cannot be pinned by digest, only by its explicit versioned label, and `build/pins.md` says so.

## What the pipeline does

One workflow, `ci.yml`, with a two-leg matrix (arm64, amd64) and read-only permissions. On each leg, from a fresh
checkout with no cache the result depends on: install uv at its pinned version and let uv provide the pinned
Python; `uv lock --check` at the workspace root; the pin checker; `records.py check`; the records suite (R8); the host-job tests (R7); the link check. Triggers: push to `dev`; pull
requests into `dev` and into `main` (the milestone PRs; the repository settings decide whether a check can block);
push to `ci-trial/**` (throwaway branches, which the ACE has allowed to be pushed to origin; each is deleted after use, and the unit report says so). It reads
no secret, publishes nothing and pushes nothing.

## Definition of good

Both legs green on `dev` within a few minutes of each push; a defect in a record, a link or a pin turns both red
with a message that names the file; the pins page is the one place the answer to "what is pinned" lives; the
checker is small enough to read in one sitting and is exactly what R5 lists.

## Definition of good enough

S0/WP15-R1 to R9 met, shown by three runs on throwaway `ci-trial/**` branches of a clean clone, each linked in
the units' reports: (1) the clean tree, green on both legs, with the records suite and the host-job tests passing on both; (2) a planted broken record, red on both; (3) a planted
dead link, red on both (a dead anchor and a missing file name in prose may share one run each or be shown by the
local checks, the reviewer's choice). The checker's own tests were red before the change and green after. Every unit
reviewed by a fresh reviewer who ran the thing; the code-reviewer, as T8's specialist, reruns the three runs at
acceptance. The throwaway branches are deleted.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Indicative unit split *(default; the PM cuts the units, each at most 8 points and about 2 hours)*

- U1 (2 points): the phase-0 pins and `build/pins.md`: `.python-version`, `lean-toolchain`, the uv and Python
  pins added to the root `pyproject.toml` of WP2a's workspace; `uv lock --check` passes locally. Starts after WP2a's U1.
- U2 (1 point): `build/ci/` pin checker and its tests, red first on each planted fixture of R4 and R5.
- U3 (2 points): `.github/workflows/ci.yml` (matrix, `fetch-depth: 0`, the records suite, the host-job tests, lychee by
  SHA with `--offline --include-fragments`), and `.github/README.md`.
- U4 (1 point): the three trial runs on `ci-trial/**` branches (clean, planted record, planted link), their results
  pasted, the branches deleted; fixes found there go back to U2 or U3.

## Agent's defaults

- **The root ruff command and `spikes/`.** A bare `uv run ruff check` at the root fails with 35 errors, all under `spikes/` (found by S0/WP2a's delivery record). The ACE's call: WP15 owns the root command and settles it; spikes are thinly built by design, so the likely answer is to exclude `spikes/` in the root ruff configuration. S0/WP2a's R16 is judged on `org/tools`. (A scope revision: the gate PM records it.)
- Hosted runners by explicit label (`ubuntu-24.04` and `ubuntu-24.04-arm`, decided by the ACE), moved by a deliberate
  bump recorded in `build/pins.md`, never `-latest`.
- Actions: only those from GitHub and from the uv and link-checker publishers, each by SHA; the number is kept
  minimal. uv through its own setup action with `version:` set to the `required-version` value; Python from uv.
- No cache: a clean clone every run, so a green run is the evidence R-13's phase-0 part asks for. A cache may be
  added later only if it is keyed by the lockfile and never changes a result.
- `concurrency` cancels superseded runs on a branch but never on `dev`.
- The Lean version in `lean-toolchain` is the release the spikes already pinned (`leanprover/lean4:v4.37.0`), unless
  S2's trade study has chosen another by then; I could not check from here that v4.37.0 is still the newest patch
  with an upstream REPL tag and bundled Lean Beam (`org/missions/1/MISSION.md`), so the build engineer checks that
  before the pin is committed.
- The Python version is the newest 3.12 patch uv provides when U1 runs (`org/missions/1/MISSION.md`: 3.12 or later);
  I could not determine today's patch version offline.
- No mission requirement names the markdown link check; its parent is R-29 and MG9 (the documents as the as-built
  record, D-1) and the plan's wording. R-42's link check of the documentation site is a different job in a different
  package. Flagged for the ACE.
- The red `dev` rule (`org/PROTOCOL.md` §12) is unchanged: whoever sees `dev` red reverts first; `dev_red_hours`
  (`ops/limits.yaml`) is the watchdog's, not this package's.
- Hand steps (creating the throwaway branches, reading the runs) are logged in the worklog with `note: manual`.
- Constraints that bind every unit: Python only through uv; the repository is public, so no secret, private path or
  personal name; no AI attribution in commits or documents; never a push to `main`; `dev` never rewritten;
  product documents name no model vendor; containers, images and volumes are `glassbox-` prefixed and removed.

## Open decisions

None. The native linux/arm64 runner (`ubuntu-24.04-arm`) is decided, and GitHub Actions is already enabled. The
link checker, the `ci-trial/**` convention and the file-name boundary are *(default)* items above.
