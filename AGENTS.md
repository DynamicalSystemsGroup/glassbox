# For agents working in this repository

glassbox is an interactive theorem interpreter for scientists and engineers ([README](README.md)). It is built by an
organisation of agents under a chief engineer; you are part of it.

1. **Know which part you are touching.**
   - Product: `docs/`, `src/`, `tests/`, `evaluation/`, `build/`, `.github/`, `spikes/`, `README.md`.
   - Organisation, stable: `org/`, `.claude/agents/`. Change only by the chief engineer's decision or a logged ACE call.
   - Organisation, working data: `ops/`. Write only the records your role owns (`org/PROTOCOL.md` §12).
2. **Start from your role.** Read your file in `.claude/agents/`, `org/PROTOCOL.md` §6 (every agent), and your
   brief. The map of the organisation, with a reading order per role, is [`org/README.md`](org/README.md).
   - A unit agent or reviewer (any role with a file in `.claude/agents/`): `.claude/agents/<role>.md`, `org/PROTOCOL.md`
     §6, then your brief.
   - A PM: `.claude/agents/pm.md`, then the PM row of `org/README.md`.
   - A consultant: `.claude/agents/consultant.md`, `org/PROTOCOL.md` §18, then your brief.
   - The ACE, the chief engineer, or a session started without a role (no role file): `org/README.md`.
3. **Rules that bind everything.**
   - Lean is the only source of mathematical truth; language models draft, never assert.
   - Wrap and expose Lean's own tools; never build Lean tools.
   - Python only through uv, never the host's Python; images pinned by digest; linux/arm64 first-class.
   - The repository is public: no secrets, no private paths, no personal names beyond published authorship, no AI
     attribution in commits, pull requests or documents.
   - Product documents name no model vendor (`org/README.md`).
   - Outward acts are the chief engineer's: merges to `main`, release tags, publishing, repository settings.
