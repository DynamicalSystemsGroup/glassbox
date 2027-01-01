# S0/WP4a-U6 review (the contract matrix and the external interfaces)

One fresh architecture review (`docs/design/contract-matrix.yaml`, `docs/design/external-interfaces.md`). The reviewer
had no write tool; its reply is summarised here by the delivery PM.

## Pass 1 (e91151b): returned, two blockers and notes

Sound: the 90 ordered pairs once each, 28 held cells agreeing with the capability map's triples in both directions (the
reviewer's own pair-level check), no unknown cell key in the real file, the two mutual pairs in different phases, the
eight interfaces with every field, the planted `sorry` and `axiom` named by each status-bearing adapter test, WebAssembly
deferred with its trigger, no private path or vendor name. Blockers: the suite size omitted the end-to-end runs that
R8 names (28 contract-pair tests plus the smoke claim and the worked example, 30 runs); two `none` reasons went beyond
or against the map (S4 also consumes S9's module-contract; nothing places a call to verify in S1). Notes: the S5/S9
phase rationale, the pin wording (versions live in the lock files and image digests, new rows only for pins with no home),
the export route's `export_check` and audit floor in the shared rule, the fake-is-not-evidence sentence, the reason for
S1's two `none` cells, and 16 thin `none` cells that are true but circular.

## Fixes (7eb96fc)

All blockers and notes 3 to 7 were applied; no design reason exists for the 16 thin cells and none was added. The ACE's
ruling on open question 16 (register of 2027-01-01): no crate dependency outside the contracts; S1's use of S6's
sandbox-supervisor crate goes inside S6's contract to S1 (interpretive-runtime, widened to name the crate's interface);
one contract per pair, the count stays 28. The delivery PM checked the fix commit: two files only, `uv run pytest
tests/design -q` on a scratch merge with U5: 160 passed, records check 0, ruff check and format clean. The wording-only
fixes had no second review.

## Carried

- `docs/design/decomposition.md` open question 16 still reads open and needs closing by its owner.
- The matrix test ignores unknown cell keys and null values (a YAML flow-mapping cell with a comma in `reason` silently
  adds null keys) and checks contract names but not pair-level agreement with the map: the U2 test follow-up.
- `tests/design` is run by no gate and no CI: one step in `ci.yml` after U5 and U6 are on `dev` (the ACE approved the
  scope amendment); the gate's own check is S0/WP20's.
- Adapter contracts name pins that live in lock files; new rows of `build/pins.md` only for the MCP protocol revision,
  the runtime version and the client versions.
