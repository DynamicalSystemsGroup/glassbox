# Phase 0 probes: summary

Four probes of what Claude Code exposes (S0/WP1b), and a fifth, P5, of the revised agent library (S0/WP3). Each probe file has the fixed lines `question:`, `method:`,
`procedure:`, `observation:`, `answer:`, `fallback:`, `repeated:` and `date:`, and shows shapes and booleans only. A
`partial` says in its file which part holds. P1 and P3 were repeated by fresh agents that hold the tools needed (a reviewer without the tool has not repeated a probe); P2 by a fresh reviewer (not fully blind); P4 was not run, so there is nothing to repeat.

| Probe | Answer | Fallback in force | Who must act next |
|---|---|---|---|
| P1 | partial (sessions of one linked family reach each other; other kinds not observed) | peer asks relayed through the asker's PM, except that within one linked family the gate PM may let agents ask directly | the gate PM decides on direct asks within a family |
| P2 | partial (per-turn counts in each agent's own transcript, live; one total per sub-agent in the parent's completion notice; no tool, no command, no account total) | worklog `tokens` filled by summing a transcript where it is located, else null; watercooler limit enforced by session count and length | the ACE decides whether a worklog tool reads transcripts |
| P3 | yes, conditional on a session holding the tool (account-level paid extra usage is readable, only through the app's usage tool in a session; per-package spend has no direct reading) | the spend alarm reads the `extraUsage` amount spent at each window; per-package spend by session hours and P2's token sums; `tokens_per_window_guide` stays null | the ACE writes the state line below |
| P4 | no: not run (starting sessions was not permitted; P1 was shown only within one linked family) | the watercooler does not start (org/PROTOCOL.md section 15) | the chief engineer, by allowing starting sessions; then P4 is run again |
| P5 | partial (2 of 4 roles: build-engineer and reviewer probed; python-developer and test-engineer not probed, auto mode denied starting them) | builders' briefs keep carrying the invocation and the Edit or Write rule by hand until a rerun | the ACE, for the rerun once the main checkout carries the role text |

Answer files: `P1-session-reach.md`, `P2-token-counts.md`, `P3-extra-usage.md`, `P4-watercooler.md` (P4 is `no: not run`), `P5-library-revision.md`.

## Requests to the ACE

This package edits none of the files below. Each is a request.

1. **org/records.yaml.** DONE (8296f4f: one row, `ops/probes/<id>.md`, approved by the ACE). Asked: add one row per probe record, so that `records.py check` stops reporting `record-unknown`
   for them, and one for the summary:
   - `{path: "ops/probes/P1-session-reach.md", kind: md, writers: [S0-delivery], via: edit}`
   - `{path: "ops/probes/P2-token-counts.md", kind: md, writers: [S0-delivery], via: edit}`
   - `{path: "ops/probes/P3-extra-usage.md", kind: md, writers: [S0-delivery], via: edit}`
   - `{path: "ops/probes/P4-watercooler.md", kind: md, writers: [S0-delivery], via: edit}`
   - `{path: "ops/probes/README.md", kind: md, writers: [S0-delivery], via: edit}`

   No schema is requested: they are markdown records with fixed lines.
2. **ops/state.md (the spend alarm).** Because P3 is `yes`, the spend alarm is live, with one condition. Suggested
   line: "spend alarm: live, through the app's usage tool in a session (the `extraUsage` amount spent, account level);
   it is read by a session that holds the tool, not by a scheduled shell task; a missed reading is recorded as missed;
   per-package spend is by session hours and per-turn token sums only (probe P3)." If a fresh reviewer
   repeating P3 finds the tool absent from the session that is to read it, replace "live" by "live by proxy only".
3. **ops/limits.yaml, `spend`.** No value changes. `tokens_per_window_guide` stays null until the ACE has a measured
   window (from P2's per-turn sums). Consider a comment on `extra_usage_windows` saying that a window counts when the
   `extraUsage` amount spent is higher than at the previous reading, and that readings are taken once per window by a
   session holding the usage tool.
4. **ops/limits.yaml, `lateral`.** No value changes are implied yet. P1 is `partial`, so `peer_asks_per_unit` and
   the cadence are unchanged; P4 was not run, so no watercooler cadence is set. Where tokens cannot be read for an
   agent (P2), `watercooler_max_share` is enforced by the number and length of sessions, as section 15 already says.
5. **org/PROTOCOL.md section 15 (defaults).** Three suggested changes, for the ACE to make or decline:
   - direct peer asks may be allowed by a PM within one linked family of sessions only (P1), with the relay through
     the asker's PM kept across families;
   - the watercooler's first session reuses P1's route only among one linked family, and its answer says so (P4);
   - the worklog `tokens` field and the watercooler share may be read from agents' own transcripts (P2), where those are located.
6. **ops/state.md (the day-one list).** P4 is `no: not run`, so the watercooler stays off until P4 is run and answers yes. P1 and P2
   are `partial` and P3 is `yes`; none blocks the spend alarm.
