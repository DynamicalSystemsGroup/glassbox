# Review of S0/WP26-U6 (commit 9583d03 on 541149f)

Verdict: RETURN. One blocker (R7 passes vacuously on real forms of the forbidden content) and one minor. Everything else passes.

## Checks run, and the sentence each pass certifies

1. `pin_check.py` on the tree: `rc=0`. Certifies: the committed tree satisfies R1 to R7 as coded.
2. `uv run pytest build/ci/tests -q -n 2`: `179 passed in 1.63s`. Certifies: the checker's suite, with the new R7 tests, is green.
3. R7 planted cases against the UNPATCHED checker (scratch copy of the 9583d03 tree in the session scratchpad, the checker script replaced by the 541149f one): the new image test file gives `14 failed, 16 passed`. All 14 planted-defect cases fail, and the 2 no-defect tests and the 14 clean twins pass. Certifies: each planted case in the suite really depends on the committed R7 code.
4. The cache-fill script without `GLASSBOX_FETCH_APPROVED` (run only that way, with the variable unset): `cache-fill: refused: a download needs the chief engineer's approval (GLASSBOX_FETCH_APPROVED=yes)`, `rc=3`. Certifies: the script makes no fetch without the variable. It was not run with the variable.
5. The install-pinned script fails closed (run locally on a `file://` url, with `PIN_ARCH`, `PINS_FILE` and `WORK_DIR` set to scratch values, no network). A wrong hash gives `hash-mismatch ... rc=1` and the file is removed. A missing file gives `fetch-failed rc=1`. An architecture with no line gives `no-pin rc=1`. Certifies: a hash mismatch, a failed fetch and a missing pin each stop the installer before anything is extracted or run. No test in the repository covers this; only my run does (minor, item B below).
6. Reading the Dockerfile:
   - The only base is `FROM debian:bookworm-slim@sha256:8fc23199...fe2c`, and every other FROM names a stage.
   - The last stage (`product`) sets `USER glassbox` (uid 10001).
   - It installs nothing: no python, uv, bwrap or git appears in any instruction of it. git appears only in the unshipped `fill` stage.
   - The product stage takes only `/opt/lean` from the toolchain stage.
   - The debian slim base carries none of those tools.
   Certifies: by construction the shipped stage has no Python, uv, bwrap or git, and runs non-root. The image itself was NOT built or run by me (see Docker below).
7. Pins recorded truthfully: the digest string in the image Dockerfile and in `build/pins.md` is identical (`8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c`). The two elan sha256 values are in `installers.txt` only, and `pins.md` lists the file. `pins.md` says plainly that the Lean archive, the apt packages and the Mathlib cache are not hash-pinned. Nothing was fetched to verify, so the digests are checked only for consistency, not for truth against the registry.
8. README against the files:
   - The names match: `glassbox-lean:v4.37.0`, `glassbox-mathlib-cache`, `/cache/project`, the `fill` stage built as `glassbox-lean-fill`.
   - `lake env` is not used because of git: `check.sh` sets `LEAN_PATH` directly, as the README says.
   - `chmod -R a+rX /cache` is in `cache-fill.sh`.
   - The run flags in the README match `check.sh`.
   - The README says CI does not build the image, with reasons. That is allowed by brief item 3 ("IF the pins allow it"). No workflow change was made.
9. No file under `build/` imports from or reads `spikes/`. The only hits are R-rule prose and the checker's skip list.

## Push-backs

**A (blocker): R7's forbidden rule passes vacuously on common forms.** I ran `check_image` from the committed checker on Dockerfiles that I wrote:

| Dockerfile content | Finding |
|---|---|
| `RUN apt-get install -y python3-minimal` | none |
| `RUN apt-get install -y python3-pip` | none |
| `RUN apt-get install -y git-core` | none |
| a shipped stage that is `FROM fill AS product`, where `fill` installs git | none |
| `RUN apt-get install -y python3` or `python3.11-venv` | found (correct) |
| a shipped stage that is `FROM b` and `COPY --from=fill /usr/bin/git` | found (correct) |

The cause is that `FORBIDDEN_RE` ends with `(?![\w-])`, so `python3-minimal` and `python3-pip` are not matched. Those are the normal Debian package names for installing Python. It also covers the inherited case, because the git rule looks only at the instructions written inside the last stage, not at the stages it builds FROM. In this Dockerfile `fill` (with git) sits directly above `product`, so that mistake is one edit away. Required to pass:
- (a) A planted case for `python3-minimal` and one for `python3-pip` goes red and its clean twin stays green. For example, a package or word merely containing "python", such as `pythonic-name`, stays green.
- (b) Git in any stage the last stage descends from (its FROM chain) is found.
- (c) Each new case is shown failing against the current checker first.
- (d) Ideally `git-core` and `python3-*` extras are covered.

**B (minor): the install-pinned script's fail-closed paths have no test.** The checks in item 5 were run only by me. Add a test that runs the script on a `file://` pin with a wrong hash and asserts a nonzero exit and that nothing is extracted. It needs no Docker, so CI can run it.

## Docker and what I did not rerun

`docker ps --filter name=glassbox-` was not empty: another agent's container `glassbox-u1-w1` was running, so I started no container. The only local `glassbox-` image is `glassbox-skeleton:latest`. The builder's image tests (test_image_check.py under the image tests folder) and `check.sh` on the real image were NOT rerun, and I sign nothing about the run-time properties (no network, read-only root, non-root, version, absence of python, bwrap and git, Mathlib probe). Read by eye, `check.sh` looks sound: each property has a FAIL path, the absence checks use `find -xdev` over the whole image filesystem, and the sabotage flags relax one run flag each. After fixing A, a run of those tests on a free Docker is still owed by whoever has the stand-in.

## Fetch facts

The source, version, hash and size that the procedure would fetch are recorded in the build README, `installers.txt` and `pins.md` (elan 4.5.0 both architectures with sha256; the Lean archive about 1.02 GB on aarch64 with no recorded hash; the Mathlib cache 7.79 GB unpacked). I did not verify any of them against the network.

## Environment

Darwin arm64, uv-managed Python 3.12.12, pytest with `-n 2`. The scratch tree and probes are under the session scratchpad folder, in a directory named u6-rev.
