# Market and user review, round 5 (glassbox, branch mission/1)

Reviewer archetype: market and user-research lead for developer and scientific tools. Read-only. Non-binding.

Method: I read the three start files, my round-4 review, the ACE's response, `git diff c1b285e..HEAD` (as the files now stand), `evaluation/triggers.yaml`, the new scout beat, the S0 plan (WP6a–c, WP13, WP14), and R-32, R-33, R-35, R-40. I ran read-only checks only.

## Verdict

Round 4's findings were taken up. Most became rules, not facts. The loop from evidence to decision is now designed well enough for a pre-implementation project. Three things remain.
- Nothing yet exists that a stranger could meet: no card, no first reader named in the README, no quickstart.
- The post-release loop depends on a person and a channel that nobody has named.
- The loop assumes a steady cadence, and the chief engineer has said his availability is ad hoc and bursty.

## What is now sound

- **Inconclusive bands.** Every row of `evaluation/triggers.yaml` (lines 7–74) has a band with a named default, so TC-3 = 6 now resolves: "U4's emphasis stays as planned" (line 29). This closes round-4 finding 2. The file's header requires every fired trigger and every inconclusive result to appear in his next report (lines 5–6), which closes finding 4.
- **Sharper fail lines.** TC-1 defines "real instance" as a named person who wrote a claim of that kind within the last year (lines 8–10). TC-7 now fails below 3 claims, not 0 (line 56).
- **TC-5 as a screen.** R-33 (`mission.yaml:490-496`) and `triggers.yaml:41-46` require one more round before the hosted path. A 2-versus-3 split can no longer fire the expensive branch.
- **Card-before-run and cohort.** WP6a commits the ten card skeletons first and drafts one named 0.1.0 cohort (`plan.yaml:141-151`). The records check refuses a run that predates its card (`triggers.yaml:2-3`).
- **Client-domain question.** WP6c asks each interviewee which of DSG's four domains, if any, matches their work (`plan.yaml:163-175`). R-40 stays "on paper, stretch" (`mission.yaml:559-565`), which is the right protection of scope.
- **After 0.1.0.** `MISSION.md:268-273` gives one channel, one metric and one weekly reader (D-14).
- **A scout on user evidence.** `ops/scouts/user-evidence.md` exists, and its findings feed card inputs, never card results.

## Findings, ranked

### 1. The post-release loop has a metric but no target, no owner and no clock (high; cost: low)

- `MISSION.md:270-273` says "one named maintenance role", but D-14 says "who fills them is decided later" (`mission.yaml:236`). The weekly reader therefore has no person during the 90 days.
- The metric, "external users reaching a first reflected result", has no threshold. It also cannot be read until someone triages the friction form.
- With cadence "estimated after the fact", a weekly duty is the thing most likely to lapse silently.
- **Recommendation.**
  - Name the reader before the tag. An agent role is acceptable if its output goes to the chief engineer's report.
  - Set a floor and a decision for the first quarter. Example: fewer than 5 external first results by day 90 means a debrief into the cards and a cohort change, not silence.
  - Make the cadence batchable. A fortnightly or ad hoc "triage sweep" that logs the date of the last sweep suits bursty availability better than "weekly". Silence then becomes visible.
- **Cost:** half a day of writing.
- **Refutable:** it fails if the 0.1.0 handoff names no reader and no number.

### 2. Nothing a stranger can meet exists yet (high; cost: low to medium)

- `evaluation/cards/` does not exist (`ls` fails). I accept this for now, because the plan commits the skeletons as WP6a's first act. Still, the machinery is only on paper again, as in round 4.
- README does not name a first reader or give a quickstart. The ACE adopted a README quickstart that does not depend on the site (round-4 response, D list). `README.md:15-21` is still a status paragraph, and the "Read in this order" table points only at design documents.
- **Recommendation.**
  - Put a "Who this is for, and the first thing to try" block in the README at M1. It should name the WP6a cohort and link the friction form.
  - Add a gate line to M1 that the README names that reader and gives a quickstart.
