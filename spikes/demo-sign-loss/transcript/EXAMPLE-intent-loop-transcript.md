EXAMPLE TRANSCRIPT (an illustration only; it is not a record of any user's intent, and nothing in it is evidence)

THROWAWAY SPIKE (S0/WP23-U5). This file shows how the intent loop handles a revision, a confirmation and a later change. It
was produced by running the code in `intent/` against a temporary store; the numbers are the real ones for the delivered
records. **Every line in quotation marks below is written by the example's author and is marked
[EXAMPLE WORDS, NOT A USER'S].** Every line below that states a status, an id or a version begins with "(example)", so that
no such line can be lifted out as a fact. No record of this example sits in the delivered store (`intent/store/` holds no
confirmation), and the delivered status of "user intent confirmed" is "pending". A reader must not take any of it as the
chief engineer's, or anyone's, confirmation.

What the identity check is: this checks the asserted identity against the configured role; it does not authenticate a person.

## 0. The surprise

- (example) The interface has shown the original claim, `claim:magnitude`, version `ce9325ee3ab80b05`.
- (example) Its reflection is `reflect:magnitude:5bf91daef57e6931`, for every real x, with no assumption.
- (example) The exact table shows that the expected cancellation sqrt(x**2) = x fails at 16 of the 33 sample points, all negative.
- (example) Status of "user intent confirmed": `pending` (no confirmation exists).

## 1. Revision: the user chooses "cancellation"

Example user, choosing (the choice is the only input the loop takes):

    "I meant that the root cancels the square, but only for x at or above zero." [EXAMPLE WORDS, NOT A USER'S]

The loop does not edit the original claim. It makes a NEW claim and a NEW reflection from the cancellation record:

- (example) New claim id `claim:cancellation`, claim version `2e4463eea35e52d6`. The original stays `claim:magnitude`.
- (example) New reflection `reflect:cancellation:7296855af00767bd`, version `glassbox-reflect/0.1+dfc73d53ff5d1b7a`.
- Expression Eq(sqrt(x**2), x), domain Real, hypothesis and chosen assumption `0 ≤ x`.
- The same 33 exact points: the 17 points with 0 ≤ x agree; the 16 points k = -16 .. -1 are marked `out of domain`. They are
  kept as counterexamples to the original expectation and are not marked as violations. The excluded population is exposed
  by sample id so the interface can highlight it.
- The corrected claim's own formal status comes from the `cancellation` declaration's Lean results, on route (a) and route (b).

The revision is recorded in the store as a revision, not a confirmation.

- (example) Status of "user intent confirmed" after the revision: `pending`.

## 2. Confirmation

The designated user is a role (`chief-engineer`), configured in `intent/designated_user.json`. Two attempts:

- An assistant asserts the identity "assistant" and gives no words. Refused. Nothing is written.
- The example user asserts the role and gives words:

      "Yes: this is the claim I mean. Confirmed for x at or above zero." [EXAMPLE WORDS, NOT A USER'S]

  The record keeps those words verbatim, the ids and versions of the claim and of the reflection, the chosen assumption
  `0 ≤ x`, a timestamp, and links (path and SHA-256) to the evidence shown: the cancellation reflection record,
  `lean/captures/results.json` and `audit/report.json`.

- (example) The record ties the words to `claim:cancellation` version `2e4463eea35e52d6`.
- (example) Status of "user intent confirmed": `confirmed`, by confirmation record 1.

## 3. A change makes the status "not confirmed"

Example user, a little later:

    "Actually, put the magnitude claim back." [EXAMPLE WORDS, NOT A USER'S]

- (example) The current claim is now `claim:magnitude` again, a change of claim, domain and assumptions.
- (example) The confirmation in step 2 was for `claim:cancellation` version `2e4463eea35e52d6`; it does not carry over.
- (example) Status of "user intent confirmed": `not confirmed`.

A new confirmation is required. Confirmation record 1 stays in the store as history, with its words and its links, and is
marked as not matching the current claim. The same happens for a change of the expression, the domain, the assumptions or the
reflection version (each is tested).

## What this example is not

It is not a confirmation, not a user's words, and not evidence of intent. It is a labelled illustration of the handling. The only
way the delivered status becomes `confirmed` is that the designated user confirms, in their own words, in a store they write
to themselves (`intent/confirm.py`, run at a terminal).
