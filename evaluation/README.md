# Evaluation: user tests

- `cards/`: each test card, committed before any data is gathered (its commit proves it came first, and the records tool refuses a run that
  predates its card): the
  assumption, the user, the metric, the pass and fail lines, and what would refute it.
- `runs/<date>-<card>/`: one run's transcripts and report: agent user-testers, simulated users on the skeleton,
  human tests, the acceptance run.

The repository is public: agent runs are committed in full; human interviews and tests only as anonymised summaries
naming no participant. Raw notes and recordings stay outside the repository. The summary milestones cite is
`docs/design/user-evidence.md`; what each card's failure changes is `triggers.yaml`. Results from the chief
engineer and his team are labelled builder-user and kept out of the thresholds.
