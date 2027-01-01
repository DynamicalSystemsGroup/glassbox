---
id: S0/WP24
title: "where did the sign go? A demonstrator of the loop on Real.sqrt_sq_eq_abs (spike, DEMO-1)"
type: T1
subsystem: S0
status: draft
approval: "the ACE (S0's own work package; a T1 spike that exercises the trust path), with the trust-reviewer attending; in the register, logged by the ACE. Provisional id: the register assigns the final one (open decision 4)"
acceptance: "the ACE, with the trust-reviewer; recorded under spikes/demo-sign-loss/ (LOG.md and DELIVERY.md), and the ACE logs the register lines. The PM commits on the branch claude/demo-sign-loss-e95cb3 only; no merge gate, no merge to dev and no pull request while the freeze holds (until PR #2 merges to main)"
goals:
  - id: S0/WP24-G1
    text: >-
      a user can start from the surprising action (recipe §1): the expectation and wording kept, the signed input -3,
      the exact calculation shown (square 9, nonnegative square root 3, expected by cancellation -3), with no
      nonnegativity assumption added silently
  - id: S0/WP24-G2
    text: >-
      the three worlds (conceptual-embodied, proceptual-symbolic, axiomatic-formal) are linked views of one artefact
      (recipe §2): selecting a sample in one selects it in the others, and selecting an assumption highlights the
      population it excludes
  - id: S0/WP24-G3
    text: >-
      the theorem `Real.sqrt_sq_eq_abs` is imported and inspected (recipe §3): its name, source pin, elaborated type,
      referenced proof constants and real Lean results are kept, and the unrestricted cancellation claim is never
      labelled proved; every "Lean checked it" names its route (a, b or c, see Trust)
  - id: S0/WP24-G4
    text: >-
      reflection originates in the elaborated declaration (recipe §4): quantifier, real domain and no hypotheses in
      structured metadata, the relation a live unevaluated expression, the semantic choices and the radicand scope
      explained, unknown constructs explicitly unsupported
  - id: S0/WP24-G5
    text: >-
      an exact exploration runs from the reflected expression (recipe §5): the 33 points k/2, rows with their
      provenance, a curve and a gap histogram with coverage labels, floats for drawing only
  - id: S0/WP24-G6
    text: >-
      the reflection is reconstructed and checked (recipe §6): a restricted Python to Lean compiler, the generated
      statement, a pointwise equivalence against the imported declaration's own type, an operator-level Abs check and
      the refutation of the broken mapping, with unsupported nodes explicit
  - id: S0/WP24-G7
    text: >-
      the intent loop closes and the evidence stays separate (recipe §7 and §8): confirm magnitude, confirm
      cancellation on x ≥ 0, or refuse back to Ask; five separate statuses each with its own evidence; confirmation
      tied to claim and reflection versions, invalidated on change, history kept; an export audit whose result is
      recorded honestly
  - id: S0/WP24-G8
    text: >-
      the nine injected defects of recipe §9 each give their expected observation in one runner, and LOG.md answers the
      question and states what the loop, the reflection, the reconstruction check and the status separation must do
      in the product (an input to the trust-model work opened by the ACE's call P2, register line 162, and to the chief
      engineer's demonstrator pipeline)
non_goals:
  - "product code: nothing in src/, no crate, no kept service code (R-22); the demonstrator is throwaway under the spike rules"
  - "any change outside spikes/demo-sign-loss/: no ops/, org/, docs/, CI or shared-file change, and no register line written by this package"
  - "the 8-bit fixed-point rounding demonstration: a later, separate package"
  - "a new download of any kind: a new download needs the chief engineer's typed yes, and otherwise becomes an open decision (decision 3)"
  - "a general Python to Lean compiler: the compiler supports the declared fragment and nothing more"
  - "any claim that SymPy, the plotting code or the compiler is verified in general: the round trip shows the generated instance only"
  - "a fabricated user confirmation: user intent confirmed stays pending unless a designated user actually confirms; an example transcript is explicitly labelled as an example"
  - "building Mathlib on the host, or anywhere: Mathlib comes from the existing read-only volume"
  - "building or patching any Lean tool (B7): leanchecker, lean4lean, the export tool and the comparator are wrapped as shipped"
  - "promoting the comparator trial to a product claim: it is evidence only"
  - "deciding the product trust model or the product's design: the package informs them; a finding that needs a change is handed to its owner"
deliverables:
  - {id: S0/WP24-D1, path: spikes/demo-sign-loss/pyproject.toml, serves: [S0/WP24-G2, S0/WP24-G4, S0/WP24-G5, S0/WP24-G6, S0/WP24-G7]}
  - {id: S0/WP24-D2, path: spikes/demo-sign-loss/lean/, serves: [S0/WP24-G3, S0/WP24-G4, S0/WP24-G6]}
  - {id: S0/WP24-D3, path: spikes/demo-sign-loss/reflect/, serves: [S0/WP24-G4, S0/WP24-G5]}
  - {id: S0/WP24-D4, path: spikes/demo-sign-loss/reconstruct/, serves: [S0/WP24-G6]}
  - {id: S0/WP24-D5, path: spikes/demo-sign-loss/explore/, serves: [S0/WP24-G5]}
  - {id: S0/WP24-D6, path: spikes/demo-sign-loss/intent/, serves: [S0/WP24-G7]}
  - {id: S0/WP24-D7, path: spikes/demo-sign-loss/views/, serves: [S0/WP24-G1, S0/WP24-G2]}
  - {id: S0/WP24-D8, path: spikes/demo-sign-loss/audit/, serves: [S0/WP24-G3, S0/WP24-G7]}
  - {id: S0/WP24-D9, path: spikes/demo-sign-loss/tests/, serves: [S0/WP24-G8]}
  - {id: S0/WP24-D10, path: spikes/demo-sign-loss/transcript/, serves: [S0/WP24-G7]}
  - {id: S0/WP24-D11, path: spikes/demo-sign-loss/run.sh, serves: [S0/WP24-G8]}
  - {id: S0/WP24-D12, path: spikes/demo-sign-loss/LOG.md, serves: [S0/WP24-G8]}
  - {id: S0/WP24-D13, path: spikes/demo-sign-loss/DELIVERY.md, serves: [S0/WP24-G8]}
requirements:
  - id: S0/WP24-R1
    text: >-
      Every check is rerun inside this package, and no result is inherited from the prototype bundle. The environment is
      the existing image `glassbox-skeleton` (sha256:8fc5b4987fc606086f2856c4b803e3698ae45fdd648a46eedbdac8748e4482a6,
      arm64) with the volume `glassbox-skeleton-mathlib` mounted read-only and the network off; Lean v4.37.0 and Mathlib
      b19a33db3379b26e9dd8e640ee93c4f0548fca0a, each read from the running container and recorded. Python runs through
      a local pyproject.toml and `UV_PYTHON_PREFERENCE=only-managed uv run`, with `PYTHONDONTWRITEBYTECODE` unset before
      any test run. Large binaries (the export, about 47 MB raw and 7 MB gzipped) are never committed: the log cites
      each by SHA-256, size and the command that regenerates it. The bundle's published hashes are compared, not relied on
    traces_to: [R-13, R-14, MG4]
    verified_by: >-
      `spikes/demo-sign-loss/run.sh env` exits 0: the image digest, `uname -m`, `lean --version`, the Mathlib rev and the
      volume's read-only mount are printed and equal the pins; the run fails with a named message for a planted wrong
      digest, a writable mount and a container with the network on; `git ls-files spikes/demo-sign-loss` lists no file
      over 1 MB and no `.ndjson` or `.gz`
    validated_by: >-
      a reviewer with only the repository, the image and the volume reaches the same hashes for the regenerated
      artefacts (or the log says which differ and why)
  - id: S0/WP24-R2
    text: >-
      The three demo declarations check in Lean on the pins: `magnitude`, `negative_counterexample` and `cancellation`,
      as written in recipe §3. For the imported theorem the package captures its declaration name, the source pin with the
      GitHub link, its elaborated type (printed from the environment, not typed), the proof constants the named
      declarations refer to, and `#print axioms` for each of the four names, each as a file with the command that made it
    traces_to: [R-1, R-7, MG2, MG3]
    verified_by: >-
      `run.sh lean` exits 0 and writes the capture files; a test reads them and asserts the four names, the pin, a
      non-empty referenced-constants list and the axiom lines; a planted change of `magnitude`'s statement to
      `Real.sqrt (x ^ 2) = x` makes the run exit non-zero (the file no longer checks)
    validated_by: >-
      the captured type is the one the reflection (R6) and the reconstruction check (R13) consume, so the chain from
      Mathlib's theorem to the user's view has one source
  - id: S0/WP24-R3
    text: >-
      Unrestricted cancellation `∀ x : ℝ, Real.sqrt (x ^ 2) = x` is never proved, never labelled proved and never given a
      proved status. A test file states it and Lean rejects it (an expected failure recorded with Lean's own error); the
      checked refutation is the `negative_counterexample` instance at -3, which is not a failure of the magnitude theorem.
      The only cancellation claim that checks carries `0 ≤ x`
    traces_to: [R-1, R-7, MG3]
    verified_by: >-
      `run.sh lean-negative` exits 0 only if Lean exits non-zero on the unrestricted statement with an error that is not
      a timeout or a crash; a grep of every generated page, record and the runner's output finds no "proved" next to the
      unrestricted claim (the test reads structured fields, not prose)
    validated_by: >-
      the -3 surprise ends in a checked refutation of the user's expectation while the theorem it came from stays intact
  - id: S0/WP24-R4
    text: >-
      Trust is explicit. Wherever the demonstrator says "Lean checked it" it names its route: (a) `lake env lean` on our own
      file in the container, which is the claim's own process and so the route the P2 hole applies to; (b) an independent
      kernel replay of an export (`leanchecker --from-export`, paranoid, `lean4lean`); (c) an optional `lake comparator`
      trial with the Mathlib theorem as the trusted statement, which is evidence only and may fail for lack of `bwrap`.
      The known P2 holes are labelled where they apply: a claim file is code (elaborator code can forge an output and exit
      0), the reflector is itself elaborator code run in-process, a text scan is never the guarantee, and imported Lean runs
      at import (R-20; here trusted by the pin and the network being off). Each outcome of each route is recorded honestly,
      including a route that could not start. Nothing here is offered as product trust
    traces_to: [R-1, R-20, MG3]
    verified_by: >-
      a test over the views, the records and DELIVERY.md asserts that every Lean-check statement carries a route field in
      {a, b, c} and a result in {accepted, rejected, could not run, no result}, and that the P2 holes text is present
      wherever route a is the only route; a planted statement with no route fails the test
    validated_by: >-
      the trust-reviewer, reading only the delivered views, can say for each success which authority stands behind it and
      which hole it is exposed to
  - id: S0/WP24-R5
    text: >-
      The opening shows the user's own words and expectation unaltered, then the signed-input control at x = -3 with
      `input -3`, `square 9`, `nonnegative square root 3`, `expected by cancellation -3`, computed exactly from the
      reflected expression. No nonnegativity assumption is added at ingestion, and the assistant's narration is shown as
      supplementary and marked so; the authoritative content is the deterministic reflection with its id
    traces_to: [R-34, R-2, MG2, MG8]
    verified_by: >-
      `pytest spikes/demo-sign-loss/tests/test_open.py` (through `UV_PYTHON_PREFERENCE=only-managed uv run`): the opening
      record holds the verbatim expectation text, the four values as exact rationals, the domain field equal to "all real
      numbers", and a narration field whose source is "assistant" and never the source of a value
    validated_by: >-
      a reader who sees only the opening can state what was expected and what happened, and can see which words are the
      machine's and which are the assistant's
  - id: S0/WP24-R6
    text: >-
      Reflection comes from the elaborated Lean declaration, deterministically and without a language model. A structured
      reflection record holds: the declaration name and source pin; variable x with domain real; quantification "for every
      x"; hypotheses none; the relation `Eq(sqrt(x**2), Abs(x))` as a tree; a reflection id and version and the hash of the
      captured artefact. The same declaration reflected twice gives an identical record. A construct the reflector does
      not know yields an explicit `unsupported` result naming the construct, never a guess. The record is built from the
      artefact captured in R2, and the code that builds it contains no model client
    traces_to: [R-2, R-34, MG2, MG3]
    verified_by: >-
      `run.sh reflect` exits 0 twice and the two records have the same SHA-256; a test asserts the fields above; a test
      feeds a declaration with an unknown construct (the prototype's baseline case: real square root before the extension
      existed) and asserts `unsupported` with the construct named; an import scan of `reflect/` and `python/` finds no
      model-client package
    validated_by: >-
      the record states the quantifier and the domain that a bare SymPy equality does not, so the user sees what was
      reflected rather than what SymPy makes of it
  - id: S0/WP24-R7
    text: >-
      A Python loader turns the reflection record into a live, unevaluated SymPy relation with left and right sides
      inspectable, with guards: the relation is never eagerly converted to `True` (or `BooleanTrue`), and `sqrt(x²)` is
      never replaced by `x` or by `Abs(x)` on load. The guards are code that fails loudly, not a comment
    traces_to: [R-2, R-34, MG2]
    verified_by: >-
      `pytest spikes/demo-sign-loss/tests/test_loader.py`: the loaded object is an `Eq` whose `lhs` prints as
      `sqrt(x**2)` and whose `rhs` is an unevaluated `Abs(x)`; the symbol is real; the structure guard raises on a relation
      that is `True`, and on one whose left side is `x`
    validated_by: >-
      inspecting the loaded object shows both sides of the claim, which is what the three worlds need to link
  - id: S0/WP24-R8
    text: >-
      The reflection explains its semantic choices and does not read an empty attachments list as "no choices": the real
      domain, the nonnegative-root convention (`Real.sqrt` is the nonnegative root), and the radicand-scope caveat. This
      fixture's radicand `x ^ 2` is always nonnegative, so it does not justify mapping Mathlib's `Real.sqrt` to Python's
      square root in general: Mathlib gives 0 on negative arguments and Python libraries differ. The caveat is stated in
      the record and in the views, and a reflection of `Real.sqrt` on a radicand that is not provably nonnegative returns
      `unsupported` with the caveat as its reason
    traces_to: [R-34, MG8]
    verified_by: >-
      `pytest spikes/demo-sign-loss/tests/test_semantics.py`: the record has non-empty attachments naming the three
      items; the reflector given `Real.sqrt (x - 1)` returns `unsupported` with the zero-on-negatives reason
    validated_by: >-
      a reader learns that "sqrt" in the record is a Lean convention, not the function of their Python library
  - id: S0/WP24-R9
    text: >-
      The exact exploration is generated from the reflected expression, not from a hard-coded formula: the 33 exact
      rationals k/2 for integer k from -16 to 16. Each row holds the input, the reflected left and right sides, the gap
      from expected cancellation, theorem agreement and agreement with the user's initial expectation, all as exact
      rationals or booleans, with the theorem comparison and the expectation comparison separate. Counts: 33 rows satisfy
      the magnitude equality; the 16 negative inputs fail cancellation; the 17 nonnegative inputs satisfy it; at x = -3
      both sides equal 3 and the gap from x is 6. Floats are used for drawing only and never for a verdict
    traces_to: [R-5, MG2]
    verified_by: >-
      `pytest spikes/demo-sign-loss/tests/test_explore.py`: the counts above; every value is a `Rational`; an
      AST scan of `explore/` shows no `float` in a verdict path; changing the reflected expression in a fixture changes
      the rows (the rows are not hard-coded); the independent recomputation (`k/2` squared, rooted, by integer arithmetic)
      equals the rows
    validated_by: >-
      the user's surprise at -3 is matched by one row with both sides 3 and gap 6, and sample agreement is shown as
      evidence about a grid, never as a proof
  - id: S0/WP24-R10
    text: >-
      Every sample and figure links to its provenance: the expression, the theorem name, the source pin, the reflection id
      and version, and the sample population. A figure or row whose provenance names a different theorem version or
      expression than the current reflection fails validation. The curve shows the exact points with connecting lines as
      visual aids, beside the identity diagonal (the V against x); the gap histogram is labelled "this grid of 33 points,
      not a probability law over the real numbers"
    traces_to: [R-9, R-2, MG2, MG8]
    verified_by: >-
      `pytest spikes/demo-sign-loss/tests/test_provenance.py`: every row and both figures' sidecar files carry the five
      provenance fields; validation passes on the current records and fails on a planted record citing another pin;
      the histogram's caption contains the coverage label
    validated_by: >-
      a reviewer following the links from any plotted point reaches the row, the reflection and the declaration without
      a gap
  - id: S0/WP24-R11
    text: >-
      The reconstruction is automatic and independent. A restricted Python to Lean compiler reads the loaded expression
      tree and generates `def reconstructed (x : ℝ) : Prop := Real.sqrt (x ^ 2) = (if 0 ≤ x then x else -x)`; `Abs` is
      translated on its Python-side meaning as a conditional, not copied from Lean's `|x|`. A node outside the declared
      fragment gives an explicit `unsupported` result naming the node, and no Lean text is produced. The statement is
      generated for the fixture; nothing is hand-written per fixture
    traces_to: [R-2, R-3, R-5, MG3]
    verified_by: >-
      `pytest spikes/demo-sign-loss/tests/test_compiler.py`: the generated text equals the expected string above; a
      tree containing `sin(x)` and one containing a Python `lambda` (an AST construct outside the fragment) each give
      `unsupported` with the node named and no output; the compiler module has no import of the reflection loader's
      Lean-side code (`Abs` is not looked up from Lean)
    validated_by: >-
      the reconstruction is a check on the reflection and never an input to a proof (B6) or the inverse of projection (B9):
      the views and the log say so, and a test asserts no generated file is imported by `lean/` proof files
  - id: S0/WP24-R12
    text: >-
      Lean checks the reconstruction pointwise against the imported declaration's own elaborated type, which is taken from
      the declaration (stated by reference to `Real.sqrt_sq_eq_abs`'s type, or checked against it with `type_of%` or an
      `example` that unifies with it), not a hand-retyped copy. The prototype's `roundtrip` retyped the statement; that is
      a defect fixed here. Lean also checks absolute value at the operator level (`|x| = if 0 ≤ x then x else -x`) and
      refutes the broken mapping `Abs(x) → x` at -3. A fixed proof strategy is allowed; a per-fixture hand-written
      statement is not
    traces_to: [R-1, R-7, MG3]
    verified_by: >-
      `run.sh roundtrip` exits 0 on the generated file; a grep of the generated file shows no literal `Real.sqrt (x ^ 2) = |x|`
      on the imported side; the defect test (R19, row 1) mutates the compiler to emit `x` for `Abs(x)` and the run exits
      non-zero at the operator check and the -3 refutation holds; a second planted mutation (imported side retyped with
      a wrong statement) is caught by a check that the imported side resolves to the constant `Real.sqrt_sq_eq_abs`
    validated_by: >-
      the trust-reviewer finds no statement typed by hand on the imported side and can say what the equivalence does and
      does not show (the generated instance, not the compiler in general)
  - id: S0/WP24-R13
    text: >-
      The export audit covers the named demo declarations with their dependencies: the export of the named declarations
      (`magnitude`, `negative_counterexample`, `cancellation`, the generated `reconstructed`, its equivalence and the
      operator check) and the imported theorem. Three independent replays run: the default kernel `--from-export`,
      `leanchecker` paranoid `--from-export`, and `lean4lean`. The audit then does a declaration-membership check for
      every named declaration, an axiom inventory, and a check that each exported named statement has the type the source
      gives. It records tool versions, exact commands, exit codes, reports and hashes. The first step confirms that an
      export tool is present in the image; if none is, the audit stops with no download and raises open decision 3. The
      result is stated for this artefact only: it is not promoted to full-suite acceptance (nanoda, con-leche and con-ron
      are not run), and it is not inherited for a modified artefact, which is re-exported and replayed
    traces_to: [R-7, R-18, R-20, MG3, MG7]
    verified_by: >-
      `run.sh audit` exits 0 with an `audit/report.json` holding, per tool, version, command, exit code and report hash, and
      per declaration, membership and axiom inventory; the explicit axioms equal {propext, Classical.choice, Quot.sound}
      or the report says what differs; editing one source declaration then re-running without a new export makes the
      freshness check fail (the export's hash no longer matches the source)
    validated_by: >-
      the route (b) results say what was replayed and by whom, and a reader cannot take them as a claim about the whole
      library or the Python side
  - id: S0/WP24-R14
    text: >-
      An optional `lake comparator` trial is run once, time-boxed, with the Mathlib theorem as the trusted statement and
      our `magnitude` as the solution; the result is recorded as evidence only, labelled route (c), not a product claim. It
      may fail for lack of `bwrap` or a missing tool; that failure is a recorded outcome, and `lake check --paranoid`,
      which cannot start without `bwrap`, is recorded as "could not run" with its exit code. No sandbox-disabling option is
      used
    traces_to: [R-7, MG3, MG7]
    verified_by: >-
      `run.sh comparator` exits 0 in every outcome and writes `audit/comparator.json` with route "c", a result in
      {accepted, rejected, could not run}, the command and the exit code; a test asserts the result is never copied into
      the formal-checked status
    validated_by: >-
      the log tells the product trust-model work whether Lean's own statement-versus-solution tooling is usable in this
      image, with evidence
  - id: S0/WP24-R15
    text: >-
      Five evidence statuses are kept separate, each with the evidence it requires, and no one substitutes for another:
      formal statement and proof checked (an actual Lean run on the named declarations, with its route); export audit (the
      exact exported artefact, membership, axiom inventory, tool versions, commands, exit codes, reports); reflection round
      trip checked (the generated reconstruction and the successful pointwise and operator checks); simulation agreement
      (exact records, the sample population, separate comparisons with the theorem and with the initial expectation); user
      intent confirmed (an actual confirmation tied to the final version). A status with missing evidence reads "not
      established" or "no result" with its cause, never a default success; a checker crash or timeout is "no result", not
      proved, false or refused
    traces_to: [R-1, R-4, R-7, R-11, MG3]
    verified_by: >-
      `pytest spikes/demo-sign-loss/tests/test_status.py`: each status is computed from its own evidence files and changes
      only when they change (flipping the simulation records leaves the other four unchanged); removing an evidence file
      gives "not established"; a fake checker that crashes and one that times out each give "no result" with the cause
    validated_by: >-
      the user interface shows five rows, and a reader can name, for each green row, the file that earns it
  - id: S0/WP24-R16
    text: >-
      The intent loop offers three choices after the surprise: magnitude (keep the theorem for every real x);
      cancellation (restrict to x ≥ 0, regenerate the views, the reflection and the checks with the assumption explicit,
      keeping the negative samples as counterexamples outside the corrected claim's domain and never marking them theorem
      violations); neither (refuse the reflection, explain the mismatch, return to Ask). Selecting the assumption
      highlights the excluded population (the 16 negative points)
    traces_to: [R-4, R-34, MG2, MG8]
    verified_by: >-
      `pytest spikes/demo-sign-loss/tests/test_intent.py`: the cancellation path produces a new claim id and reflection
      version whose record holds the hypothesis `0 ≤ x` and whose rows mark the 16 negatives `out of domain`, none of them
      `violation`; the refusal path returns state `ask` with the recorded gap; the corrected claim's Lean check
      (`cancellation`) is run by `run.sh lean` for its own status
    validated_by: >-
      the user sees that the corrected claim and the original are two claims, each with its own evidence
  - id: S0/WP24-R17
    text: >-
      Only the designated user confirms, and the record keeps the user's actual words, the claim and reflection ids and
      versions, and the chosen assumptions. Nothing is confirmed by default, by a commit, by an assistant or by a test. A
      change to the expression, the domain, the assumptions or the reflection version makes the current intent status
      "not confirmed" and requires a new confirmation; the earlier confirmation stays as history with its links. The
      delivered state of user intent confirmed is "pending" unless a designated user has actually confirmed. The transcript
      in `transcript/` shows revision and confirmation handling and is labelled, on its first line and in its file name, as
      an example, with the example's words marked as not a user's
    traces_to: [R-4, R-11, MG2, MG3]
    verified_by: >-
      `pytest spikes/demo-sign-loss/tests/test_confirmation.py`: the initial delivered store has no confirmation; a
      confirmation without a designated user identity is refused; after a planted change of the claim the current status
      is "not confirmed" and the old record remains with its links; the example transcript's header carries the label and
      no record of it sits in the delivered store
    validated_by: >-
      an outside reader cannot mistake the example for evidence of a user's intent
  - id: S0/WP24-R18
    text: >-
      The linked three-worlds demonstrator is a self-contained local HTML file generated from the records, with no network
      fetch. Conceptual-embodied: a signed number line, the area of 9 shared by -3 and +3, and the V-shaped result graph
      beside the identity diagonal. Proceptual-symbolic: the live relation, the exact sample table, the conditional
      definition of absolute value and the gap expression (0 for x ≥ 0 and -2x for x < 0). Axiomatic-formal: the imported
      theorem, explicit domain and hypotheses, the proof reference, the check reports with their routes, the five
      statuses, then the corrected theorem. Selecting a sample in one world selects it in the others; selecting an
      assumption highlights the population it excludes. User-facing words follow the glassbox core and the active module's
      vocabulary, and every other namespace's word is qualified (Lean's `theorem`, SymPy's `Abs`)
    traces_to: [R-9, R-15, R-16, MG8]
    verified_by: >-
      `run.sh views` generates `views/index.html`; `pytest spikes/demo-sign-loss/tests/test_views.py` parses it and asserts
      no `http://` or `https://` resource, that every sample id appears once in each world's markup, that each selection
      handler's target ids exist, and that a vocabulary check over the visible text finds no unqualified builder-namespace
      word from a fixed list; a browser-driven check of one selection (by the headless tool already in the test image, or
      a DOM script if none is present, with no download) selects x = -3 in one world and finds it selected in the other two
    validated_by: >-
      a reviewer, using the page with only the log open, travels from the surprise to the exact calculation, the theorem,
      the evidence, the reflection and reconstruction, and back to the assumption-aware explanation
  - id: S0/WP24-R19
    text: >-
      The nine injected-defect tests of recipe §9 run in one runner, each with its expected observation and the observed
      result recorded. (1) `Abs(x)` replaced by `x`: the operator test and the -3 refutation reject the mapping. (2) A
      nonnegative assumption assigned at ingestion: the domain-preservation test fails and the user is told the initial
      domain was altered. (3) SymPy eagerly simplifying the relation: the structure test detects the lost left and right
      expressions. (4) `x ≥ 0` dropped from the corrected claim: unrestricted cancellation is refuted and no proved
      status is emitted. (5) An unsupported Python AST construct: explicit unsupported, no guessed Lean. (6) A sampled
      statement plotted while citing another theorem version: provenance validation fails. (7) An export whose dependency
      set omits a named declaration: the audit cannot be reported as covering it. (8) A checker that crashes or times out:
      no result with its cause. (9) The claim changed after confirmation: the old confirmation stays historical and the
      current intent status is unconfirmed. A defect test that passes with its defect removed and fails with it injected
      is the standard: each test is shown red against the injected defect and green without it
    traces_to: [R-1, R-4, R-7, R-34, MG3]
    verified_by: >-
      `run.sh failures` exits 0 and prints nine rows, each with the defect, the expected observation, the observed result
      and `caught`; a tenth planted case (a defect that is not injected) shows `not triggered`, and a runner built to
      ignore one defect exits non-zero
    validated_by: >-
      the trust-reviewer's own added defect (a tenth, chosen by the reviewer) is caught, or the gap is a finding
  - id: S0/WP24-R20
    text: >-
      The work stays inside its zone and the rules of the repository: all files under `spikes/demo-sign-loss/`, a local
      pyproject.toml (with its lock recorded under the same directory), no file in `src/`, no `git` change outside the
      directory, no new download, no network during a Lean run, no secrets or private paths or personal names in any file,
      and no AI attribution in commits or documents. Lean and container runs are one Lean-heavy process at a time
    traces_to: [R-22, R-21, MG7]
    verified_by: >-
      `git diff --name-only <start-commit>..HEAD` lists only paths under `spikes/demo-sign-loss/`; `run.sh hygiene`
      exits 0 (no `src/` path, no container left running, every container, image or volume the package created named
      `glassbox-` and removed after its run, the mathlib volume excepted and listed in the log)
    validated_by: >-
      the PM's and the reviewer's diff agree, and the register-auditor's check of the branch finds nothing outside the zone
  - id: S0/WP24-R21
    text: >-
      LOG.md answers the question: can glassbox's loop (Ask, Ingest, Analysis, Reflection, Experiment, Interpretation,
      Confirm) carry a user from the -3 surprise to a confirmed or refused meaning for `Real.sqrt_sq_eq_abs`, with every
      displayed success backed by its own evidence? It records what was run (commands, exit codes, hashes), what was seen,
      each failed or could-not-run outcome, and what the product's reflection, reconstruction check and status separation
      must do as a result. DELIVERY.md lists the deliverables, the exact observations, the generated Lean, the checks and
      the failure-test results. The results are labelled desk and builder evidence: they are never counted toward the
      thresholds of R-30 or the user tests
    traces_to: [R-30, R-34, MG2, MG3, MG8]
    verified_by: >-
      every command in LOG.md reruns (`run.sh all`) and gives what the log records (T1 verification); a reviewer checks
      each claim in the log's findings against a file path and a hash
    validated_by: >-
      the ACE, reading LOG.md alone, can decide what the product trust-model work opened by P2 takes from it and what the
      chief engineer's demonstrator pipeline takes from it
blast_zone: ["spikes/demo-sign-loss/**"]
factoring:
  boundaries: [B1, B2, B3, B4, B5, B6, B7, B9, B10, B13]
  capabilities_touched:
    - {capability: "the walking skeleton (throwaway under the spike rules) and the measured decisions it informs", owner: S0}
    - {capability: "the reflection engine (throwaway version only; findings handed to S5)", owner: S5}
    - {capability: "the audit of floor items and the export route (wrapped tools only; findings handed to S2)", owner: S2}
    - {capability: "experimentation (throwaway version only; findings handed to S6)", owner: S6}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests: []
team:
  - {role: researcher, units: 2, points: 3}
  - {role: lean-engineer, units: 4, points: 10}
  - {role: python-developer, units: 5, points: 13}
  - {role: test-engineer, units: 1, points: 3}
  - {role: reviewer, units: 10}
  - {role: trust-reviewer, units: 4}
depends_on: ["PR #2 CI fix takes priority on the shared machine", "spikes/walking-skeleton/ (read only, as prior art)"]
---

# S0/WP24 (DEMO-1): where did the sign go?

## Purpose

**The question.** Can glassbox's loop (Ask, Ingest, Analysis, Reflection, Experiment, Interpretation, Confirm) carry a user
from the -3 surprise to a confirmed or refused meaning for Mathlib's `Real.sqrt_sq_eq_abs`, `∀ x : ℝ, Real.sqrt (x ^ 2) = |x|`,
with every displayed success backed by its own evidence?

**The call it informs.** What the product's reflection, reconstruction check and status separation must do. This is input to
the product trust-model work opened by the ACE's call P2 (register line 162: a claim file is code, so the guarantee cannot rest
on the claim's own process). It also serves the chief engineer's demonstrator pipeline. The package decides nothing for the
product: it shows what a faithful loop needs, in one fixture, and where it breaks.

**Type and shape.** T1 spike, delivered as a demonstrator under `spikes/demo-sign-loss/` with its `LOG.md`. The chief
engineer's recipe (`glassbox-tall-demo-recipe-sign-loss.md`, §1 to §9 and its Definition of done) is the whole of the goal list.
The prototype bundle is evidence of an isolated extension of spike 2, not a finished flow: every check is rerun here and no
result is inherited from it.

**Time box *(default)*.** Three working sessions, about 24 agent-hours in all (the estimate is 29 points at about one hour a
point, less the reviews' overlap), with the machine shared and the PR #2 CI fix taking priority: a session yields the machine
when that work needs it. At most one Lean-heavy process at a time. Any unit that fails its review twice for the same reason
stops the package and goes to the ACE. This exceeds `time_boxes.spike_hours` (8) and the 21-point cap: see open decision 2.

## Trust

This section is the package's own statement of what "checked" means. It is binding on every view and record.

| Route | What it is | What it can show | What it cannot show |
|---|---|---|---|
| (a) | `lake env lean` on our own file in the image | our file elaborates and the kernel accepted it in that process | anything against a file that is itself code (P2) |
| (b) | independent kernel replay of an export: `leanchecker --from-export` (default and paranoid) and `lean4lean` | the exported declarations, with dependencies, type-check under separate kernels, and what axioms they use | the whole library, the reflector, the compiler, SymPy, the plots or the user's intent; a modified artefact (it is re-exported) |
| (c) | optional `lake comparator` trial, the Mathlib theorem as trusted statement | whether our solution proves the trusted statement under Lean's own checking tool | a product claim: evidence only; it may fail to start without `bwrap` |

Known P2 holes, each labelled where it applies: (1) a claim file is code: `elab` and `run_cmd` can write a forged output and
exit 0, so route (a) on its own is evidence about honest files only; (2) the reflector (`lean/Reflect.lean` here) is itself
elaborator code run in-process, so the reflection is a computed view from a trusted environment, not a checked result; (3) a text
scan is never the guarantee; (4) imported Lean runs at import (R-20): trusted here by the pin, the network being off and a
read-only volume. The unrestricted cancellation claim is never labelled proved. A checker that crashes or times out is "no
result" with its cause, never proved, false or refused.

## Coverage of the recipe

| Recipe | Goal | Requirements |
|---|---|---|
| §1 open with a surprising action | G1 | R5 |
| §2 three worlds | G2 | R18 |
| §3 import and inspect | G3 | R2, R3, R4 |
| §4 reflect | G4 | R6, R7, R8 |
| §5 exact exploration | G5 | R9, R10 |
| §6 reconstruct and check | G6 | R11, R12 |
| §7 intent loop | G7 | R16, R17 |
| §8 statuses and prior evidence | G7 | R13, R14, R15 |
| §9 failure tests | G8 | R19 |
| Definition of done, deliverables | G8 | R1, R20, R21 |

## Units

Indicative; the PM plans them, each at most 8 points, test first, in disjoint files, each with a fresh reviewer. The failure
tests are written first where they belong to an earlier unit and gathered by U8. Files in parentheses are the unit's own.

| Unit | Role | Pts | What | Files |
|---|---|---|---|---|
| U0 | researcher | 2 | confirm the environment (R1), that an export tool, `lake comparator` and `bwrap` are or are not present (no download), the P2 holes text and the route table; open LOG.md | `LOG.md` (start), `audit/env.json` |
| U1 | lean-engineer | 2 | Lean project reusing the volume's Mathlib; `magnitude`, `negative_counterexample`, `cancellation`; the captures; the expected-failure test for unrestricted cancellation (R2, R3) | `lean/`, `run.sh` targets `lean`, `lean-negative` |
| U2 | lean-engineer 3 + python-developer 2; trust-reviewer | 5 | reflection record from the elaborated declaration, explicit `unsupported`, the loader with its guards, the semantics notes (R6, R7, R8) | `lean/Reflect.lean`, `reflect/`, `pyproject.toml` |
| U3 | python-developer 3 + lean-engineer 2; trust-reviewer | 5 | restricted compiler, generated statement, Lean equivalence against the imported type, operator check, broken-mapping refutation, unsupported nodes (R11, R12) | `reconstruct/`, `lean/Roundtrip.lean` (generated) |
| U4 | python-developer | 2 | the 33 exact rows with provenance, the curve and the histogram with coverage labels (R9, R10) | `explore/` |
| U5 | python-developer; trust-reviewer | 3 | five statuses, intent choices, confirmation store, labelled example transcript (R15, R16, R17) | `intent/`, `transcript/` |
| U6 | python-developer | 3 | linked three-worlds HTML from the records (R5, R18) | `views/` |
| U7 | lean-engineer; trust-reviewer | 3 | export, three replays, membership, axiom inventory, freshness check, comparator trial (R13, R14) | `audit/` |
| U8 | test-engineer | 3 | the nine failure tests in one runner, delivery notes (R19, R20) | `tests/`, `run.sh` (runner targets), `DELIVERY.md` |
| U9 | researcher | 1 | LOG.md's answer and findings for the call (R21) | `LOG.md` |

Order *(default)*: U0, U1, then U2, U3 and U7 in turn (each Lean-heavy; U7 needs U3's generated file), with U4, U5 and U6
between them as the machine allows (Python only), then U8 and U9. Total 29 points.

## Team

T1 template (`org/work-package-types.yaml`): researcher, reviewer, and one developer from a list.

- **researcher**, 2 units, 3 points (U0, U9). *Trimmed from the template's full research role:* the recipe and the bundle already
  give the research. The role keeps the environment check, the trust statement, and the log's answer to the question.
- **reviewer**, every unit, a fresh one each time, never the builder.
- **Developers, three where the template gives one.** *Reason:* the work crosses Lean and Python, and a test author separate
  from the builders catches what the builders' tests do not. lean-engineer (U1, U2, U3, U7), python-developer (U2 to U6),
  test-engineer (U8).
- **trust-reviewer**, additionally, on U2, U3, U5 and U7, and at acceptance: the reflection, the reconstruction, the intent
  store and the export audit are trust-boundary matters (B1 to B5, B6, B9, B13). Reviews are not pointed.

## Definition of good

- Every item of recipe §1 to §9 runs, and the Definition of done holds: a user travels from the -3 example to the exact
  calculation, the imported theorem, its proof and audit evidence, the reflection and reconstruction, then back to an
  assumption-aware explanation; confirms magnitude or conditional cancellation, or refuses both.
- Every displayed success has its own evidence and names its route; no experiment, proof or assistant explanation stands in for
  another authority; every failure and every could-not-run is recorded as such.
- The imported side of the equivalence comes from the declaration, and the reflector's, the compiler's and the views' limits are
  stated where they show.
- LOG.md makes the call's input usable without the code.

## Definition of good enough

The recipe's Definition of done with its deliverables (goals G1 to G8), every check rerun inside this package, with:

1. R1 to R21 verified, with the runs' outputs pasted in LOG.md, and the reviewer's rerun agreeing;
2. all nine recipe §9 defects red when injected and green without;
3. all five statuses shown separately, with user intent confirmed "pending" unless a designated user actually confirmed;
4. route (b) run on the fixture and its outcome recorded, or, if no export tool is in the image, open decision 3 answered;
5. route (c) tried once and its outcome recorded, whatever it is;
6. no file outside `spikes/demo-sign-loss/`, no large binary committed.

## Definition of done

Good enough is met, no open item remains, and the ACE has accepted it by the record above (LOG.md and DELIVERY.md under
`spikes/demo-sign-loss/`, and the ACE's register line). There is no merge: the branch stays until the freeze lifts and the chief
engineer decides.

## Agent's defaults

- *(default)* The package id is `S0/WP24` for the schema's sake; the real id is the register's. Layout: `lean/`, `reflect/`,
  `reconstruct/`, `explore/`, `intent/`, `views/`, `audit/`, `transcript/`, `tests/`, `run.sh`, `LOG.md`, `DELIVERY.md`.
- *(default)* One runner, `run.sh <target>`, with targets `env`, `lean`, `lean-negative`, `reflect`, `roundtrip`, `audit`,
  `comparator`, `views`, `failures`, `hygiene`, `all`. Lean targets run in the container with the network off and the volume
  read-only; Python targets run through `UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss`.
- *(default)* Pins as the recipe: SymPy 1.14.0 and Matplotlib 3.11.2 were the prototype's; they are used only if already in the
  local lock or obtainable without a new download; otherwise the current lock's versions are used and recorded (the uv cache
  needs no new network use).
- *(default)* The x ≥ 0 corrected claim is named `cancellation` and is its own claim with its own reflection version; the
  original stays, with its history.
- *(default)* The equivalence's imported side is stated by `Real.sqrt_sq_eq_abs`'s type through `type_of%` (or an `example`
  that unifies with the constant); if that cannot be done, the unit records why and uses a check that resolves the imported
  side to the constant by name.
- *(default)* The membership check compares the declaration names in the export to the named list; the statement check compares the
  exported type of each named declaration with the type in the same export of the declaration it restates.
- *(default)* Comparator trial: one try, at most 30 minutes, run after the audit; a missing `bwrap` is recorded, not worked
  around.
- *(default)* User intent confirmed stays pending at delivery. The example transcript is marked as an example in its name and
  on its first line.
- *(default)* Records and the log live under `spikes/demo-sign-loss/`, not `ops/records/`, by the PM's decision and the freeze;
  the PM keeps `WORKLOG.md` there and the ACE logs the register lines.
- *(default)* Figures are PNG or SVG made with Matplotlib from floats converted at the last step; each carries a sidecar file
  holding its provenance. The HTML embeds its data and uses no external file.
- *(default)* Findings that need another owner (S2's export route, S5's reflection, S6's experimentation) are listed in LOG.md for
  the ACE to hand over; this package files nothing in another subsystem.

## Open decisions

1. **Five statuses or four.** The recipe §8 has five rows (formal statement and proof checked; export audit; reflection round
   trip checked; simulation agreement; user intent confirmed). The ACE's brief said "four separate evidence statuses". This
   scope keeps all five separate *(default)*. The ACE decides whether the product's model has five, or merges two (for
   example, formal check with export audit).
2. **Size and time box.** The estimate is 29 points and about 24 agent-hours, above `scope_caps.work_package_max_points` (21) and
   `time_boxes.spike_hours` (8). Options: (a) one package with a waiver, because the units share one fixture and its runner
   *(default)*; (b) two packages, the Lean trust spine (U0, U1, U2, U3, U7: 17 points) first and the interaction layer and
   delivery (U4, U5, U6, U8, U9: 12 points) after it, with LOG.md continued in the second.
3. **Export tool.** If the image has no Lean export tool, route (b) cannot run and nothing is downloaded. The chief engineer's
   typed yes is needed for a download; otherwise route (b) is reported as "could not run" and the demonstrator shows the
   prototype's hashes only as a cited, not inherited, item. The first check is in U0. Whether the prototype's export came from
   a tool in the image or from one built elsewhere is not known to the scope writer.
4. **Package id.** `S0/WP24` is provisional; the register's id replaces it. (WP22's text offers `S0/WP23` for another
   package.) The ACE confirms or assigns it.
5. **A real confirmation.** No human is designated in this package. If the ACE wants the demonstrator's user intent confirmed for
   the record, a designated user (the chief engineer or his designee) must make that choice on the finished view; until then the
   status is "pending" and the package is still good enough.
