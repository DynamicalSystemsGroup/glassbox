# Probe P3: can paid extra usage beyond the plan allocation be detected locally, and if not, which proxy stands in

This record is made from the delivery PM's reading of an app tool, not from a probe run by the recording agent. The
recording agent holds no usage tool (its tools are file read, edit, write, shell and hand-back), so it did not read the
tool itself; the shape below is the delivery PM's account. Nothing here is a figure.

question: Can paid extra usage beyond the plan's allocation be detected from what the app or command line exposes locally; if not, which proxy stands in, and how good is it? (S0/WP1b-R3)

method: The delivery PM read the session-management usage tool that the app exposes to a session (it is a tool in the session's tool list, not a command-line command and not a file). It reads local app state. No billing page was opened, no account page was opened, and nothing was tried to exceed an allocation. The recording agent added a read of its own tool list and of the command-line version command (see `date:`).

procedure:
1. In a session that holds the app's session-management usage tool (not every session does; a shell-tool unit agent does not), call it with no arguments. Do not open any billing or account page.
2. Read the result as shapes. It has three parts. Record only which fields exist and what each means, never a value:
   - the plan's limit windows: a list, each entry with a label, a percent used and a reset time;
   - an `extraUsage` block with four fields: `enabled` (boolean), the amount spent, a monthly limit and a unit;
   - for a session, its context-window use: tokens used against the window, a percent, where auto-compact starts and the largest categories.
3. Record the boolean `extraUsage.enabled` as true or false only, and whether the amount-spent field is present and numeric. Do not record the amount, the limit, the unit's code, any percent or any reset time.
4. In a shell-tool agent, run `claude --help` and look for a usage, cost or plan command or flag (P2 did, and found none), and note that the tool in step 1 is absent from that agent's tool list.
5. Run `date -u +%Y-%m-%dT%H:%MZ` and `claude --version`.

observation:
- The usage tool exists in sessions that are given it. It returns the three parts in procedure step 2.
- Fields that separate in-plan use from paid extra use: yes. The limit windows describe use against the plan's allocation (percent used, per window, with a reset time). The `extraUsage` block is separate: `enabled` says whether paid extra usage is switched on for the account, and the amount-spent field is a number that starts to move when paid usage starts, so a rise in it between two readings is paid extra usage. The monthly limit is the cap on that spend and the unit says what the numbers count.
- Scope of the reading: the account as a whole. Neither block splits by session, by work package or by agent. The context-window part is per session and is not a spend figure.
- Timing: read on demand, at the moment of the call (a reading, not a history). The tool returns no series, so the alarm's "in N windows within M days" must be built from readings taken and recorded over time by whoever reads it.
- Route: the tool only. No file the recording agent could read, and no command-line command, carries the block (the command line lists no usage, cost or plan command, as P2 found for the same version). The reader must therefore be a session that holds the tool.
- Source: it reads local app state, so it needs no billing page. Whether the app refreshes that state from the account service, and how often, was not observed.
- Not observed: movement of the amount spent with paid use (the reading is taken as meaning that from the field's own name and unit; two readings some minutes apart showed it unchanged and the plan windows unchanged); the finding that no command-line command shows usage, cost or plan is probe P2's (from `claude --help`), not a step of this unit; what the reading shows for an account with no extra usage configured; whether the amount resets with the month or the window (the tool names a monthly limit, which suggests a month, but this was not tested); whether the tool exists in other app versions; whether a unit agent in a sub-session can be given it.
- Nothing was spent, approached or tried; no figure, plan name, id or reset time is recorded.

answer: yes

proxy: none needed for detecting extra usage for the account (the `extraUsage` amount spent, read by a session with the usage tool); for per-package or per-agent spend, a weak proxy: agent-session hours and session count (the `spend.session_hours_per_window_guide` basis), refined by P2's per-turn token sums from each agent's own transcript

proxy quality: detection of the account's paid extra use is direct and exact in kind (a moving number, not an inference). Attribution is poor: the number is for the account, so it cannot say which work package or agent caused it. Session count and hours are easy to compute and move with use, but a long idle session and a heavy one weigh the same, so they are a coarse guide. P2's token sums per agent (from the transcripts, per turn, live) are a good guide to relative effort between agents and packages, but they are not money, they exist only for agents whose transcript is located, and they do not show whether a plan allocation was exceeded. Taken together they allow ranking packages by use and noticing a period when extra usage began, not pricing a package.

fallback: In `ops/limits.yaml` terms: the `spend.extra_usage_windows` (2) and `spend.extra_usage_lookback_days` (7) alarm can read the `extraUsage` amount spent: one reading per reporting window, and a window counts as "extra usage" when the amount is higher than at the previous reading (or enabled and above zero at the first). The reader is whoever raises the spend alarm (the watchdog or the weekly report), and it must run in a session that has the usage tool; a scheduled shell task or a unit agent without the tool cannot read it. If no session with the tool is running when a reading is due, the reading is missed and recorded as missed, not as zero. `spend.tokens_per_window_guide` stays null until a measured window exists; this probe measures none (it records shapes only), and the ACE sets it from the first readings taken with P2's per-turn token sums. `spend.session_hours_per_window_guide` stays the guide for per-package spend. If the tool is not available to the session that must read it, the answer falls back to `partial` by proxy (session hours and P2 token sums against the plan's windows) and ops/state.md says the spend alarm is live by proxy only.

repeated: 2026-12-31T04:47Z by the delivery PM (the reviewer, a fresh agent, holds no usage tool and reviewed the record's form and reasoning only). The usage tool was called a second time in a session that holds it: the same shape came back (plan limit windows with a label, a percent used and a reset time; an extraUsage block with enabled, amount spent, monthly limit and unit; the session's context-window use), the amount spent and the windows unchanged since the first reading, and nothing local to read besides. Answer unchanged: yes, with the limits above. FRESH-AGENT REPEAT, 2026-12-31T08:37Z: a fresh general-purpose agent that holds the usage tool (reviewer agents do not) called it once and reported the same shape: top-level `plan` and `context` blocks; `plan` has a status, the plan name, a windows list (each with a label, a percent used, a reset time and a time-to-reset string) and an extra-usage block (enabled: true; amount spent and monthly limit as numeric strings; unit); `context` has the session's token use, window size and categories; the tool takes an optional session id defaulting to the caller's own. No figure was recorded. Answer unchanged: yes, conditional on a session holding the tool.

date: 2026-12-31T04:44Z, Claude Code 2.0.76 (Claude Code) from the command-line version command; the app whose usage tool was read may differ and its version was not read
