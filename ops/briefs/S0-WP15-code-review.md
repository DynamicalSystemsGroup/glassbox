# S0/WP15 code review (T8 specialist), against dev f01fc0c

Reviewer: code-reviewer. Clone read-only; planted defects were tried in scratch copies under the scratchpad, not in the clone. CI trials were not run (the acceptance-reviewer's).

## What I ran (all `UV_PYTHON_PREFERENCE=only-managed uv run ...`, exit codes read)

| command | result |
|---|---|
| `uv run pytest build/ci/tests -q` | 143 passed, exit 0 |
| `uv run build/ci/pin_check.py` | no output, exit 0 |
| `uv lock --check` | Resolved 16 packages, exit 0 |
| `uv run ruff check build/ci` / `ruff format --check build/ci` | clean, exit 0 / 0 (root config covers build/ci) |
| the three action SHAs vs `git ls-remote` of their tags | all match: checkout v7.0.1, setup-uv v10.4.2, lychee-action v2.9.0 |

Red first, checked by running the final tests against earlier checker code: against the stub (402ffe5) 76 failed, 67 passed. Against the pre-fix checker b61b4d1 with the final tests, 8 fail (the twine and folded-permissions tests, and the five uv-pin tests), 135 pass. So the tests of the U2 fixes are red before the fix and green after, and each has a clean twin.

Mutation probe (I weakened the checker in a scratch copy, one line each, and ran the suite). Killed: twine, exact-uv check, SHA check, permissions value, member requires-python, version comment, setup-uv branch, publish-action regex, `.python-version` member, runner `-latest`, secrets, digest, R6 listing, second lock, `--push`. Survived (no test fails):
- the member `lean-toolchain` disagreement branch (pin_check.py:317-325). R4 names it, and only the member `.python-version` is tested.
- the `~=` operator in `satisfies` (pin_check.py:155-156). No test of it.

## Findings, ranked

### M1 (medium). `env` options are mis-parsed, so the shell checks can be skipped by `env -u X`, and ci.yml has such a step. pin_check.py:384-389
`commands()` pops `env` and then any word starting with `-`, but not that option's argument. `env -u FOO python x.py` leaves `FOO` as the first word and passes. So does `env -u FOO git push origin x`. I confirmed both in a scratch copy: exit 0, no finding. `env FOO=1 git push` is caught. The workflow's own Host-job step is `env -u UV_PYTHON_PREFERENCE uv run ...`, so the one step that uses this form is not checked. The record does not state this evasion, so it is an unstated defect, not one of the stated limits.
Fix: stop popping `-` words generically. Pop `env`'s own options by a table (`-u NAME`, `-C DIR`, `-S`, `-i`), or resolve with `shlex` and a small wrapper-spec dict. Add a planted fixture (`env -u X python`) with a clean twin (`env -u X uv run ...`).

### M2 (medium). The host-job step installs unpinned, unlocked packages. ci.yml:67
`uv run --no-project --with pytest --with pyyaml --with jsonschema ...` resolves the latest versions from the index on every run, with no lock and no hash. R5's validated_by says "a run today and a run in a year use the same toolchain, or CI fails loudly at the pin that moved". Here a new pytest, pyyaml or jsonschema release changes the run silently. The command is WP1a's (scope R7 says to run "the command S0/WP1a states"), and `--no-project` is there so the host-job tests keep the dependencies the job has on the host (WP1a-R9). But `build/pins.md` "Exceptions" does not list it, and the record does not mention it.
Fix, either one: (a) add `--with pytest==x --with pyyaml==x --with jsonschema==x` equal to the locked versions, or `--constraints` from `uv export --frozen`, or (b) list it under "Exceptions: pinned by version, not by hash" as a stated limit and have the checker flag a `uv run --with` that has no `==`. Option (b) is the minimum for acceptance, since the record's R5 limits omit it.

### L1 (low). The pin checker is large against the scope. pin_check.py (680 lines) and test_pin_check.py (831 lines)
The scope says "small enough to read in one sitting and exactly what R5 lists", and sized U2 at 1 point. 680 lines is large for that. I read it all and it is readable: the node-level YAML walk is tidy and the rules are explicit. The size comes from line-accurate findings, a PEP 440 evaluator (`satisfies`, 30 lines) and `exact_uv`. I do not call it a defect. If U2b adds shell resolution it needs a budget, or the 30 `satisfies` lines could drop for a `packaging` import, which would be a new dependency and needs approval. No dependency was added by this work package: uv.lock and the member dependencies are unchanged, and pyyaml already comes from the records tool. No second implementation of another subsystem's capability exists.

### L2 (low). `runs-on: ${{ vars.X }}` and other non-literal labels pass. pin_check.py:456-464
Only literal scalars under `runs-on` and `matrix` are scanned for `-latest`. A label from `vars.` or `fromJSON` passes (confirmed). This is a corner. State it, or flag any `runs-on` expression that does not resolve to a matrix key.

### L3 (low). R1's "no `continue-on-error`, no `if:` on the matrix" is not a standing check. scope R1 verified_by
The record says it was grepped once. The checker does not look for `continue-on-error` or `if:`, and I confirmed `continue-on-error: true` on the job passes. A one-line addition to R5-style checks would stop `dev` going green with a leg allowed to fail, which is what R1 exists to prevent. Not blocking, since R1 does not put it in R5's list. I recommend adding it with U2b.

### L4 (low). The R4/python-version rule is unreachable through CI. Observed
Run as `uv run build/ci/pin_check.py`, uv rejects a `.python-version` that contradicts `requires-python` before the checker starts. The record's trial 52990166758 says this, and I reproduced it. The rule fires only when the script is run directly (I got `R4/python-version: 3.11.9 contradicts ...` that way). The rule is correct and tested, but the "pins2" trial and the clean one do not show any R4 rule red in CI, as the record states. No fix needed. Keep the limit stated.

### L5 (low). Local composite actions are not scanned. pin_check.py:531, 626
`uses: ./...` returns early and only `.github/workflows/*.yml` is read. A composite action under `.github/actions/` could hold an unpinned `uses:`, a bare `pip` or a push, and nothing would see it. None exists today. Say so in `.github/README.md`, or scan `.github/actions/*/action.yml` when one appears.

### L6 (cosmetic). The publish message is wrong for `release` and `publish` action hits. pin_check.py:564
It reads "publishes or pushes an image" for any matching action name. Reword it.

## The U2 review fixes (f1b1dc9, 1b28e01 with tests 1bf53b1, e4c3f14): PASS

- f1b1dc9. It moves `twine` from "any bare twine" to the `("twine","upload")` pair and keeps a permissions finding on one line (`' '.join(value.split())`). I read the diff. The tests are red against b61b4d1 (the clean twin `twine check` and the folded-permissions case both fail there) and green now. Removing the pair fails exactly one test (mutation above). The one-line assertion is a regex over every output line, so it cannot pass vacuously. Accept.
- 1b28e01. `exact_uv` treats `==x.y.z` and `x.y.z` as one pin, and a range in `required-version` is a finding. I checked that uv itself accepts the bare form (`required-version = "0.9.18"` locks with uv 0.9.18). The four new case pairs are red before and green after. Mutation of the exact-pin check is killed by 2 tests. One thing to know: a range root with a matching range in CI yields exactly the root finding, not a second one. That is correct and tested.
- Not covered by either fix: the `twine` change narrowed the rule to the `upload` subcommand, but it still only fires when twine is the first word (see the twine section).
- Re-review verdict: both fixes stand. Register-audit IN-ACE-43 can record this as their re-review.

## Twine upload (R5/publish)

Confirmed. `uv run twine upload dist/*`, `uvx twine upload dist/*` and `uv run --with twine twine upload dist/*` all pass with exit 0 (scratch copies). The rule keys on the first word after wrappers, and the only way twine gets onto a runner in this repo is through uv, since pip is forbidden. So the rule as written can only catch a bare `twine`, which is already unreachable by policy.

Acceptable as a stated limit with U2b pending: yes. The real controls hold: the token is `contents: read` (checked, any write is a finding), `persist-credentials: false` on checkout, and `secrets.` and `secrets:` are findings (I confirmed `${{ secrets.X }}` and `secrets['X']` are caught), as is `id-token: write`. A PyPI upload needs a secret or OIDC, so a stray `uv run twine upload` cannot succeed without first tripping one of those. The checker is a guard against mistakes, not against an adversary who controls the workflow file. The limit must stay in the record, and the acceptance should not claim "nothing is published" as checker-proven beyond that.

What U2b must cover (each with a planted fixture and a clean twin):
1. Resolve the effective command through `uv run [options, including --with X and -- ] CMD`, `uvx CMD`, `uv tool run CMD`, `pipx run CMD`. Then apply the publish and python tables to CMD: `uv run twine upload` red, `uv run twine check` green.
2. Fix `env` (M1) and `sudo -u`/`-E` option arguments. Reuse the same resolver.
3. `bash|sh|zsh -c '...'`: recurse into the string. Today quoted text is replaced with `""` at pin_check.py:381, which is what hides `bash -c "python ..."` and the `-c` arguments.
4. The command's basename: `/usr/bin/python3`, `./.venv/bin/python`, `/usr/bin/git push`.
5. `git` global options before the subcommand: `git -C x push`, `git -c k=v push`, `git --git-dir=x push`. Confirmed that `-C` and `-c` pass.
6. A few more verbs: `docker image push`, `docker buildx imagetools create`, `gh api -X POST` to refs or releases (all pass now), `xargs CMD`.
7. Tests for the same things in multi-line `run: |` and folded `>` scalars (line numbers), as the current suite does for the existing rules.

## Stated evasions (`bash -c`, absolute python path, `git -C x push`)

All three confirmed (exit 0). They are one defect family, command resolution, and U2b item list above covers them. As stated limits they are acceptable for the same reason as twine: the token, secret and permission rules bound the damage, and the workflow file is review-gated. Because M1 is a fourth member of the family that the record did not name, the record's limit sentence should add `env -u X ...`.

## pins.md and the stale `>=3.11`

In this tree the cell reads `>=3.12` (build/pins.md:20), so the record's correction is in. It did matter when it was wrong: nothing caught it (I put `>=3.11` back in a scratch copy and the checker stayed silent). Should the checker compare the page? A limited check is worth it and cheap: R6 already asserts each pin file name is on the page; extend it to assert that the page contains the literal values the checker already has in hand (the `lean-toolchain` string, `.python-version`, `requires-python`, `required-version`), about 15 lines. Full prose comparison is not worth it. I do not make it blocking for WP15, because R6's verified_by names only the file listing; I recommend it for U2b. The `.python-version` value `3.12.12` and the lean string are also repeated in prose on that page, so they have the same drift risk.

## Conformance to R4 to R6 and the hermetic rules

- R4: all fixtures the scope names are exercised red in tests (contradicting `.python-version`, member `requires-python`, second `uv.lock` (a lock under `spikes/` allowed), `lean-toolchain` absent or malformed (`v4.37`, `-rc1`, `nightly`)). My scratch runs agree. Gap: only the unit tests show them red, not CI (known, stated).
- R5: every `uses:` is a full SHA with a version comment and they match upstream tags. Runners are `ubuntu-24.04` and `ubuntu-24.04-arm`, native. Read-only token, no `secrets.`, no publish or push step. Python only through `uv` (host-job step runs `uv run --no-project --managed-python`, with `UV_PYTHON_PREFERENCE` unset for that step on purpose). No cache. Missing: M2 (unpinned `--with`) and the stated limits.
- R6: the page lists every pin file and states D-2's split; the checker enforces the file names.
- linux/arm64 is first-class: the matrix is native on both legs, `fail-fast: false`, the same steps on both, no `if:`, no `continue-on-error` (L3 for the standing check).
- No secret read, nothing published or pushed; no new dependency; `ruff` covers `build/ci`.

## Verdict

U2 fixes: pass (re-review done).

Overall: pass with stated limits, plus two items I ask the office to take before or with acceptance:
1. M1: fix the `env` option parsing, or put `env -u X ...` in the stated limits next to the other evasions. I prefer the fix, folded into U2b.
2. M2: pin the host-job step's `--with` packages, or list that unpinned resolution under "Exceptions" in build/pins.md and in the record's R5 limits.

Neither blocks if the office accepts them as stated limits with U2b open. The low items (L1 to L6, the two surviving mutants, the pins.md value check, the standing `continue-on-error` check) go in U2b's brief. U2b stays HELD and its scope should be the list above.
