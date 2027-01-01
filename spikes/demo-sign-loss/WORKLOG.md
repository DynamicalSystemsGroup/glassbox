# S0/WP23 worklog: where did the sign go?

Append-only. The PM writes it. Register lines are the ACE's, not kept here.

## 2027-01-01

- PM session started by the ACE. The branch was reset to `origin/dev` at 44880f6, a clean worktree with nothing lost.
- Read the recipe `glassbox-tall-demo-recipe-sign-loss.md` (10329 bytes) and the prototype bundle
  `glassbox-sign-loss-test-case.zip` in full. The zip holds 22 files, unzipped into an empty scratch directory outside the
  repository. It is prototype evidence only, and no result is inherited from it.
- Bundle hashes (SHA-256): zip member `sqrt-audited-export.ndjson.gz` is
  b145c5504b0601ff7f98d3837e79ce86c554ac4cc5802ef5a88e94329b8b1474 (7.4 MB, not committed). Its manifest names the
  uncompressed `demo.ndjson` at 3fe1e7c5189b0756889c245e7aed4e6fa4fb51c99d762f4117f34b4c512c3566.
- Environment check: the image `glassbox-skeleton` is sha256:8fc5b4987fc6… on arm64, with the volume
  `glassbox-skeleton-mathlib`. The walking skeleton's lake-manifest pins Mathlib at b19a33db3379b26e9dd8e640ee93c4f0548fca0a
  on Lean v4.37.0, which matches the recipe. The image contains `leanchecker` and `lean4lean`. `bwrap` is absent,
  and no `lean4export` binary turned up at the first look.
- Scope drafting was dispatched to a scope-writer. Nothing is built before the ACE approves.
- The scope-writer delivered `SCOPE.md`: 8 goals, 21 requirements, units U0 to U9 at 29 points, and 5 open decisions
  (about 99k tokens). The PM checked it against `org/SCOPES.md` §4. It has purpose, goals and non-goals, deliverables
  at paths, a runnable `verified_by` and a `validated_by` per requirement, a blast zone, a team with its reason and the
  factoring. All 23 trace ids exist in `org/missions/1/mission.yaml`. Over caps: 29 points against 21, and 24 hours
  against the 8-hour spike box, is open decision 2. The draft was committed on the branch.
- Correction: the PM's first report went to the chief engineer instead of the ACE, and he pointed that out. The PM
  settled open decisions 1, 3, 4 and 5 itself: five statuses (the recipe is the specification), the id DEMO-1 until the
  register assigns one, export-tool need raised only if U0 finds none, intent pending. Only the cap waiver (decision 2)
  went to the ACE, with the scope.
