# S0/WP5-U1 review (the Lean beat survey)

Two fresh reviews of the unit's branch (the reviewers had no write tool; their final replies are summarised here by the
delivery PM). Unit: `ops/scouts/lean-ecosystem.md`, the events section and `Read by` column of both beat files, and,
by the ACE's call on the toolchain pin (register line 120), three places in `docs/tools-inventory.md`.

## Review 1 (head c788fe3): PASS

- Gates: `records.py check` 0 findings, ruff exit 0, blast zone two files.
- Every R1 item has a survey row (23 rows) and a client row each for four clients, each dated and sourced. Twelve rows
  and the four client rows were spot-checked against live pages by read-only requests and held.
- Findings F1 (v4.38.0-rc2 stops bundling the `nanoda` and `lean4lean` checkers, temporarily), F2 (the MCP
  specification revision of 2026-07-28) and F3 (`#print axioms` under the module system) were confirmed, with wording
  notes.
- Notes: N1 the ChatGPT caveat had no cited source; N2 F3 must say that `collectAxioms` throws by default for
  unloaded imported bodies while `#print axioms` runs `lake collect-axioms`, and F1 must keep "temporarily" and its
  condition; N3 one phrasing for the limits-study triggers. Trial merge with the user-evidence branch: one conflict,
  in that file, mechanical.

## Review 2 (head a899245): PASS

- The ACE's call authorised exactly the inventory edit made (rung 4 degraded, the audit floor, the replay-mode note,
  the arm64 note). The diff is three places in the inventory and nothing else.
- Each added sentence was checked against the primary pages (issues 16730, 17675, 17691, 17623, 17089; pull
  requests 16717, 16903, 17137): supported. No sentence says a fix is available for the pin.
- Notes, all fixed in the final commit: the arm64 row must say the issue was reported on 4.36.0 and 4.37.1 and is
  reported fixed in 4.38.0-rc2; "export route not affected" holds for 17691 and 17089 only; 14977 is an issue, not a
  pull request.
- Bundling: the v4.37.0 tag's source lists both checkers and builds both. The reviewer also read the file list of the
  shipped linux/arm64 archive from the zip's central directory by a ranged request (no download, no unpack, nothing
  run): `bin/` holds `nanoda_bin`, `lean4lean`, `leanchecker`, `leanchecker-paranoid`, `con-leche`, `con-ron`. The
  ACE had not approved a try; it accepted the file-list read this once and ruled that any fetch of binary release
  content, partial or whole, needs its approval first. The binary was not run, so its version and behaviour are
  unchecked; a trigger records that a fixed `nanoda` build being pinned starts that check.

Closure: all notes fixed at ff4c721; the merged branch passes `records.py check` and ruff.
