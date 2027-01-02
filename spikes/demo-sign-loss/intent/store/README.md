# The delivered intent store (S0/WP23-U5)

THROWAWAY SPIKE. This directory is the confirmation store in its delivered state. **It holds no confirmation.** The status
"user intent confirmed" is therefore "pending".

- Nothing is confirmed by default, by a commit, by an assistant or by a test. Only the designated user confirms
  (`../designated_user.json` names a role, not a person), and only by an act of their own, with their own words.
- No agent writes a confirmation here. Tests write only to a temporary store.
- A confirmation, when one exists, is a file under `confirmations/` that keeps the user's words verbatim, the claim and
  reflection ids and versions, the chosen assumptions, a timestamp and links to the evidence shown. A change to the
  expression, domain, assumptions or reflection version makes the current status "not confirmed"; the old record stays as
  history.
- The identity check compares the asserted identity with the configured role. It does not authenticate a person.
- The example transcript in `../../transcript/` is an example. No record of it sits here.
