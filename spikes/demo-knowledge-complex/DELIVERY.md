# Delivery

U7 owns the rest of this file (WP25c).

## Findings

- F1, the image is not pinned by the launch policy: [log/U10.md](log/U10.md#f1-the-image-is-not-pinned-by-the-policy)
- F2, the targets `/`, `/proc`, `/sys` and duplicate targets are not refused: [log/U10.md](log/U10.md#f2-root-proc-sys-and-duplicate-mount-targets-are-not-refused)
- F3, no isolated test of the policy answer's NUL terminator (v17): [log/U10.md](log/U10.md#f3-no-isolated-test-of-the-policy-answers-nul-terminator-mutant-v17)
- F4, `KC_POLICY_PLACES_ROOT` is unrecorded and unconfined: [log/U10.md](log/U10.md#f4-kc_policy_places_root-is-unrecorded-and-unconfined)
- F5, a symlinked scratch marker has no test (a2): [log/U10.md](log/U10.md#f5-a-marker-that-is-a-symlink-mutant-a2)
- F6, `run.sh hygiene`'s leftover-container check counts every running `glassbox-kc-` container, including those of
  other runs in progress, so it fails whenever parallel work runs a container. Reproduction: start any
  `glassbox-kc-` container (another step's Lean print or audit), then run `run.sh hygiene`; it reports
  `HYGIENE-FAIL container-running`. What the product needs: the launch policy labels every container it starts with
  the package and run id, and hygiene counts only containers carrying this package's label that outlive their run.
  Carried to U7 (WP25c).
