# GitHub configuration

## Workflows

`workflows/ci.yml` is the only workflow so far. It runs on a push to `dev`, on a pull request into `dev` or `main`,
and on a push to a throwaway `ci-trial/**` branch (each is deleted after use). One job, two legs, each native and
with no emulation: `ubuntu-24.04` (linux/amd64) and `ubuntu-24.04-arm` (linux/arm64); each prints `uname -m` first.
A leg checks out with full history (`records.py check` and the worklog replay read it), installs uv at the version
the root `pyproject.toml` requires, lets uv provide the Python of `.python-version`, and runs, in order: `uv lock
--check`, `ruff check` and `ruff format --check` at the root, the pin check (`build/ci/pin_check.py`) and its own tests
(`build/ci/tests`, a separate step), `records.py check`, the records suite
(`org/tools/tests`), the host-job tests (`org/tools/scheduled/tests`, a separate step, because both directories hold
a `conftest.py`) and the link check (lychee, `--offline --include-fragments`, over the tracked markdown; external URLs
are not fetched). No step may fail or be skipped on either leg.

The workflow reads no secret, publishes nothing, pushes nothing and has a read-only token. Every `uses:` is a full
commit SHA with its version in a comment; runners are explicit versions, never `-latest`; nothing is cached. The pins
are listed in [`build/pins.md`](../build/pins.md). A superseded run on a branch is cancelled; a run on `dev` never is.
Known limit: the lychee and uv binaries, the uv-managed CPython and the runner image are fixed by version or label, not
by hash (`build/pins.md`, "Exceptions").

## To come

Scheduled rebuild, end-to-end runs and MCP conformance workflows; the release workflow, run on a maintainer's version
tag; the documentation site's build on every push, its publishing only in the release workflow; issue and
pull-request templates (`ISSUE_TEMPLATE/` holds the two user-feedback forms; their issues are read out each quarter
into `docs/design/user-evidence.md`), `CODEOWNERS` and dependency updates.