- **Cost:** a few hours at M1. WP6a's cohort page is the input.
- **Refutable:** it fails if a cohort member cannot reach the friction form from the README in two clicks.

### 3. TC-1 and TC-3 together leave one cell undefined (medium; cost: low)

- R-32 fires only when TC-1 fails (at most 1 in 12) and TC-3 reaches 10 or more (`mission.yaml:482-483`). The TC-1 row's "changes" says U4 and U2 lead "if TC-3 passes; otherwise the primary user is raised as an intent gap" (`triggers.yaml:12-14`).
- TC-3's band 4–9 sets "R-32's branch does not fire" (line 29). TC-3's own "pass" threshold is never stated, so "passes" in the TC-1 row is ambiguous.
- The combination TC-1 fails with TC-3 in 4–9 is the likeliest outcome for a niche subject. It resolves to "intent gap", but the TC-3 row and R-32 imply "branch does not fire", which leaves U1 as primary with no real instance.
- **Recommendation.** Add a two-by-two or three-by-three table in R-32 that gives the decision for each TC-1 band and TC-3 band. State that "passes" means 10 or more.
- **Cost:** an hour.
- **Refutable:** a reader should derive the decision for TC-1 = 0, TC-3 = 6 from R-32 alone, and today the two files disagree.

### 4. Seeded and mock evidence still outnumbers human evidence at M1 (medium; cost: none)

- WP6b, the agent testers, runs in phase 1. WP6c, the human interviews, is "never blocking" and has a fallback to desk counts (`plan.yaml:163-175`). The humans in WP13 are "his group first".
- If his bursty availability means that recruiting never happens, M1 and 0.1.0 will rest on provisional locks that expire. R-30 handles this correctly, but only if that expiry is reported.
- **Recommendation.** Add to the report line a count of "human results received" against "needed", so a thin evidence base is seen as a number and not discovered at the tag.
- **Cost:** one line in his report.
- **Refutable:** it fails if a reader of his report cannot see how many outsiders have been interviewed.

### 5. The channel for announcement is still unnamed, and the cohort may be unreachable from it (medium; cost: low)

- `MISSION.md:270` leaves the channel to him, which is correct (an outward act). But WP6a's cohort (for example Lean users who use AI assistants, or control researchers posting Lean artefacts) and the channel must match. Nothing checks that.
- **Recommendation.** Have WP6a's one-pager name the channel that reaches its cohort, and put that pairing in front of him at M1 as one decision.
- **Cost:** a paragraph.

### 6. The held-out set and the scout have no first output yet (low; cost: none)

- The scout beat reads "Not yet surveyed" (`ops/scouts/user-evidence.md`). That is fine, because the first pass is WP5, after WP1a.
- Watch for one risk: the scout's findings feed card inputs, while the same organisation runs the agent testers. Record who reads the scout's output before a card is committed, so that evidence cannot adjust a card after its data starts.

## Domains and users

- **U1 is still the first row and still unsupported by outside evidence** (`docs/users.md`). R-32's hedge and R-39's architecture independence now protect the build from that, so I no longer consider it a blocker.
- **Client domains** (control, game theory, market design, ML systems with humans) are served on paper by R-40. The interview question will show by M1 whether an outsider recognises any of them. If none does, treat the modules as stretch indefinitely and say so in the 0.1.0 release notes.

## What is still missing before 0.1.0 meets real users

In order:
1. A named triage reader, a numeric first-quarter floor and a batchable sweep rhythm (finding 1).
2. A README with its first reader and a quickstart (finding 2).
3. The R-32 decision table (finding 3).
4. A "human results received" count in his report (finding 4).
5. The channel matched to the cohort (finding 5).

Together these cost about one to two days, and none blocks phase 0.
