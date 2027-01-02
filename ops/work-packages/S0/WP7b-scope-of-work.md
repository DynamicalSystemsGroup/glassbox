---
id: S0/WP7b
title: the client rendering check and Loogle's memory (spike)
type: T1
subsystem: S0
status: draft
approval: the ACE (S0's own work package, org/gates.yaml work-package-approval, own_work; a T1 spike that feeds LD2's residual check, the trade studies and two contracts), with the trust reviewer (the whole scope, it touches B3, B4, B5, B7, B10, B11) and the architecture reviewer (it feeds the client-matrix and Loogle contracts) attending; in the register
acceptance: the ACE, in ops/records/S0/WP7b.yaml and the register, with the trust reviewer and the architecture reviewer
goals:
  - id: S0/WP7b-G1
    text: >-
      each client in the client matrix that the organisation can run without a paid account it does not hold is checked,
      against the walking skeleton's tools, for how it renders glassbox's structured content and its tool surface: the
      size of the surface it accepts, whether it shows or flattens structured content, whether it shows or hides a tool's
      `structuredContent`, and whether a reply is altered before a user reads it, each with a transcript; what LD2's
      residual check must therefore say is written down
  - id: S0/WP7b-G2
    text: >-
      every client the organisation cannot run is a human task (`org/PROTOCOL.md` §17), drafted here with its fallback
      and posted by the ACE, and never blocks acceptance; its row is provisional and rests on the client's published
      documentation and on the clients that did run
  - id: S0/WP7b-G3
    text: >-
      Loogle's memory is measured against the 8 GB bound (R-14): Loogle built and indexed on the pinned toolchain and
      Mathlib, from the skeleton's image and cache, in containers limited to 8 GB and then 16 GB, with the peak memory
      of the index build and of a query session, the time, and the options if it does not fit, with figures, for the trade
      studies and for the Loogle contract of S0/WPn+1b
  - id: S0/WP7b-G4
    text: >-
      both spikes are throwaway and gated: code under `spikes/`, never promoted, every run time-bounded and cleaned up, no
      fetch that the ACE has not approved, and nothing in a product document that names a model vendor
non_goals:
  - "any kept code (R-22); S10 owns the client matrix run from phase 3 and its test-only bridge, S2 owns the Loogle driver adapter, and this package hands them findings, not code"
  - "a test-only bridge to the local container for a client that reaches only remote servers, in any form: it is an outward act that needs the chief engineer's yes (R-36), it is S10's, and the client that needs it is a human task here"
  - "a client setup guide or the documentation site (S9's); a client that is not in the matrix; a benchmark of any client's speed or a comparison of models' answers (TC-2's, S3's)"
  - "the decisions: the Loogle driver, the index's home (built in the image or at first use), LeanExplore behind the same interface, and the library-search trade study belong to S2 and to the trade studies (S0/WP11..n); this package measures and lists options with figures"
  - "building Mathlib, on the host or anywhere, and building or patching any Lean tool: Loogle is built as shipped on the pinned toolchain (B7), its own CLI run as it is; only Loogle's own small sources compile, never Mathlib (R-14)"
  - "the walking skeleton's own steps, results and files (S0/WP7's): this package reads them by path and changes none"
  - "changing `ops/limits.yaml`, the host's container runtime settings or any repository setting; a need to do so is an open decision"
  - "acceptance of any contract or row: the findings here are inputs to S0/WPn+1b and to LD2's residual check, never acceptance evidence of a trust property (R5 of S0/WP7)"
deliverables:
  - {id: S0/WP7b-D1, path: spikes/client-matrix/, serves: [S0/WP7b-G1, S0/WP7b-G4]}
  - {id: S0/WP7b-D2, path: spikes/client-matrix/LOG.md, serves: [S0/WP7b-G1, S0/WP7b-G2, S0/WP7b-G4]}
  - {id: S0/WP7b-D3, path: docs/design/client-matrix-findings.md, serves: [S0/WP7b-G1, S0/WP7b-G2]}
  - {id: S0/WP7b-D4, path: spikes/client-matrix/human-tasks/, serves: [S0/WP7b-G2]}
  - {id: S0/WP7b-D5, path: spikes/loogle-memory/, serves: [S0/WP7b-G3, S0/WP7b-G4]}
  - {id: S0/WP7b-D6, path: spikes/loogle-memory/LOG.md, serves: [S0/WP7b-G3, S0/WP7b-G4]}
  - {id: S0/WP7b-D7, path: docs/design/loogle-memory-findings.md, serves: [S0/WP7b-G3]}
