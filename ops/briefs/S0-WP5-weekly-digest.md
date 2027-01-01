# The outside watch: digest for the chief engineer's report (S0/WP5, first surveys, 2027-01-01)

Drafted by S0's delivery PM from the two beat files' `## Where things stand` sections, for the weekly report
(`org/PROTOCOL.md` §11). The DIR-37 paragraph is `ops/scouts/dir-37-report-paragraph.md`, added as it stands.

## The Lean 4 ecosystem beat (`ops/scouts/lean-ecosystem.md`)

Nothing changed under the toolchain pin: Lean v4.37.1 is the newest stable release and v4.38.0-rc2 the newest
pre-release, and the pin (v4.37.0) stays, by the ACE's call of 2027-01-01 (register line 120), until v4.38 stable
ships. Three findings went to the risk register (RK-16, RK-17). (1) The MCP specification has a new revision
(2026-07-28) that drops the initialise handshake and sessions; two of the four clients in the matrix and the Rust MCP
library already speak it. (2) The v4.38 line temporarily switches off the two bundled independent checkers, and the
bundled `nanoda` 0.4.31 on our pin is reported not to check recursor rules; rung 4 of the trust ladder is marked
degraded in `docs/tools-inventory.md`. (3) Loogle is pinned to Lean v4.30.0-rc1, and Lean Beam's own release
validates only 4.34 to 4.36. The watch's trigger check found no recorded reversal trigger fired.

## The user and market evidence beat (`ops/scouts/user-evidence.md`)

Commercial Lean-backed verification is now aimed at engineers and their code (a prover service taking C, C++, Rust and
Verilog, and a second company working on autoverification), which widens the incumbent risk RK-10 beyond lean-lsp-mcp.
Public traces of practitioners using Lean in control and optimisation are in the tens per category (raw matches, not yet
read), so the question of who the primary user is (TC-1) has a larger pool to trace. Statement fidelity is now a studied
problem. The Lean tracker's soundness stream matters to the audit: four reports of a kernel or checker accepting False
were closed as not planned (the maintainers point to the export route), one was fixed after our pin, and three are
open and unreviewed, of which two give exit status 0 with a clean `#print axioms` (one is reported on 4.37.1, one
reproduced by its reporter on 4.37.0, none by us). The audit now rests on the export route, recorded as `export_check`
(register line 121).

## What was not looked at

Neither beat has had a second pass; the second pass is S0/WP5b and starts when the reporting window has passed. No
binary release content was fetched except one file list of a release archive, read once by a reviewer and recorded.
