# Tests across subsystems

- `contracts/`: each interface contract's tests and the fake its provider ships.
- `integration/`, `e2e/`: the integration suite and end-to-end runs, the running skeleton included (S10).
- `trust/`: planted-failure tests of the trust model (B1 to B13).
- `fixtures/`: versioned fixtures: the smoke claim, the worked example, the seeded misformalised claims.
- `design/`: structure tests of the design documents under `docs/design/` (the capability map first) with planted bad
  fixtures under `design/fixtures/`. Run with `UV_PYTHON_PREFERENCE=only-managed uv run pytest tests/design -q`.

Unit tests live beside their code in `src/`. Results stay in CI; delivery records cite the run.
