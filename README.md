# glassbox

**An interactive theorem interpreter for scientists and engineers.** It depends on and
leverages a trusted theorem prover, Lean 4: Lean draws the formally correct line; glassbox turns it into directions a person can follow, explore and
reuse, while they keep working in their own notation and their own Python.

glassbox is a service with three runtimes: a **Lean runtime**, the only trust root; a
**Python runtime**, where work is interpreted and experimented with; and a thin **Rust**
orchestration layer that passes messages, enforces the rules and holds no meaning. It is
exposed as an **MCP server** (its tools are the API) plus a `verify` CLI, and it saves
work as git commits that the user fetches into their own repository.

## Status

**Pre-implementation.** There is no product code yet. Mission 1 builds v1, to be released as **0.1.0**: local only,
with a small set of thin domain modules. This repository holds the context documents, the throwaway spikes that
tested them, and the folders the product will grow into. A documentation site, generated on a standard toolchain
from these documents and the Python, Rust and Lean API references, is served locally for testers during
development and published with the first release.

## Read in this order

| Document | What it settles |
|---|---|
| [`docs/users.md`](docs/users.md) | who glassbox is for, use contexts, UX goals, the theory core, build constraints, and the open design items (§8) |
| [`docs/interpretation-loop.md`](docs/interpretation-loop.md) | what glassbox is, the interpretation loop (six transitions), projection and reflection, domain modules, persistence and git, and the architectural boundaries B1–B13 |
| [`docs/glossary.md`](docs/glossary.md) | the vocabulary, kept in namespaces (§0), with a conflict index (§15) |
| [`docs/tools-inventory.md`](docs/tools-inventory.md) | the Lean ecosystem building blocks, their maturity, gaps glassbox fills, and how Rust drives Lean |

Markings: **[owner]** is the owner's stated intent; **[proposal]** is open to correction.

## Repository layout

| Folder | What |
|---|---|
| `docs/` | the context documents; `docs/design/` for design records |
| `src/` | product source |
| `tests/` | tests across subsystems and fixtures |
| `evaluation/` | user-test cards and runs |
| `build/` | container definition and pins |
| `.github/` | CI, release workflow, templates |
| `spikes/` | throwaway spikes |
| [`org/`](org/README.md), [`ops/`](ops/README.md) | the organisation that builds glassbox and its working records; [`AGENTS.md`](AGENTS.md) for agents |

## Spikes

Throwaway code that checked the documents were not overreaching. The logs are the
deliverable: what was tried, what happened, what it means for the docs. All ran on
Lean v4.37.0, linux/arm64, in containers.

| Spike | Question | Log |
|---|---|---|
| [`spike1`](spikes/spike1/) | can proof structure be extracted from Lean and projected into numpy/scipy/networkx? can Lean open its own black boxes? | [README](spikes/spike1/README.md) |
| [`spike2`](spikes/spike2/) | the docs' riskiest claims: Mathlib cache on arm64, projection, counterexamples, "proved but not meant", reflection with a check, legs from existing outputs | [LOG](spikes/spike2/LOG.md) (with [`spike2-mathlib`](spikes/spike2-mathlib/)) |
| [`spike3`](spikes/spike3/) | what the user's repository holds so Lean work, Python work and their links persist and rebuild; the repository template; the three-clone git model | [LOG](spikes/spike3/LOG.md) |
| [`spike4`](spikes/spike4/) | driving the Lean REPL from Rust; Lean Beam for interactive proof states | [LOG](spikes/spike4/LOG.md) |
| [`spike5`](spikes/spike5/) | Lean's hiding mechanisms vs glassbox's components, assembly and labels; the floor of unrolling | [LOG](spikes/spike5/LOG.md) |

## Constraints that bind everything

- Lean is the only source of mathematical truth; LLMs draft, never assert.
- Wrap and expose Lean's own tools; never build Lean tools.
- Python only through uv, with committed lockfiles; images pinned by digest.
- Portable; linux/arm64 is first-class.

## Licence

[Apache-2.0](LICENSE), the same licence as Lean, Mathlib and the Lean FRO tools glassbox wraps.
