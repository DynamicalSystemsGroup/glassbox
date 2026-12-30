# Spike 1: taking proof structure apart (throwaway)

The first spike, run before the logging convention of later spikes. Its findings are
cited from the docs as "spike 1".

| File | What it tried |
|---|---|
| `Dockerfile` | the first spike image: Debian, elan, Lean v4.37.0, the REPL, uv |
| `Proofs.lean` | small proofs whose structure is taken apart: chaining with explicit premises, a helper lemma, induction |
| `Extract.lean` | a metaprogram appended to `Proofs.lean` that walks proof terms and emits each proof as a graph of premises and steps (`GLASSBOX_JSON` lines in `kernel.out`) |
| `Check.lean` | what Lean means by "true": `decide` over Booleans works, over arbitrary propositions it does not; `exact?` in core |
| `All.lean` | `Proofs.lean` and `Extract.lean` combined into one file to run |
| `project.py` | a uv inline script projecting those graphs into networkx / numpy / scipy and drawing `proof_graphs.png` |
| `BlackBox.lean` | can Lean open its own black boxes: `simp?`, simp rewrite traces, `show_term`, `grind`, `exact?` |
| `req.json`, `tactics.json` | REPL requests and the tactic data returned |

What it established, as cited in the docs:
- proof structure can be extracted and projected into the Python ecosystem;
- `simp?`, traces and `show_term` turn automation into explicit, replayable steps
  (`docs/tools-inventory.md` §2);
- `omega` produced opaque auxiliary lemmas (`docs/tools-inventory.md` §2);
- pins are scoped: naive reachability over the extracted graph misattributes
  dependencies once a pin is discharged (`docs/glossary.md` §1).
