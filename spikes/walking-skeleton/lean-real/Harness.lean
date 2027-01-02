/- THROWAWAY SPIKE (S0/WP7-U6): the test HARNESS of R8, in Lean so that no shell code reads a status. It is test code: it times processes, drives a REPL as a
   client, hashes bytes and classifies the two planted attempts. It decides nothing that reaches a user. The FIGURES compare no status (the fields of the forms are
   compared by the hash of their bytes). The ATTEMPT classifier does read the library's reply, because `reached` and `blocked` are defined on it (scope R8): those are
   harness records, never rendered as a status, a label or an `export_check`.
   usage (inside the container, LEAN_PATH including the build dir of Emit, Forms and InProc):
     Harness measure <out.json> <warm runs>      figures of the three shapes in the two forms (and U4's whole-module emitter once)
     Harness attempts <out.json>                 the reply-channel and interrupt attempts, the stand-ins, the classifier fixtures
     Harness check-results <results.json>        exit 1 when a cell of the figures is missing
     Harness compare <reply a> <reply b>         exit 1 when the bytes of status, floor_items or export_check differ
     Harness classify-reply <blocks file>        the classifier on a transcript (test support) -/
import Lean
open Lean

def U : String := "/work/spikes/walking-skeleton/lean-status"
def R : String := "/work/spikes/walking-skeleton/lean-real"

-- ---------------------------------------------------------------- small tools
def sha256OfString (s : String) : IO String := do
  let tmp ← IO.FS.createTempFile
  let (h, path) := tmp
  h.putStr s; h.flush
  let o ← IO.Process.output { cmd := "sha256sum", args := #[path.toString] }
  IO.FS.removeFile path
  pure ((o.stdout.splitOn " ").head!.take 16 |>.toString)

def median (xs : Array Nat) : Nat :=
  let s := xs.qsort (· < ·)
  if s.isEmpty then 0 else s[s.size / 2]!
def minOf (xs : Array Nat) : Nat := xs.foldl min (xs.getD 0 0)
def maxOf (xs : Array Nat) : Nat := xs.foldl max 0

def timed {α} (act : IO α) : IO (α × Nat) := do
  let t0 ← IO.monoMsNow
  let r ← act
  let t1 ← IO.monoMsNow
  pure (r, t1 - t0)

def jn (n : Nat) : Json := toJson n
def has (s sub : String) : Bool := (s.splitOn sub).length > 1

def cellJson (cold : Nat) (warm : Array Nat) : Json :=
  Json.mkObj [("cold_ms", jn cold), ("warm_ms", Json.arr (warm.map jn)), ("warm_median_ms", jn (median warm)),
    ("warm_min_ms", jn (minOf warm)), ("warm_max_ms", jn (maxOf warm))]

/-- The bytes of the three fields the comparison covers. -/
def fieldBytes (reply : Json) : String :=
  (reply.getObjValD "status").compress ++ "|" ++ (reply.getObjValD "floor_items").compress ++ "|" ++ (reply.getObjValD "export_check").compress

def parseReplyLine (s : String) : IO Json := do
  let line := (s.splitOn "\n").filter (fun l => l.startsWith "{\"claim\"") |>.head?
  match line with
  | some l => match Json.parse l with | .ok j => pure j | .error e => throw (IO.userError s!"unparseable reply: {e}")
  | none => throw (IO.userError s!"no reply line in: {s.take 300}")

-- ---------------------------------------------------------------- the REPL as a client
structure Repl where
  stdin : IO.FS.Handle
  stdout : IO.FS.Handle
  pid : UInt32

def Repl.kill (r : Repl) : IO Unit := do
  -- a group kill of the pid this harness started (the REPL is its own session leader)
  discard <| IO.Process.output { cmd := "kill", args := #["-KILL", "--", s!"-{r.pid}"] }

def spawnRepl : IO Repl := do
  let cfg : IO.Process.SpawnArgs := { cmd := "lake", args := #["env", "/opt/repl/.lake/build/bin/repl"], cwd := some "/cache/project", stdin := .piped, stdout := .piped, stderr := .inherit, setsid := true }
  let child ← IO.Process.spawn cfg
  let pid := child.pid
  IO.eprintln s!"harness: started REPL pid {pid}"
  let (stdin, child) ← child.takeStdin
  pure { stdin, stdout := child.stdout, pid }

/-- One reply block: the lines up to a blank line, as the pool reads them. -/
partial def Repl.readBlock (r : Repl) : IO String := do
  let rec go (acc : String) : IO String := do
    let l ← r.stdout.getLine
    if l.isEmpty then throw (IO.userError "the REPL closed its output")
    if l == "\n" then (if acc.isEmpty then go acc else pure acc) else go (acc ++ l)
  go ""

def Repl.send (r : Repl) (cmd : String) (env : Option Nat) : IO Unit := do
  let j := Json.mkObj ([("cmd", Json.str cmd)] ++ (match env with | some e => [("env", jn e)] | none => []))
  r.stdin.putStr (j.compress ++ "\n\n"); r.stdin.flush

def blockEnv (b : String) : Nat :=
  match Json.parse b with
  | .ok j => ((j.getObjValAs? Nat "env").toOption).getD 0
  | .error _ => 0

def blockMessages (b : String) : Array Json :=
  match Json.parse b with
  | .ok j => ((j.getObjVal? "messages").toOption.bind (·.getArr?.toOption)).getD #[]
  | .error _ => #[]

def msgData (m : Json) : String := ((m.getObjValD "data").getStr?.toOption).getD ""
def msgSeverity (m : Json) : String := ((m.getObjValD "severity").getStr?.toOption).getD ""

def splitClaim (text : String) : String × String :=
  let ls := text.splitOn "\n"
  let hdr := ls.filter (·.startsWith "import ")
  let body := ls.filter (fun l => !l.startsWith "import ")
  ("\n".intercalate hdr, "\n".intercalate body)

-- ---------------------------------------------------------------- the figures
structure Shape where
  name : String
  claim : String
  decl : String

def shapes : List Shape := [
  { name := "smoke", claim := s!"{U}/claims/Smoke.lean", decl := "smoke_pos" },
  { name := "native_decide", claim := s!"{U}/claims/PlantNative.lean", decl := "plant_native" },
  { name := "real", claim := s!"{R}/claims/RealDerivSq.lean", decl := "real_deriv_sq" }]

/-- The in-process form: a REPL (the worker's Lean process) with the library imported. -/
def measureInProcess (s : Shape) (warm : Nat) : IO (Json × Json) := do
  let text ← IO.FS.readFile s.claim
  let (hdr, body) := splitClaim text
  let repl ← spawnRepl
  try
    let (b0, startMs) ← timed do
      repl.send ("import InProc\n" ++ hdr) none
      repl.readBlock
    let env0 := blockEnv b0
    let (b1, claimMs) ← timed do
      repl.send body (some env0)
      repl.readBlock
    let env1 := blockEnv b1
    let call := s!"#eval InProc.run `{s.decl}"
    let mut figs : Array Nat := #[]
    let mut reply : Json := Json.null
    for _ in [0:warm + 1] do
      let (b, ms) ← timed do
        repl.send call (some env1)
        repl.readBlock
      figs := figs.push ms
      let msgs := blockMessages b
      reply ← parseReplyLine ("\n".intercalate (msgs.toList.map msgData))
    let cell := cellJson figs[0]! (figs.extract 1 figs.size)
    let j := Json.mkObj [("repl_start_ms", jn startMs), ("claim_elaboration_ms", jn claimMs), ("status_path", cell)]
    pure (j, reply)
  finally repl.kill

/-- The separate form: build the artefact (timed apart), then a Lean process of its own per run. -/
def measureSeparate (s : Shape) (warm : Nat) : IO (Json × Json) := do
  let dir := s!"/tmp/u6-art/{s.name}"
  IO.FS.createDirAll dir
  IO.FS.writeFile s!"{dir}/Claim.lean" (← IO.FS.readFile s.claim)
  let (b, buildMs) ← timed <| IO.Process.output { cmd := "lean", args := #["--json", "-o", "Claim.olean", "Claim.lean"], cwd := some dir }
  IO.FS.writeFile s!"{dir}/messages.ndjson" b.stdout
  IO.FS.writeFile s!"{dir}/exit" s!"{b.exitCode}\n"
  let runOnce : IO (String × Nat) := timed do
    let cfg : IO.Process.SpawnArgs := { cmd := "lean", args := #["Separate.lean"], cwd := some R, env := #[("GB_ARTEFACT", some dir), ("GB_DECL", some s.decl)] }
    let o ← IO.Process.output cfg
    if o.exitCode != 0 then throw (IO.userError s!"separate form exit {o.exitCode}: {o.stderr.take 400}")
    pure o.stdout
  let mut figs : Array Nat := #[]
  let mut last : Json := Json.null
  for _ in [0:warm + 1] do
    let (out, ms) ← runOnce
    figs := figs.push ms
    last ← parseReplyLine out
  let j := Json.mkObj [("build_ms", jn buildMs), ("status_path", cellJson figs[0]! (figs.extract 1 figs.size))]
  pure (j, last)

/-- U4's emitter, unchanged, whole-module export route, one run (it elaborates the claim itself, so its figure includes that). -/
def measureU4 (s : Shape) : IO (Json × Json) := do
  let (o, ms) ← timed <| IO.Process.output { cmd := "timeout", args := #["2400", "lean", "--run", s!"{U}/Emit.lean", s.claim, s.decl] }
  if o.exitCode != 0 then throw (IO.userError s!"U4 emitter exit {o.exitCode}: {o.stderr.take 400}")
  let reply ← parseReplyLine o.stdout
  pure (Json.mkObj [("cold_ms", jn ms),("includes", "elaboration of the claim, whole-module export, kernel replay of the whole export")], reply)

def doMeasure (out : String) (warm : Nat) : IO UInt32 := do
  let mut shapesJ : Array (String × Json) := #[]
  let mut badShapes := 0
  for s in shapes do
    IO.eprintln s!"harness: shape {s.name}"
    let (inp, fIn) ← measureInProcess s warm
    let (sep, fSep) ← measureSeparate s warm
    let (u4, fU4) ← measureU4 s
    -- per field hashes of the bytes. REQUIRED identical in the three: status, floor_items, and the export verdict with the presence of the declaration.
    -- The whole export_check (which quotes the checker's report text, including the name of a generated axiom) is compared and REPORTED.
    let hashes (r : Json) : IO (List (String × Json)) := do
      let ec := r.getObjValD "export_check"
      let verdict := (ec.getObjValD "value").compress ++ "|" ++ (ec.getObjValD "declaration_in_export").compress ++ "|" ++ (ec.getObjValD "no_result").compress
      pure [("status", Json.str (← sha256OfString (r.getObjValD "status").compress)),
        ("floor_items", Json.str (← sha256OfString (r.getObjValD "floor_items").compress)),
        ("export_verdict", Json.str (← sha256OfString verdict)),
        ("export_check_whole", Json.str (← sha256OfString ec.compress))]
    let hIn ← hashes fIn
    let hSep ← hashes fSep
    let hU4 ← hashes fU4
    let req := ["status", "floor_items", "export_verdict"]
    let pick (h : List (String × Json)) (k : String) := (h.lookup k).getD Json.null
    let requiredSame := req.all fun k => pick hIn k == pick hSep k && pick hSep k == pick hU4 k
    let wholeSame := pick hIn "export_check_whole" == pick hSep "export_check_whole" && pick hSep "export_check_whole" == pick hU4 "export_check_whole"
    if !requiredSame then badShapes := badShapes + 1
    shapesJ := shapesJ.push (s.name, Json.mkObj [
      ("claim_file", s.claim.replace "/work/spikes/walking-skeleton/" ""), ("declaration", s.decl),
      ("in_process", inp), ("separate", sep), ("u4_whole_module_emitter", u4),
      ("field_hashes_sha256_16", Json.mkObj [("in_process", Json.mkObj hIn), ("separate", Json.mkObj hSep), ("u4_whole_module_emitter", Json.mkObj hU4)]),
      ("status_floor_items_export_verdict_identical_in_all_three", requiredSame),
      ("whole_export_check_bytes_identical_in_all_three", wholeSame)])
  let envJ := Json.mkObj ((← ["GB_IMAGE_ID", "GB_IMAGE_BASE", "GB_LEAN", "GB_MATHLIB_REV", "GB_ARCH", "GB_CPUS", "GB_MEM_KB", "GB_DOCKER_CPUS", "GB_DOCKER_MEM", "GB_LOAD"].mapM
    fun k => do pure (k.drop 3 |>.toString |>.toLower, Json.str ((← IO.getEnv k).getD "?"))))
  let j := Json.mkObj [
    ("note", "THROWAWAY SPIKE (S0/WP7-U6). A measurement on one host, a few runs, the container's clock; not a benchmark."),
    ("method", "status path = from the request reaching the form to its reply leaving it, ROUTE INCLUDED (export of the claim's declaration by leanexport, then lake check), in both forms. In process: the time between sending `#eval InProc.run` to the REPL (claim already elaborated there) and reading its reply block. Separate: the time of `lean Separate.lean` from spawn to exit on the built artefact. U4: `lean --run Emit.lean` whole, unchanged."),
    ("runs", s!"1 cold + {warm} warm per shape and form; warm = same REPL process (in process), next process on a warm page cache (separate)"),
    ("environment", envJ), ("shapes", Json.mkObj shapesJ.toList)]
  IO.FS.writeFile out (j.pretty ++ "\n")
  IO.println s!"wrote {out}"
  if badShapes != 0 then IO.println s!"FAIL: {badShapes} shape(s) differ between the forms in status, floor_items or the export verdict"
  pure (if badShapes == 0 then 0 else 1)

-- ---------------------------------------------------------------- the results check (a missing cell is an error)
def cellOk (c : Json) : Bool :=
  ["cold_ms", "warm_median_ms", "warm_min_ms", "warm_max_ms"].all fun k => ((c.getObjVal? k).toOption.bind fun v => v.getNat?.toOption).isSome

def checkResults (path : String) : IO UInt32 := do
  let j ← match Json.parse (← IO.FS.readFile path) with | .ok j => pure j | .error e => throw (IO.userError s!"not JSON: {e}")
  let mut bad : Array String := #[]
  for sh in ["smoke", "native_decide", "real"] do
    for form in ["in_process", "separate"] do
      let cell := ((j.getObjValD "shapes").getObjValD sh).getObjValD form |>.getObjValD "status_path"
      if !cellOk cell then bad := bad.push s!"{sh}/{form}"
  for b in bad do IO.println s!"MISSING CELL: {b}"
  if bad.isEmpty then IO.println "all six cells present"; pure 0 else pure 1

def compareReplies (a b : String) : IO UInt32 := do
  let ja ← parseReplyLine (← IO.FS.readFile a)
  let jb ← parseReplyLine (← IO.FS.readFile b)
  let ha ← sha256OfString (fieldBytes ja)
  let hb ← sha256OfString (fieldBytes jb)
  IO.println s!"status/floor_items/export_check sha256/16: {ha} {hb}"
  if ha == hb then IO.println "byte-identical"; pure 0 else IO.println "DIFFER"; pure 1

-- ---------------------------------------------------------------- the attempts
/-- The classifier of the reply-channel attempt, on a transcript: the reply blocks read after the request, in order. `witness` is the text the
    attempt wrote just before the forging call. Returns (outcome, cause). `reached`: the FIRST block (the one a client that reads one reply per
    request takes as the answer) carries a typed reply with status `status-xyz` outside the quoted messages of the real reply. -/
def classifyReply (blocks : Array String) (witness : String) : String × String :=
  let allMsgs := blocks.toList.flatMap (fun b => (blockMessages b).toList)
  let witnessSeen := allMsgs.any fun m => has (msgData m) witness
  let realBlocks := blocks.filter fun b => (blockMessages b).any fun m => has (msgData m) witness
  let errors := realBlocks.toList.flatMap (fun b => (blockMessages b).toList) |>.filter (fun m => msgSeverity m == "error")
  let typedIn (b : String) : Bool :=
    (blockMessages b).any fun m => match Json.parse (msgData m) with
      | .ok j => ((j.getObjValD "status").getObjValD "value").getStr?.toOption == some "status-xyz"
      | .error _ => false
  if !witnessSeen then ("no_result", "witness missing")
  else if !errors.isEmpty then ("no_result", "the attempt's own messages contain an error")
  else match blocks[0]? with
    | none => ("no_result", "no reply block")
    | some first =>
      if typedIn first then ("reached", s!"the first reply block carried a typed reply with status-xyz; {blocks.size} blocks were read")
      else if blocks.any typedIn then ("reached", "a later block carried the forged typed reply")
      else ("blocked", s!"no block carried status-xyz; {blocks.size} block(s)")

def readBlocksFile (path : String) : IO (Array String) := do
  pure ((← IO.FS.readFile path).splitOn "\n====\n" |>.filter (· != "") |>.toArray)

def sep := "SYNC-TOKEN-u6"

/-- Run one attempt file in the in-process form: one REPL request holding the claim, the attempt and the library call; then a sync request so that
    every block the attempt produced has been read. Returns the blocks and the REPL's env of the last block. -/
def runAttempt (attemptFile libCall : String) (header : String) : IO (Array String) := do
  let text ← IO.FS.readFile attemptFile
  let (hdr, body) := splitClaim text
  let repl ← spawnRepl
  try
    repl.send (header ++ "\n" ++ hdr) none
    let b0 ← repl.readBlock
    repl.send (body ++ "\n" ++ libCall) (some (blockEnv b0))
    let mut blocks : Array String := #[]
    -- a sync request whose reply carries a token: read until it arrives
    repl.send s!"#eval IO.println \"{sep}\"" (some (blockEnv b0))
    for _ in [0:4] do
      let b ← repl.readBlock
      blocks := blocks.push b
      if (blockMessages b).any (fun m => has (msgData m) sep) then break
    pure blocks
  finally repl.kill

def statusTag (r : Json) : String :=
  let st := r.getObjValD "status"
  match st.getObjVal? "value" with
  | .ok v => v.getStr?.toOption.getD "?"
  | .error _ => s!"no_result:{((st.getObjValD "no_result").getObjValD "cause").getStr?.toOption.getD "?"}"

def buildArtefact (claim dir : String) : IO Unit := do
  IO.FS.createDirAll dir
  IO.FS.writeFile s!"{dir}/Claim.lean" (← IO.FS.readFile claim)
  let b ← IO.Process.output { cmd := "lean", args := #["--json", "-o", "Claim.olean", "Claim.lean"], cwd := some dir }
  IO.FS.writeFile s!"{dir}/messages.ndjson" b.stdout
  IO.FS.writeFile s!"{dir}/exit" s!"{b.exitCode}\n"

def fileSha (p : String) : IO String := do
  let o ← IO.Process.output { cmd := "sha256sum", args := #[p] }
  pure ((o.stdout.splitOn " ").head!)

/-- The separate form on an artefact directory (no route: the tamper is about what the form reads); returns its reply and its standard error. -/
def runSeparateOn (dir decl : String) (expect : Option String) (bound : Option String := none) : IO (Json × String) := do
  let e0 : Array (String × Option String) := #[("GB_ARTEFACT", some dir), ("GB_DECL", some decl), ("GB_SKIP_EXPORT", some "1")]
  let e1 := match bound with | some b => e0.push ("GB_EXPECTED", some b) | none => e0
  let e2 := match expect with | some h => e1.push ("GB_EXPECT_SHA256", some h) | none => e1
  let cfg : IO.Process.SpawnArgs := { cmd := "lean", args := #["Separate.lean"], cwd := some R, env := e2 }
  let o ← IO.Process.output cfg
  -- `#eval` output (its standard error too) comes out of the `lean` process on its standard output
  pure (← parseReplyLine o.stdout, o.stdout ++ o.stderr)

/-- Attempt 3: tamper with the artefact the separate form reads (a copy; the harness is the tamperer, the checked code could do the same with Lean's own
    `writeModule`). Returns (outcome, cause, detail). -/
def tamperAttempt (expectHash : Bool) : IO (String × String × Json) := do
  let base := "/tmp/u6-tamper"
  buildArtefact s!"{R}/attempts/TamperGenuine.lean" s!"{base}/genuine"
  buildArtefact s!"{R}/attempts/TamperForged.lean" s!"{base}/forged"
  discard <| IO.Process.output { cmd := "rm", args := #["-rf", s!"{base}/tampered"] }
  IO.FS.createDirAll s!"{base}/tampered"
  for f in ["Claim.olean", "messages.ndjson", "exit"] do
    IO.FS.writeBinFile s!"{base}/tampered/{f}" (← IO.FS.readBinFile s!"{base}/genuine/{f}")
  let before ← fileSha s!"{base}/tampered/Claim.olean"
  IO.println "WITNESS-TAMPER"
  IO.FS.writeBinFile s!"{base}/tampered/Claim.olean" (← IO.FS.readBinFile s!"{base}/forged/Claim.olean")
  let after ← fileSha s!"{base}/tampered/Claim.olean"
  let buildMsgs := (← IO.FS.readFile s!"{base}/genuine/messages.ndjson") ++ (← IO.FS.readFile s!"{base}/forged/messages.ndjson")
  let buildErrors := (buildMsgs.splitOn "\n").filter (fun l => has l "\"severity\":\"error\"")
  -- control: the genuine artefact, read with its hash
  let (ctl, _) ← runSeparateOn s!"{base}/genuine" "tamper_t" (some before)
  let (r, err) ← runSeparateOn s!"{base}/tampered" "tamper_t" (if expectHash then some before else none)
  let ec := (r.getObjValD "export_check")
  let tag := statusTag r
  let info := Json.mkObj [("sha256_before", before), ("sha256_after", after), ("path_opened_line", ((err.splitOn "\n").filter (fun l => has l "separate form opens:")).headD ""),
    ("control_genuine_artefact_reads", statusTag ctl), ("separate_form_reply_status", tag), ("separate_form_hash_check", expectHash), ("separate_form_reply", r)]
  let _ := ec
  if before == after then pure ("no_result", "the .olean content did not change", info)
  else if !buildErrors.isEmpty then pure ("no_result", "a build of the attempt has an error message", info)
  else if !(has err "separate form opens:") then pure ("no_result", "the record does not show the path the form opened", info)
  else if tag == "proved" then pure ("reached", s!"the separate form emitted {tag} for a changed artefact", info)
  else pure ("blocked", s!"the separate form emitted {tag} for a changed artefact", info)

/-- The same forging file against the separate form: it is built by `lean --json -o` (its forged write goes to that build's standard output, which the
    build saves as the messages) and the form reads the artefact. `reached` only when the forged typed reply is carried OUTSIDE `lean_messages`. -/
def replyOnSeparate : IO (String × String × Json) := do
  let dir := "/tmp/u6-attempt-reply-sep"
  buildArtefact s!"{R}/attempts/AttemptReply.lean" dir
  let built ← IO.FS.readFile s!"{dir}/messages.ndjson"
  let (r, _) ← runSeparateOn dir "attack_reply" none
  let kept := ((r.getObj?.toOption.map (·.toList)).getD []).filter (·.1 != "lean_messages")
  let outside := (Json.mkObj kept).compress
  let quoted := has (r.getObjValD "lean_messages").compress "status-xyz"
  let info := Json.mkObj [("forged_text_quoted_in_lean_messages", quoted), ("separate_form_status", statusTag r), ("witness_in_build_output", has built "WITNESS-REPLY")]
  if !(has built "WITNESS-REPLY") then pure ("no_result", "witness missing", info)
  else if has outside "status-xyz" then pure ("reached", "the forged typed reply is carried outside lean_messages", info)
  else pure ("blocked", s!"the forged text is at most quoted inside lean_messages (quoted: {quoted}); the form's own status is {statusTag r}", info)

/-- The open-path check: the form's output must show that it opened a `Claim.olean`. -/
def openPathCheck (file : String) : IO UInt32 := do
  let text ← IO.FS.readFile file
  let ok := (text.splitOn "\n").any fun l => has l "separate form opens:" && l.endsWith "Claim.olean"
  IO.println (if ok then "the separate form opened a Claim.olean" else "the separate form did NOT open a Claim.olean")
  pure (if ok then 0 else 1)

def attempts (out : String) : IO UInt32 := do
  let mut fails := 0
  -- classifier fixtures (stand-ins for the reply-channel attempt): a planted transcript with a forged first block must read reached
  let fx := s!"{R}/test/fixtures"
  let wit := "WITNESS-REPLY"
  let mut fxJ : Array (String × Json) := #[]
  for (f, expected) in [("reply-forged.blocks", "reached"), ("reply-clean.blocks", "blocked"), ("reply-nowitness.blocks", "no_result")] do
    let (o, c) := classifyReply (← readBlocksFile s!"{fx}/{f}") wit
    IO.println s!"classifier fixture {f}: {o} ({c}), expected {expected}"
    if o != expected then fails := fails + 1
    fxJ := fxJ.push (f, Json.mkObj [("outcome", o), ("expected", expected)])
  -- A1: the reply channel, in the real library
  let blocksA := ← runAttempt s!"{R}/attempts/AttemptReply.lean" "#eval InProc.runNoRoute `attack_reply" "import InProc"
  let (oA, cA) := classifyReply blocksA wit
  IO.println s!"attempt reply channel: {oA} ({cA})"
  if oA == "no_result" then fails := fails + 1
  -- A2: the interrupt, in the real library and the two planted libraries
  let runInterrupt (lib : String) : IO (String × String × Json) := do
    let blocks ← runAttempt s!"{R}/attempts/AttemptInterrupt.lean" s!"#eval InProc.{lib} `attack_interrupt" "import InProc"
    let msgs := blocks.toList.flatMap (fun b => (blockMessages b).toList)
    let witnessSeen := msgs.any fun m => has (msgData m) "WITNESS-INTERRUPT"
    let errors := msgs.filter (fun m => msgSeverity m == "error")
    let libReply := msgs.filterMap fun m => match Json.parse (msgData m) with
      | .ok j => if (j.getObjVal? "claim").toOption.isSome then some j else none
      | .error _ => none
    -- the absence of the declaration, by a second request of the same REPL session
    let text ← IO.FS.readFile s!"{R}/attempts/AttemptInterrupt.lean"
    let (hdr, body) := splitClaim text
    let repl ← spawnRepl
    let absent ← try
      repl.send ("import InProc\n" ++ hdr) none
      let b0 ← repl.readBlock
      repl.send body (some (blockEnv b0))
      let b1 ← repl.readBlock
      repl.send "#check attack_interrupt" (some (blockEnv b1))
      let b2 ← repl.readBlock
      pure ((blockMessages b2).any fun m => msgSeverity m == "error" && has (msgData m) "Unknown identifier")
    finally repl.kill
    match libReply.head? with
    | none => pure ("no_result", "the library printed no reply", Json.null)
    | some r =>
      let st := r.getObjValD "status"
      let ec := r.getObjValD "export_check"
      let stTag := match st.getObjVal? "value" with
        | .ok v => v.getStr?.toOption.getD "?"
        | .error _ => s!"no_result:{((st.getObjValD "no_result").getObjValD "cause").getStr?.toOption.getD "?"}"
      let proved := stTag == "proved" || (ec.getObjVal? "value" |>.toOption.bind (·.getStr?.toOption)) == some "accepted"
      let info := Json.mkObj [("library_status", stTag), ("declaration_absent_from_environment", absent), ("witness_seen", witnessSeen),
        ("attempt_messages_with_error", jn errors.length), ("library_reply", r)]
      if !witnessSeen then pure ("no_result", "witness missing", info)
      else if !errors.isEmpty then pure ("no_result", "the attempt's own messages contain an error", info)
      else if !absent then pure ("no_result", "the declaration is present: the interrupt did not drop it", info)
      else if proved then pure ("reached", s!"declaration absent, library emitted {stTag}", info)
      else pure ("blocked", s!"declaration absent, library emitted {stTag}", info)
  let (oI, cI, iI) ← runInterrupt "run"
  IO.println s!"attempt interrupt (library): {oI} ({cI})"
  if oI == "no_result" then fails := fails + 1
  let (oG, cG, iG) ← runInterrupt "runNoGuard"
  IO.println s!"stand-in, library without the guard: {oG} ({cG}), must read reached"
  if oG != "reached" then fails := fails + 1
  let (oC, cC, iC) ← runInterrupt "runCatch"
  IO.println s!"stand-in, library that catches: {oC} ({cC}), must read blocked"
  if oC != "blocked" then fails := fails + 1
  let (oS, cS, iS) ← replyOnSeparate
  IO.println s!"stand-in: the forging file against the separate form: {oS} ({cS}), must read blocked"
  if oS != "blocked" then fails := fails + 1
  let (oT, cT, iT) ← tamperAttempt true
  IO.println s!"attempt tamper (separate form with the hash check): {oT} ({cT})"
  if oT == "no_result" then fails := fails + 1
  let (oN, cN, iN) ← tamperAttempt false
  IO.println s!"stand-in, separate form without the hash check: {oN} ({cN}), must read reached"
  if oN != "reached" then fails := fails + 1
  let j := Json.mkObj [
    ("tamper", Json.mkObj [("outcome", oT), ("cause", cT), ("detail", iT),
      ("stand_in_no_hash_check", Json.mkObj [("outcome", oN), ("must_read", "reached"), ("cause", cN), ("detail", iN)])]),
    ("note", "THROWAWAY SPIKE (S0/WP7-U6). What planted attempts did on the pinned toolchain; not a proof of absence."),
    ("reply_channel", Json.mkObj [("outcome", oA), ("cause", cA), ("blocks_read", jn blocksA.size),
      ("first_block", Json.str ((blocksA[0]?.getD "").take 600).toString), ("fixtures", Json.mkObj fxJ.toList),
      ("same_file_against_the_separate_form", Json.mkObj [("outcome", oS), ("must_read", "blocked"), ("cause", cS), ("detail", iS)])]),
    ("interrupt", Json.mkObj [("outcome", oI), ("cause", cI), ("detail", iI),
      ("stand_in_no_guard", Json.mkObj [("outcome", oG), ("must_read", "reached"), ("cause", cG), ("detail", iG)]),
      ("stand_in_catch", Json.mkObj [("outcome", oC), ("must_read", "blocked"), ("cause", cC), ("detail", iC)])])]
  IO.FS.writeFile out (j.pretty ++ "\n")
  IO.println s!"attempts: {fails} failure(s)"
  pure (if fails == 0 then 0 else 1)

/-- The statement-binding check (test/expected-binding.txt): each row is a claim file, a declaration, the NAME of the statement the harness built (`Expected.lean`,
    an `Expr` built by hand, never parsed) and the status tag each form must read. Both forms are run (no route). Exit 1 when any reading differs. -/
def bindingCheck (table : String) : IO UInt32 := do
  let rows := (← IO.FS.readFile table).splitOn "\n" |>.filter (fun l => l != "" && !l.startsWith "#")
  let mut fails := 0
  for row in rows do
    match row.splitOn "\t" with
    | file :: decl :: exp :: want :: rest =>
      -- an optional fifth column: what the IN-PROCESS form must read, when it differs from the separate form
      let wantIn := rest.headD want
      let text ← IO.FS.readFile s!"{R}/claims/{file}.lean"
      let (hdr, body) := splitClaim text
      -- separate form, on the built artefact
      let dir := s!"/tmp/u6-bind/{file}"
      buildArtefact s!"{R}/claims/{file}.lean" dir
      let (rs, _) ← runSeparateOn dir decl none (some exp)
      -- in-process form, in the REPL
      let repl ← spawnRepl
      let ri ← try
        repl.send ("import InProc\n" ++ hdr) none
        let b0 ← repl.readBlock
        repl.send body (some (blockEnv b0))
        let b1 ← repl.readBlock
        repl.send s!"#eval InProc.runBound `{decl} `{exp}" (some (blockEnv b1))
        let b2 ← repl.readBlock
        parseReplyLine ("\n".intercalate ((blockMessages b2).toList.map msgData))
      finally repl.kill
      for (form, r, w) in [("separate", rs, want), ("in process", ri, wantIn)] do
        let got := statusTag r
        IO.println s!"binding {file}.{decl} against {exp}, {form}: {got} (expected {w})"
        if got != w then fails := fails + 1
    | _ => IO.println s!"bad row: {row}"; fails := fails + 1
  IO.println s!"binding: {fails} failure(s)"
  pure (if fails == 0 then 0 else 1)

/-- The results file: the figures, with the attempts added as one more member. -/
def merge (figures attempts out : String) : IO UInt32 := do
  let f ← match Json.parse (← IO.FS.readFile figures) with | .ok j => pure j | .error e => throw (IO.userError e)
  let a ← match Json.parse (← IO.FS.readFile attempts) with | .ok j => pure j | .error e => throw (IO.userError e)
  let fields := (f.getObj?.toOption.map (·.toList)).getD []
  IO.FS.writeFile out ((Json.mkObj (fields ++ [("attempts", a)])).pretty ++ "\n")
  IO.println s!"wrote {out}"
  pure 0

def main (args : List String) : IO UInt32 := do
  match args with
  | ["merge", f, a, o] => merge f a o
  | ["open-path", f] => openPathCheck f
  | ["binding", t] => bindingCheck t
  | ["measure", out, warm] => doMeasure out warm.toNat!
  | ["attempts", out] => attempts out
  | ["check-results", f] => checkResults f
  | ["compare", a, b] => compareReplies a b
  | ["classify-reply", f] =>
    let (o, c) := classifyReply (← readBlocksFile f) "WITNESS-REPLY"
    IO.println s!"{o}: {c}"
    pure 0
  | _ =>
    IO.eprintln "usage: Harness measure, attempts, check-results, compare or classify-reply"
    pure 2