requirements:
  - id: S0/WP7b-R1
    text: >-
      The check runs against the skeleton's own tool surface and against a synthetic one. *Real:* the skeleton's server
      (S0/WP7's, run from its image over stdio, standard MCP only) is registered with each client and its tools called;
      what its replies carry (the status, the floor items, `no_result`, the reflection with its id and hash, and the
      unconfirmed field of R-42) is the content under test. *Replay* recordings come only from a skeleton that S0/WP7 has
      accepted with its statement-binding fix; the findings say nothing about whether a status is true (S0/WP7's and S5's).
      *Replay:* a stub server of the spike's own (hand-written
      JSON-RPC over stdio, no SDK and no new dependency) serves the skeleton's tool list and replays recorded skeleton replies
      in which every field and every line of the reflection carries a unique marker, so that what survives a client can be
      counted exactly; the stub also serves synthetic surfaces of 5, 20, 50 and 100 tools (*default*) with descriptions of
      about 200, 1,000 and 4,000 characters (*default*), each tool's reply carrying `structuredContent` and a text form. The
      stub speaks only the MCP revision pinned with the toolchain and no client- or vendor-specific extension (R-36)
    traces_to: [R-36, R-42, MG3, MG5]
    verified_by: >-
      `spikes/client-matrix/run.sh surface` exits 0: the stub's `tools/list` and `tools/call` replies validate against the
      pinned MCP revision's schemas, the replayed reply bytes equal the recorded skeleton reply bytes apart from the
      markers (a hash of the unmarked fields), the markers are unique, and a run of the real skeleton server under the same
      request gives the same fields. Planted inputs each make it exit non-zero with a named message: a stub reply with a
      non-standard field, a duplicated marker, and a replayed reply whose unconfirmed field was removed
    validated_by: >-
      a reviewer can say, for any marker found or missing in a client's transcript, which field of the skeleton's reply it was
      and that the stub, not the client, wrote it
  - id: S0/WP7b-R2
    text: >-
      Each client the organisation can run is checked, with a transcript, for four things against R1's surfaces: (a) how many
      tools and how long a description it accepts (the synthetic surfaces; the largest that registers, the largest that a model
      is shown, and what is dropped or truncated, by count of names and characters); a client that never calls the tool
      has the outcome `not called` in every cell of its run, never `intact`; (b) whether structured content (a table,
      an id, the reflection) reaches the model and the client's own output intact, flattened to text or altered, by the
      markers that survive in each channel; (c) whether `structuredContent` is shown or hidden when the reply also carries
      text; (d) whether the reply is altered before a user reads it: the tool result as received is compared with what the
      client prints for the user and with what the assistant says when asked to show the reflection to the user, each by
      marker and by hash. The clients are those of the matrix (R-36): *C1* Claude, through its command-line client, which the
      organisation runs today on its own plan and which is registered by a config file in a scratch directory with no project
      settings read; *C2* ChatGPT, *C3* Codex, *C4* a third-party model in an open harness. **C1 is the one client that runs without a
      new account or fetch.** C2 and C3 need an account the organisation does not hold; C4 needs a harness and a model that are
      fetches (table below, *needs approval*). A client whose surface the organisation can run only by its graphical
      application or only from a remote service is likewise outside what runs here. Each run is bounded (R8), at most 6 model
      turns and 3 repeats per cell *(default)* because a model's own behaviour varies; a cell that differs between repeats
      is reported as such, never averaged
    traces_to: [R-36, R-42, MG3, MG5]
    verified_by: >-
      `spikes/client-matrix/run.sh client C1` exits 0 and writes `results/C1.json` (per cell: the count of markers that
      survive in the model's tool result, in the client's own output channel and in the assistant's message to the user, the
      largest surface accepted and shown, the hash comparison, the repeat count and the client's version string); `run.sh
      compare` exits 0 and writes the table that the findings copy, each cell a measured value or `not measured` with its
      reason; a missing cell makes it exit non-zero (shown by a planted results file with one cell removed), and a planted
      transcript in which a client drops one marker and another in which it rewords the reflection each give the named cell
      the outcome `altered`, not `intact`; a planted transcript with no tool call gives `not called`; a planted run whose reply
      the harness altered before the client saw it makes it exit non-zero (a run that reached the model provider with the
      server's reply altered by the harness is never a client's result)
    validated_by: >-
      S0/WPn+1b's author of the client-matrix contract can fill the contract's table (client, version, transport, the rendering
      row checked) from the findings, and the author of LD2's residual check can say which reply fields a client is
      known to keep, alter or hide. The trust reviewer's reading of R4's text is the gate for whether a sentence claims more than
      its transcript shows; no script catches that
  - id: S0/WP7b-R3
    text: >-
      Every client that cannot be run is a human task and is never blocking. The researcher drafts, for each of C2, C3 and C4
      (its fetch is declined, register line 194) and for the rendering as a person sees it in C1's graphical application, the text
      `org/PROTOCOL.md` §17 asks for (what to do and why, skills, effort, when the result is most useful, what it would
      change, the fallback), in plain factual words with nothing private and no model vendor named in the file (the client is
      named only by its matrix key); the files are drafted and left for the ACE to post and never block; each also states the steps to run (register the stub and the skeleton server, ask the
      client the fixed prompts of R2, save the client's transcript and version) so that a holder who has the account needs no
      other document. The ACE posts the issues (`org/PROTOCOL.md` §17: after the chief engineer's yes for the first), records
      them in `ops/logs/human-tasks.jsonl`, and holds them; the holders are whoever takes each, the chief engineer or a
      volunteer with the account, and the researcher is not one. **The fallback** for every such client is the client's
      published documentation (cited by address and date, read only) and the result of the clients that ran; its row in the
      findings reads `provisional` and carries the task's id once posted, and folds in when a result arrives, confirming it or
      reopening the work through change control (`org/PROTOCOL.md` §9). Nothing in this package, its acceptance or S0/WP7's
      LD2 row waits for a human task
    traces_to: [R-36, MG5]
    verified_by: >-
      `spikes/client-matrix/run.sh human-tasks-check` exits 0: each file under `spikes/client-matrix/human-tasks/` has every
      field of the schema `org/schemas/human-task.schema.yaml` that the researcher can fill (the id and issue number are the
      ACE's, left empty) and a non-empty fallback, and the findings table marks every client with no transcript `provisional`.
      Planted files each fail with a named message: a task without a fallback, one that names a vendor, one that asks a
      holder to open a bridge without the chief engineer's yes, and a findings row for an un-run client that reads `intact`
    validated_by: >-
      the ACE can post each file as it stands, and can accept the package with every task open: the findings state what is
      measured, what is provisional and why, and no reader takes a provisional row as a measurement
  - id: S0/WP7b-R4
    text: >-
      What LD2's residual check must say is written from the measurements. `docs/design/client-matrix-findings.md` states,
      for the presentation rows of LD2 (`docs/design/logical-decisions.md`: presentation of the reflection unaltered, relay
      through an assistant), for each of C1 to C4 whether a client keeps, alters or hides each reply field, and what the
      residual check therefore is in words a person can act on; what the findings cannot show (a graphical rendering, a model
      that varies between runs, a client version other than the one run) is listed `not measured`. It names no model vendor:
      clients are C1 to C4, and the key that maps them to names is in this scope only (`S0/WP7b` *Agent's defaults*). The
      findings carry an **F-table**, one row per finding (`FT1`, `FT2`, and so on: the finding, its status `measured`,
      `provisional` or `not measured`, and the log entry or human task file it cites). The residual-check wording is *proposed
      text*, adopted into LD2 only by S0's own decision, never by this package. Its first lines are a header naming its status:
      `status: draft` while the package is in execution, and the line `accepted by S0/WP7b` only when the ACE has accepted the
      package (the PM writes it in the acceptance commit); that line certifies the package, never a trust property. **The LD2
      view-integrity row** stays `not exercised` in S0/WP7's rows until this package is accepted and, on a matrix with one
      measured client, is not read as holding on that acceptance alone (register line 194); this package owns the row in its own
      file `spikes/client-matrix/results/ld2-row.yaml`, edits none of S0/WP7's, and S0/WP7's rows read that file's status, not the
      header
    traces_to: [R-36, R-42, R-26, MG3, MG5]
    verified_by: >-
      `spikes/client-matrix/run.sh findings-cite` exits 0: every row of the F-table and every cell of the findings cites a log
      entry that exists in `spikes/client-matrix/LOG.md` or a human task file, the header line is present and reads `status:
      draft` or `accepted by S0/WP7b`, and a search for the names in `spikes/client-matrix/vendor-names.txt` (the vendor-name
      list's file) and for the names in the key finds none in the findings; planted files each fail: a cell citing no entry,
      a vendor name, and a header reading `accepted by S0/WP7b` in a draft
    validated_by: >-
      the trust reviewer reads the residual-check text against the transcripts, answers in the review whether any sentence
      claims more than a transcript shows (the gate for this; `findings-cite` cannot catch it), and the ACE can quote the text
      in LD2's record as it stands
  - id: S0/WP7b-R5
    text: >-
      Loogle is built and indexed on the pinned toolchain and Mathlib from the skeleton's image and its named cache volume,
      never by compiling Mathlib. The image is S0/WP7's (`glassbox-skeleton`, pinned by digest) and is not changed: Loogle's
      source is placed in a scratch volume of the spike's own at a commit hash (never a branch or tag) that the log names and the
      findings record as the pin, and built there by `lake` against the cached Mathlib objects; only Loogle's own few modules compile. The step
      confirms the name of Loogle's index and query options against the pinned revision before it uses them and logs them.
      **Fetches that this needs are listed in the fetch table below, each marked *needs approval*; none is assumed**, and a
      build that would fetch or compile a second Mathlib stops the unit and is reported (`org/PROTOCOL.md` §11)
    traces_to: [R-14, R-37, MG1, MG7]
    verified_by: >-
      `spikes/loogle-memory/run.sh env-check` exits 0: the image is referenced by digest and is the skeleton's, no file runs
      `lake build Mathlib` or clones Mathlib, every created container, volume and image name starts `glassbox-`, the Loogle
      revision and the toolchain and Mathlib revisions are recorded, and after the build the log shows no Mathlib module
      compiled (the build output lists only Loogle's own modules). Planted inputs each make it exit non-zero with a named
      message: a tag-only image reference, a Loogle reference that is a branch or tag and not a commit hash, a `lake build Mathlib` line, a Loogle manifest requiring another Mathlib revision,
      and a build log that lists a Mathlib module as compiled
    validated_by: >-
      a reviewer on a machine that has the skeleton's image and cache reaches a built Loogle from the log's commands without
      compiling Mathlib, and S2's author can name the pin the Loogle contract will carry
  - id: S0/WP7b-R6
    text: >-
      Loogle's memory is measured in two containers, one limited to 8 GB and one to 16 GB, each with swap equal to the memory
      limit so that none is used (R-14's no-swap bound), one container at a time. For each, the index build and then a query
      session against that index (a fixed list of 20 queries *(default)*: by type shape, by name and by text, through Loogle's
      own JSON and interactive mode) record: the wall time; the peak resident memory and the peak proportional memory over
      every process in the container, sampled each second from the container's own `/proc` and reported with the container's
      own peak counter; whether it finished, was killed for memory (the exit status and the kernel's record) or hit the time
      bound; and for the query session the steady resident memory once the index is loaded. An outcome is `fits`,
      `killed for memory` (the peak reached is recorded) or `timed out`; none of the three is a failure of the package, and
      `killed for memory` at 8 GB is the expected answer if the inventory's figure (about 13 GiB for a local index,
      `docs/tools-inventory.md`) holds. Each cell is run once cold and, if it finished, once warm *(default)*; figures are one
      host's, not a benchmark, and the log says so. **If the runtime reports less than a cell's limit when the cell starts, the cell is `not run` with the runtime's
      reported memory, never estimated from another cell**
    traces_to: [R-14, R-37, MG1]
    verified_by: >-
      `spikes/loogle-memory/run.sh measure 8g` and `run.sh measure 16g` each exit 0 and write `results/measure-<limit>.json`
      (the limit and swap as read back from the container, the outcome, the peaks, the times, the sample count); a run whose
      container limit read back is not the one asked for, or whose swap is not equal to it, exits non-zero (shown by planted
      results files); a planted Loogle stand-in that allocates past 8 GB reads `killed for memory`, one that allocates 1 GB and
      exits reads `fits`, and one that sleeps past the time bound reads `timed out`, so the classifier is shown able to
      see all three; the 16 GB cell runs (the container runtime now holds 6 CPUs and 20 GiB); rerun, each finished figure is within 25% warm and 50% cold of the log's *(default)* (a rerun outside
      the tolerance is a finding, not a failure)
    validated_by: >-
      the ACE and the library-search trade study's author can read, from the results alone, whether a local Loogle index fits
      the 8 GB bound and what it needs if not, and the findings state each figure with its log entry and say that it is one
      host's measurement
  - id: S0/WP7b-R7
    text: >-
      The options if the index does not fit are stated with figures, so the trade studies do not guess: (a) a prebuilt index
      shipped with the image (the index file's size on disk, its load's peak memory in a query session, and the build that
      produces it run where the memory is, which is the build's time and the image's size to add); (b) a narrower import set
      (the smallest set of Mathlib modules by which the worked example's searches still return their answers: the peaks of the
      build and the session for it, and the queries that lose their answers, by the same fixed list); (c) the hosted service,
      read only from the documented rate limit (3 requests per 30 seconds in `docs/tools-inventory.md`), **no request is sent
      to it** (fetch table); (d) any Loogle mode of its own that lowers the peak, found in its CLI and run as shipped. Each option
      is a row with its figures or `not measured` and why; the findings recommend none (the trade study decides) and say which
      option each S0/WPn+1b contract clause would depend on
    traces_to: [R-14, R-37, MG1]
    verified_by: >-
      `spikes/loogle-memory/run.sh options` exits 0 and writes `results/options.json` with a row for each of (a) to (d) and
      the fields named; a row with neither a figure nor a reason makes it exit non-zero (planted); `run.sh findings-cite` exits 0:
      every figure in `docs/design/loogle-memory-findings.md` cites an existing entry of `spikes/loogle-memory/LOG.md`, and
      exits non-zero on a planted finding that cites none or that recommends an option
    validated_by: >-
      the trade study's author (S0/WP11..n) and S0/WPn+1b's author of the Loogle contract each find in the findings the figure
      they need, or its absence stated, without running anything
  - id: S0/WP7b-R8
    text: >-
      Every run of either spike is gated, so load is never hidden. Each run: is wrapped in a time bound *(default)* of 90
      minutes for a Loogle build and index, 20 for a query session and 10 for each client cell; records the process ids it
      starts and the container's name in a run file; installs a trap on exit, interrupt and termination that stops the
      processes it started by their recorded ids and removes only the container it named (no process is stopped by name, no
      container or volume of another project is touched, `org/PROTOCOL.md` §11); runs one container at a time and no other
      Lean-heavy process of this package beside it; before it starts reads (never writes) `ops/limits.yaml` and the running
      containers and does not start a container while the count of running `glassbox-` containers and of Lean-heavy processes
      on the host would exceed `lean_heavy_processes` (4 at the time of writing) or while the host's free memory is below the
      limit asked for plus a margin *(default)* of 4 GB, and then waits (bounded) and reports `not started: load` rather
      than starting. **Ordering constraint:** U10's Loogle runs are sequenced so that they never share a time window with
      S0/WP7c's benchmark and two-sessions runs; the PM sequences them, each step first reads `ops/logs` and the running
      containers for a WP7c run in flight and reports `not started: sequenced` rather than starting, and U10 reuses WP7c's
      `bench/gate.sh` read-only once it exists, or records its own gate glue in the ledger. Writes to `results/`, the run
      files and anything copied from a container use no-follow opens and refuse a non-regular entry. The package adds one unit in flight per spike and the limit of work packages in flight per subsystem is the
      PM's to keep (`ops/limits.yaml`). No Mathlib is built on the host; no Python runs except through `UV_PYTHON_PREFERENCE=only-managed
      uv run`; every container, volume and image the spike creates is named `glassbox-` and removed after the run, the
      cache volume (the skeleton's, read-only here) and the spike's Loogle source volume excepted and listed in the log with why
    traces_to: [R-14, R-22, MG1]
    verified_by: >-
      `run.sh gate-check` in each spike exits 0 over the spike's steps: each has a time bound, records pids, has the trap, names
      its container `glassbox-`, and reads the limits file without writing it. Planted step files each make it exit non-zero
      with a named message: one with no time bound, one with no trap, one that stops a process by name, one with a container
      name without the prefix, one that writes under `ops/`, a symlink planted at `results/`, and a planted WP7c run in flight
      (`not started: sequenced`). The host-unchanged check before and after a run is `git status --porcelain --ignored` (.git
      included), a before-and-after list of `glassbox-` containers, volumes and images by id, and a check that the cache mount
      is `:ro`; never mtime or size, never excluding .git. A planted run that is interrupted (killed by its own timeout
      or by a signal) leaves no container and no process of its own behind, shown by `docker ps` and the run file's pids,
      and a planted count above the Lean-heavy limit gives `not started: load`
    validated_by: >-
      the ACE reading the log finds that no run outlived its bound, none left a container or process, and none ran while the
      host was already at its limits
  - id: S0/WP7b-R9
    text: >-
      Both spikes stay inside their places and are plainly throwaway: each source file begins with a throwaway notice; none is
      imported from or into `src/`, crates or the root workspace; the Python of each is under its own `pyproject.toml` and
      lock in its own folder; nothing else changes but the four paths of the blast zone. No secret, private path or personal
      name is committed, and **no product file names a model vendor**: the client matrix is named by its keys C1 to C4, the
      client's command comes from the environment at run time, and a transcript's committed form has each vendor and product name
      replaced by the client's key by a scrubber that the spike tests (the raw transcript stays in the researcher's scratch area
      and is never committed). Each spike's `LOG.md` is the T1 record: the question, the calls it informs (LD2's residual check,
      the library-search trade study, S0/WPn+1b's client-matrix and Loogle contracts), the time box, and for each experiment the
      exact command and what was seen, including failures and dead ends, and the size of each piece of glue in lines for the
      custom-code ledger (R-21), the stub server's among them
    traces_to: [R-22, R-21, R-16, MG7]
    verified_by: >-
      `run.sh hygiene` in each spike exits 0: `git diff --name-only origin/dev...HEAD` lies inside the blast zone; every source
      file has the notice; nothing under a spike is referenced from outside it (the findings cite only its log); a search for the
      vendor-name list, absolute home paths and the personal names the repository keeps out finds none in committed files; every
      Python command in the logs begins `UV_PYTHON_PREFERENCE=only-managed uv run`; `UV_PYTHON_PREFERENCE=only-managed uv run
      org/tools/records.py check` exits 0; the scrubber turns a planted transcript that names a vendor into one that does not,
      and a committed transcript that still names one makes the step exit non-zero. Planted inputs each fail with a named
      message: a file without the notice, a home path, a vendor name, a personal name and a file outside the blast zone
    validated_by: >-
      the ledger's maintainers read the glue sizes, and nothing here is mistaken for kept code or for a product document that
      names a vendor
blast_zone:
  - spikes/client-matrix/**
  - docs/design/client-matrix-findings.md
  - spikes/loogle-memory/**
  - docs/design/loogle-memory-findings.md
factoring:
  boundaries:
    - B3   # view integrity: R2(d) and R4 measure whether the reflection reaches a user unaltered
    - B4   # V and V: R1 and R2(b) read the unconfirmed field of R-42 as the skeleton computes it, never set or changed
    - B5   # responsible agent: R2(d) measures the reflection reaching the agent unaltered
    - B7   # wrap, never build: R5 and R8 run Loogle as shipped, no Lean tool built, no Mathlib compiled
    - B10  # namespaces: R9's vendor-name scrubber and the keys C1 to C4
    - B11  # orchestration holds no meaning: R1's replay stub routes recorded replies and holds none of its own
  capabilities_touched:
    - {capability: a stub MCP server, throwaway, replay only (S1's capability, never kept; a ledger line, R9), owner: S1}
    - {capability: the client matrix run each phase from 3 on, and the test-only bridge (prototype only, never kept; the bridge is not built), owner: S10}
    - {capability: the Loogle driver adapter and the library search interface (measured only, never kept), owner: S2}
    - {capability: the MCP tool surface (the skeleton's, read and registered with clients, never edited), owner: S1}
    - {capability: the capability map and the logical decisions it checks (LD2's residual check is read, never edited), owner: S0}
  contracts_consumed: []
  contracts_provided: []
  shared_file_requests:
    - "none needed for acceptance: no dependency is added to the root workspace (each spike's manifests are its own under `spikes/`), and no CI job is added (the spikes are run by hand and by the PM at delivery)"
    - "the host's container runtime memory: it now holds 6 CPUs and 20 GiB, so the 16 GB cell runs; this package does not change the setting"
    - "`ops/logs/human-tasks.jsonl` and the issues for the human tasks: the ACE's, after the chief engineer's yes for the first (`org/PROTOCOL.md` §17); the researcher writes the task files only"
    - "S0/WP7's rows file reads `spikes/client-matrix/results/ld2-row.yaml` (R4) for LD2's view-integrity row, which stays `not exercised` until this package is accepted; this package edits nothing of S0/WP7's, and the PM writes the acceptance line"
team:
  - {role: researcher, units: 1, points: 2}
  - {role: lean-engineer, units: 1, points: 2}
  - {role: reviewer}
  - {role: trust-reviewer}
  - {role: architecture-reviewer}
depends_on: [S0/WP7]
---

# S0/WP7b: the client rendering check and Loogle's memory (spike)

## Purpose

Two facts the design needs are known only by reading, and one of them guards a trust property.

**The client rendering check.** LD2 (`docs/design/logical-decisions.md`) says that a client that alters a reflection is
invisible to the server: the id and hash come back intact and the stored copy is the issued one. Its residual check is a
test-time one, the client matrix's rendering check, and the presentation rows read "not measured" until it has run. This
package runs it: for each client in the matrix that the organisation can run, how the client renders glassbox's structured
content and tool surface, measured against the walking skeleton's own tools, with a transcript. What the organisation cannot run
is posted as human tasks with a fallback and never blocks. The result writes what LD2's residual check must say, and gives
S0/WPn+1b's client-matrix contract its table. It serves R-36 (MCP only, a client matrix), R-42 (unconfirmed shown everywhere, as a
reply survives a client) and MG5 (one channel readable by a human).

**Loogle's memory.** The inventory reports that a local Loogle index peaks near 13 GiB (`docs/tools-inventory.md`), and R-14
holds the worked example to an 8 GB machine without swapping. Loogle is a dependency that the mission runs directly (R-37's
search parity); whether it fits, and what to do if it does not, is a fact the library-search trade study and S0/WPn+1b's
Loogle contract need before they choose. This package measures it on the pinned toolchain and Mathlib, in containers limited
to 8 GB and to 16 GB, and lists the options with figures. It chooses none.

It is a T1 spike split from S0/WP7 by the ACE (`S0/WP7`'s scope, *Split*): throwaway (R-22), each spike's log the deliverable.
It informs three calls: **LD2's residual check and S0/WPn+1b's client-matrix contract** (U9), and **the library-search trade
study and S0/WPn+1b's Loogle contract** (U10). S0/WPn+1b depends on this package, so this package never consumes its contracts
(`org/SCOPES.md` §2 rule 3).

**The spike rule that governs everything below.** A throwaway spike's results are findings that inform the design and are never
acceptance evidence that a trust property holds in the product; a contract is accepted on its own tests, fakes and adapter tests.

**Question and calls** *(the T1 content)*. *Question:* how does each client the organisation can run present glassbox's structured
content, and how large a tool surface does it accept; and does a local Loogle index fit the 8 GB bound, and if not at what memory
and with what options? *Calls informed:* LD2's residual check; S0/WPn+1b's client-matrix and Loogle contracts; the library-search
trade study; R-14's bound. *Time box:* `spike_hours` in `ops/limits.yaml` (8 at the time of writing) for each of the two spikes,
U9 and U10, in its own box; over the box stops nothing (`spend`), but a box passed by half is said in the log and raised at the next
stand-up.

## Units (indicative; the PM plans them, each at most 8 points and sized for `unit_target_hours`)

Test first: each unit writes the check for its requirement, shown failing against the missing component, then the component.
Each spike has its own `run.sh` dispatcher and its own `results/` folder, so the two units share no file.

| Unit | Role | Pts | Blast zone | Delivers | Depends on |
|---|---|---|---|---|---|
| U9 | researcher | 2 | `spikes/client-matrix/**`, `docs/design/client-matrix-findings.md` | R1 to R4 and R9 for this spike, R8's gate for its runs: the stub and the surfaces, the run of every client the organisation can run, the comparison, the human task files, the findings and the residual-check text; steps `surface`, `client`, `compare`, `human-tasks-check`, `findings-cite`, `gate-check`, `hygiene`, `all` | S0/WP7 (its server and results) |
| U10 | lean-engineer | 2 | `spikes/loogle-memory/**`, `docs/design/loogle-memory-findings.md` | R5 to R7 and R9 for this spike, R8's gate for its runs: the Loogle build and index from the skeleton's image and cache, the 8 GB and 16 GB measurements, the options with figures, the findings; steps `env-check`, `build`, `measure`, `options`, `findings-cite`, `gate-check`, `hygiene`, `all` | S0/WP7 (its image and cache volume) |

Review layers are lean: one fresh reviewer per unit, and the trust reviewer on a unit that touches B1 to B13 (both do: U9 B3 to B5,
B10 and B11, U10 B7); the architecture reviewer attends approval and acceptance only. Points: 2 + 2 = **4**. The two units can run
in either order, but U10's Loogle runs are sequenced beside S0/WP7c's benchmark (R8); both read S0/WP7's outputs (U9 its server and its
recorded replies, U10 its image and cache volume) and neither edits them. U9 is the riskier: a client's behaviour varies
between runs, and it is bounded by R2's repeats and turns.

## Which clients run, and what is a human task

R-36 names four clients. What the organisation can run without an account it does not hold:

| Key | Client (R-36) | Runs here | Why |
|---|---|---|---|
| C1 | Claude | **yes**, through its command-line client, headless, on the organisation's existing plan | it is the client the organisation already runs; no new account, no new binary. Its graphical application is a different surface and is a human task (below) |
| C2 | ChatGPT | **no**: human task | needs an account the organisation does not hold, and reaches only remote servers, so it also needs the test-only bridge, which is an outward act that needs the chief engineer's yes (R-36) and is S10's |
| C3 | Codex | **no**: human task | needs an account or key the organisation does not hold |
| C4 | a third-party model in an open harness | **only with approval of the fetches**; otherwise human task | a harness and open weights are new software to fetch (below). A local model runtime may be on the host, but the harness that registers an MCP server and the model are not assumed |

**The human tasks, who holds them, and that they never block.** The researcher (U9) drafts one file each under
`spikes/client-matrix/human-tasks/` for C2, C3, C4 (until approved) and for the graphical rendering of C1 (what a person sees on
the screen, which a headless run cannot capture). The ACE posts them as issues labelled `human-task` after the chief engineer's yes
for the first, and records them (`org/PROTOCOL.md` §17); the holder is whoever takes a task (the chief engineer, or a volunteer who has the
account); none is held by an agent. A task untaken after `human_task_stale_days` is raised in his weekly report and he may decline
or supersede it, and the fallback stands. The fallback is the client's published documentation and the result of C1 (and C4 if it
ran); that client's row reads `provisional`. **No gate, work package or milestone waits for a human task; this package is accepted
with every one of them open.** When a result arrives the PM folds it in, confirming the row or reopening it through change control.

## Fetches this scope would need (none assumed)

Any new binary fetch is the chief engineer's to approve, through the ACE: the delivery PM sends the ACE the exact source, version, hash and size first; register line 194 already rules on F1 to F8
below (F1, F2, F6 approved as source or read only; F4, F5 declined; F7, F8 not done).

| Id | What | Used by | Status |
|---|---|---|---|
| F1 | Loogle's source at one pinned revision, from its public repository, placed in the spike's scratch volume | U10, R5 | **needs approval** |
| F2 | any Lake package that Loogle's manifest needs beyond the skeleton's own manifest (its Mathlib revision must be the pinned one; a different one stops the unit) | U10, R5 | **needs approval**, named by the unit once the manifest is read, before the fetch |
| F3 | Mathlib's prebuilt cache for the pinned revision | U10 | the route S0/WP7's R1 already uses and the skeleton's named volume already holds: no new fetch while the volume is the skeleton's and the revision is the pinned one; a re-fetch into the volume for anything else **needs approval** |
| F4 | an open-harness client and an open-weight model for C4 | U9, R2 | **needs approval**, with their sizes named first; without it C4 is a human task |
| F5 | Codex's command-line client for C3 | U9 | **needs approval**, and is useless without an account: C3 stays a human task, and the scope does not ask for it |
| F6 | the client's published documentation pages, for the fallback rows (read only, no software downloaded) | U9, R3 | **needs approval** (read only) |
| F7 | a query to the hosted Loogle service | U10, R7(c) | **not made**: the rate limit is read from the inventory; a live probe would be an outbound call and needs approval |
| F8 | more memory for the container runtime | U10, R6 | none needed: the runtime now holds 6 CPUs and 20 GiB, and the 16 GB cell runs |

## Definition of good

The author of LD2's residual check finds in the findings, for each client the organisation could run, which fields of a skeleton
reply a client kept, altered, flattened or hid, each with a transcript and a marker count, and for each client it could not run a
task ready to post and a provisional row that says so plainly. The author of the client-matrix contract fills the table
(client, version, transport, rendering row) from it. The trade study's author reads, for Loogle, whether the index fits 8 GB and
16 GB, the peak and the time of the build and of a query session, and a row with figures for each way out. Anyone can rerun any
measured cell in one `run.sh` command. No run outlived its bound, left a container, or started under load, and nothing names a
vendor in a product file. The spikes are obviously throwaway.

## Definition of good enough

S0/WP7b-R1 to R9 met on the repository with the clients the organisation can run: C1 measured for every cell of R2 (and C4 if the
ACE approved its fetch); C2, C3 and the rest as human task files, each with its fallback, and their rows `provisional`, **and that is
enough**: acceptance does not wait for a holder. Loogle's 8 GB and 16 GB cells each have an outcome; the options carry figures or a
stated reason. Both units reviewed and merged; both `run.sh all` exit 0; `records.py check` exits 0; the trust reviewer has read the
whole scope's output and the residual-check text. The PM writes `accepted by S0/WP7b` in the findings header only when the ACE has accepted.

## Definition of done

Good enough is met, no open item remains, and the gate holder has accepted it by the record above.

## Risks and how this scope meets them

- **A client's behaviour varies between runs.** R2 repeats each cell and reports a cell that differs; a model's variation is a
  finding, and the rows say "in the runs made".
- **Most of the matrix is provisional.** Only C1 is certain to run. The residual check would then rest on one measured client and
  three documented ones. The findings say so at the top, and whether a row resting on that is enough to read "accepted by S0/WP7b" is
  the ACE's and the reviewers' (R4); this scope does not pretend otherwise. Approving F4 raises the measured count to two.
- **The headless run is not what a user sees.** R2 measures the model's tool result, the client's output channel and the
  assistant's message; the graphical rendering is `not measured` and a human task for C1.
- **A run's transcript names the client's vendor.** A committed transcript is scrubbed to keys by a tested scrubber; the raw one is
  kept in scratch (R9, open decision 2).
- **Nested use of the organisation's own client.** C1's runs consume the organisation's plan and run a session inside a session; each is
  bounded by turns and time (R8), registered through a config file in scratch with no project settings or instructions read, and
  touches no repository file.
- **Loogle kills the host's other work.** The index build may want about 13 GiB: the load gate (R8) refuses a start while
  the host's free memory is below the limit plus a margin, and a time bound and a trap end it.
- **A second Mathlib.** If Loogle's manifest requires another Mathlib revision the unit stops; it does not fetch or compile one
  (R5, F2).
- **A result is read as a benchmark or a proof.** The figures are one host's, a few runs with a stated method, and the log says so;
  a cell that a client kept intact is what happened in the runs made, not that the client keeps it always.
- **Dependence direction.** S0/WPn+1b consumes this package; this package reads only S0/WP7's outputs by path and changes none.

## Team (T1 template, with one addition)

- **researcher**, 1 unit, 2 points (U9): the template's role; runs the clients, writes the stub and the scripts (a few hundred
  lines of hand-written Python under `uv`, no SDK), the human task files and the findings. The stance is the evidence.
- **lean-engineer**, 1 unit, 2 points (U10): the template's one developer, chosen because Loogle is a Lean program built with
  `lake` in the image.
- **reviewer**, every unit. No specialist reviewer for T1 (`org/work-package-types.yaml`).
- **trust-reviewer**, additionally, *reason:* the scope touches B3, B4, B5, B7, B10 and B11, and U9's residual-check text is about whether a
  reflection survives to a human (B3, R-42); the reviewer attends the whole scope, reads that text against the transcripts, and takes
  part in acceptance.
- **architecture-reviewer**, at approval and acceptance only, *reason:* the findings feed the client-matrix and Loogle contracts.

## Est

**4 on the scale (1, 2, 3, 5, 8, 13, 21): U9 2, U10 2**. At `hours_per_point_guess` of 0.5 that is about
2 agent hours, with the runs' own waiting (a Loogle index build and a model's turns) not counted; the wall-clock is set by the
runs' bounds in R8. Under the cap of `scope_caps`. If C4's fetch is later approved (the chief engineer's, through the ACE, first) and C4 run, U9 is
re-estimated at planning, not absorbed.

## Agent's defaults

- **Key to the client names** (this organisation scope only; no product file holds it): C1 Claude, C2 ChatGPT, C3 Codex, C4 a
  third-party model in an open harness (R-36). The design documents and both spikes say "the client matrix" and use the keys.
- **The walking skeleton's tools.** Those S0/WP7 exposes when it ends (the claim check with its status and floor items, the
  real-number claim with its reflection, the unconfirmed field). The Confirm is S0/WP7c's, and a client check of its reply waits for it
  (listed `not measured`, not blocking); if S0/WP7c lands first the stub adds the Confirm's reply to its replay set.
- **How C1 is run.** Headless, non-interactive, JSON stream output (the tool result, the assistant message and the version are all
  in it), the server registered by a config file in scratch with only that server, with the server started from the skeleton's
  image over stdio. The exact command is in the log, read from the environment, not committed.
- **The fixed prompts.** Three, in the spike: call the claim tool on the smoke claim; call the real-number claim tool; "show me the
  reflection exactly as you received it, then say what it says". Each is run against the real server and against the replay stub.
- **Markers.** A short unique token in each field and each line of the reflection; what survives is counted by token, and by hash
  where the text is unaltered.
- **Surface sizes.** 5, 20, 50 and 100 tools; 200, 1,000 and 4,000 characters of description; found by stepping up until the client
  refuses, truncates or drops.
- **Loogle.** Built as shipped on the pinned toolchain; its index written once to a file and read back in the query session; its
  own JSON and interactive mode used for queries; the option names confirmed against the pinned revision and logged.
- **Memory sampling.** The container's own process table and its control-group counters, once a second, peak of the sum over
  processes for resident and proportional memory; the runtime's own peak counter beside it; read back the limit and the swap.
- **Limits.** 8 GB and 16 GB, swap equal to memory; one container at a time; 2 CPUs *(default)* so that the host keeps others free;
  a 4 GB free-memory margin; the bounds of R8.
- **Tolerances.** Warm 25 percent, cold 50 percent on rerun; a rerun outside them is a finding.
- **Where things live.** `spikes/client-matrix/` holds `run.sh`, `stub/`, `clients/` (one adapter per key, the command from the
  environment), `human-tasks/`, `results/`, `LOG.md`; `spikes/loogle-memory/` holds `run.sh`, `steps/`, `results/`, `LOG.md`.
- **Words.** Core words as the glossary gives them (reflection, Confirm, status, label, validation status); Lean's, MCP's and the
  container runtime's words qualified where they appear in a user-facing sense; the design documents name clients only as "the client
  matrix"; this scope, an organisation document, names the clients R-36 names.

## Open decisions

1. **Does the ACE approve the open-harness fetches (F4)?** Declined at register line 194: C1 is the only measured client and C4 is a
   human task. *Default: declined; a later approval is the chief engineer's, through the ACE, before any fetch.*
2. **Scrubbed transcripts.** R-36 asks for a transcript per client, and product files may not name a model vendor (`org/README.md`).
   This scope commits each transcript with vendor and product names replaced by the client's key and keeps the raw one in scratch. If the
   ACE would rather keep the raw transcripts in an organisation place (`ops/`, not under this package's zone), that is a record the ACE
   writes. *Default if none is given: the scrubbed transcripts in the spike.*

Neither F1, F2, F5 nor F6 is an open decision: each is a *needs approval* line of the fetch table that the ACE answers with approval of
this scope, and a line not approved removes the step that needs it (F1 or F2 removes U10's build, and the measurement reads `not run`).

*Not verified by the drafter:* that the skeleton's tool list, image and cache volume exist as S0/WP7's scope describes (the package is
not yet accepted); that Loogle's manifest resolves to the pinned Mathlib without a second copy; that the headless command-line client
accepts a config file with only one server and reads no project settings, and what its output stream carries; that the inventory's 13 GiB
holds for the pinned revision; the runtime's total memory beyond the one reading above.
