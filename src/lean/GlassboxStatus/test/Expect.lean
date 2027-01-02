/- THE TEST ORACLE of the planted-claims table (test/expected.txt). It is Lean so that no shell or Python code reads a status.
   It is not part of the status path: it reads the replies the library wrote and the table, and prints one verdict per row.

   usage: gbs-expect <table> <results dir> <fixtures dir> <proposed dir>
          gbs-expect --selftest <fixtures dir>

   A row passes when the reply (results dir, `<id>.json`):
     * is in the canonical form (compact JSON, keys sorted, one trailing LF) and carries version "0";
     * has the expected disposition, and the disposition agrees with the claims (worst claim wins);
     * has one claim per expected claim, in order, each with the expected status (and cause), floor kinds and export_check;
     * keeps the contract's invariants: the caption on every claim, `binding` and `elaborated_statement` exactly on `proved`,
       `no_result` exactly on `no_result`, and no `proved` claim with floor items under `all_proved`;
     * quotes the expected text in its messages (when the row names one);
     * equals its fixture byte for byte (when the row names one). Where a fixture is disputed, `<proposed dir>/<name>.json` holds
       the bytes the unit proposes; the row is then compared with the proposed file and the verdict says so. -/
import Lean
open Lean

structure Row where
  id : String
  file : String
  decls : List String
  env : String
  disposition : String
  claims : List String
  contains : String
  fixture : String
  /-- the elaborated statement of each claim, in order (`-` for a claim that is not proved); empty = not compared. `\n` is a line break. -/
  statements : List String := []

def trim (s : String) : String := s.trimAscii.toString

def parseRow (line : String) : Option Row :=
  match line.splitOn " | " with
  | [id, file, decls, env, disposition, claims, contains, fixture, statements] =>
    some { id := trim id, file := trim file, decls := ((if (trim decls).startsWith "*=" then (trim decls).drop 2 |>.toString else decls).splitOn ",").map trim, env := trim env,
           disposition := trim disposition, claims := (claims.splitOn ";").map trim, contains := trim contains,
           fixture := trim fixture,
           statements := if trim statements == "-" then [] else (trim statements |>.splitOn " ;; ") }
  | _ => none

def str? (j : Json) (k : String) : Option String := (j.getObjValD k).getStr?.toOption

def statusTag (c : Json) : String :=
  let s := str? c "status" |>.getD "?"
  if s == "no_result" then s!"no_result:{(str? (c.getObjValD "no_result") "cause").getD "?"}" else s

def floorKinds (c : Json) : String :=
  let kinds := ((c.getObjValD "floor_items").getArr?.toOption.getD #[]).toList.map fun i => (str? i "kind").getD "?"
  let kinds := (kinds.toArray.qsort (· < ·)).toList
  if kinds.isEmpty then "-" else ",".intercalate kinds

def exportTag (c : Json) : String :=
  let e := c.getObjValD "export_check"
  let v := (str? e "value").getD "?"
  if v == "no_result" then s!"no_result:{(str? e "cause").getD "?"}" else v

def hasKey (j : Json) (k : String) : Bool := (j.getObjVal? k).toOption.isSome

/-- The disposition the claims imply: worst claim wins (no_result, failed, open, proved_with_floor_items, all_proved). -/
def impliedDisposition (claims : Array Json) : String :=
  let st := claims.map fun c => (str? c "status").getD "?"
  if st.contains "no_result" then "no_result"
  else if st.contains "failed" then "failed"
  else if st.contains "open" then "open"
  else if claims.any (fun c => ((c.getObjValD "floor_items").getArr?.toOption.getD #[]).size > 0) then "proved_with_floor_items"
  else "all_proved"

/-- The caption the contract carries on every claim (ACE ruling on P5: the wording says what the judge did, not that the status is
    of the text as written). The contract's fixtures of U0 still carry `oldCaption` until U0 changes them. -/
def wantCaption : String := "statement as elaborated by the judge from the submitted artefact"
def oldCaption : String := "the status is of the file's declaration as written"

def invariants (reply : Json) (text : String) : Array String := Id.run do
  let mut bad : Array String := #[]
  if reply.compress ++ "\n" != text then bad := bad.push "the reply is not in the canonical form (compact, keys sorted, one trailing LF)"
  if str? reply "version" != some "0" then bad := bad.push "version is not \"0\""
  let claims := (reply.getObjValD "claims").getArr?.toOption.getD #[]
  if claims.isEmpty then bad := bad.push "no claims"
  for c in claims do
    let d := (str? c "declaration").getD "?"
    if str? c "caption" != some wantCaption then bad := bad.push s!"{d}: the caption is missing or changed"
    let st := (str? c "status").getD "?"
    if !["proved", "open", "failed", "no_result"].contains st then bad := bad.push s!"{d}: unknown status word {st}"
    if st == "proved" then
      -- the verdict rests on the replay (T1): a `proved` beside anything but an accepted replay needs a floor item that says why
      -- the replay rejects (an axiom beyond the standard three, native code, a macro-made axiom, the skipped kernel check)
      let ex := exportTag c
      let kinds := ((c.getObjValD "floor_items").getArr?.toOption.getD #[]).toList.map fun i => (str? i "kind").getD "?"
      let explains := ["axiom", "native_decide", "decide_native", "lean_of_reduce_bool", "macro_introduced_axiom", "debug_skip_kernel_tc"]
      if ex != "accepted" && !(ex == "rejected" && kinds.any explains.contains) then
        bad := bad.push s!"{d}: proved beside an export_check that is {ex} with no floor item that explains it"
      if str? c "binding" != some "as_written" then bad := bad.push s!"{d}: proved without binding as_written"
      if ((str? c "elaborated_statement").getD "") == "" then bad := bad.push s!"{d}: proved without the elaborated statement"
    else if hasKey c "binding" || hasKey c "elaborated_statement" then bad := bad.push s!"{d}: binding or statement on a status that is not proved"
    if (st == "no_result") != hasKey c "no_result" then bad := bad.push s!"{d}: no_result present iff status is no_result fails"
  if str? reply "disposition" != some (impliedDisposition claims) then
    bad := bad.push s!"the disposition {(str? reply "disposition").getD "?"} does not follow from the claims (it is {impliedDisposition claims})"
  return bad

def firstDiff (a b : String) : String :=
  let la := a.toList.toArray
  let lb := b.toList.toArray
  let n := (List.range (min la.size lb.size + 1)).find? (fun i => la[i]? != lb[i]?) |>.getD 0
  let cut (l : Array Char) := String.ofList ((l.toList.drop (n - 20)).take 70)
  s!"first difference at character {n}: ours `{cut la}` against `{cut lb}`"

def checkRow (r : Row) (results fixtures proposed : System.FilePath) : IO (Array String × Array String) := do
  let mut bad : Array String := #[]
  let mut notes : Array String := #[]
  let path := results / s!"{r.id}.json"
  unless ← path.pathExists do return (#[s!"no reply: {path} does not exist (the library printed nothing)"], notes)
  let text ← IO.FS.readFile path
  match Json.parse text with
  | .error e => return (#[s!"the reply is not JSON: {e}"], notes)
  | .ok reply =>
    bad := bad ++ invariants reply text
    if str? reply "disposition" != some r.disposition then
      bad := bad.push s!"disposition is {(str? reply "disposition").getD "?"}, expected {r.disposition}"
    let claims := (reply.getObjValD "claims").getArr?.toOption.getD #[]
    if claims.size != r.claims.length then bad := bad.push s!"{claims.size} claims, expected {r.claims.length}"
    else
      for i in [0:claims.size] do
        let c := claims[i]!
        match (r.claims[i]!).splitOn "/" with
        | [st, fl, ex] =>
          let d := (str? c "declaration").getD "?"
          if some d != r.decls[i]? then bad := bad.push s!"claim {i}: declaration {d}, expected {r.decls[i]?.getD "?"}"
          if statusTag c != st then bad := bad.push s!"{d}: status {statusTag c}, expected {st}"
          if floorKinds c != fl then bad := bad.push s!"{d}: floor items {floorKinds c}, expected {fl}"
          if ex != "*" && exportTag c != ex then bad := bad.push s!"{d}: export_check {exportTag c}, expected {ex}"
          if !r.statements.isEmpty then
            let want := (r.statements[i]?.getD "-").replace "\\n" "\n"
            let got := (str? c "elaborated_statement").getD "-"
            if got != want then bad := bad.push s!"{d}: elaborated statement `{got}`, expected `{want}`"
        | _ => bad := bad.push s!"claim {i}: the table's claim spec is malformed"
    if r.contains != "-" then
      let msgs := (Json.arr (claims.flatMap fun c => (c.getObjValD "messages").getArr?.toOption.getD #[])).compress
      if (msgs.splitOn r.contains).length < 2 then bad := bad.push s!"the quoted Lean messages do not contain `{r.contains}`"
    if r.fixture != "-" then
      let official := fixtures / s!"{r.fixture}.json"
      let prop := proposed / s!"{r.fixture}.json"
      let useProposed ← prop.pathExists
      let want ← IO.FS.readFile (if useProposed then prop else official)
      if useProposed then
        let off ← IO.FS.readFile official
        notes := notes.push s!"DISPUTED FIXTURE: compared with the proposed bytes ({r.fixture}); the official fixture differs ({firstDiff want off})"
      if text != want then bad := bad.push s!"the reply differs from the {if useProposed then "proposed" else "official"} fixture {r.fixture}: {firstDiff text want}"
  return (bad, notes)

def main (args : List String) : IO UInt32 := do
  match args with
  | ["--selftest", fixtures] =>
    -- the oracle must be able to fail: a reply of another plant, and a reply with one byte changed, must both be refused
    let fx : System.FilePath := fixtures
    -- the contract's fixtures carry the old caption until U0 re-copies test/proposed: read them with the new one
    let smoke := (← IO.FS.readFile (fx / "plant-smoke.json")).replace oldCaption wantCaption
    let sorryT := (← IO.FS.readFile (fx / "plant-sorry.json")).replace oldCaption wantCaption
    let mut bad := 0
    let row : Row := { id := "t", file := "-", decls := ["smoke"], env := "-", disposition := "all_proved", claims := ["proved/-/accepted"], contains := "-", fixture := "plant-smoke" }
    let tmp : System.FilePath := (← IO.currentDir) / "oracle-selftest"
    IO.FS.createDirAll tmp
    try
      let run (label expectBad : String) (text : String) : IO Nat := do
        IO.FS.writeFile (tmp / "t.json") text
        IO.FS.writeFile (tmp / "plant-smoke.json") smoke
        let (b, _) ← checkRow row tmp fx tmp
        let failed := !b.isEmpty
        if failed == (expectBad == "bad") then
          IO.println s!"oracle self-test ok: {label}"
          return 0
        else
          IO.println s!"oracle self-test FAILED: {label} (problems: {b})"
          return 1
      bad := bad + (← run "the smoke fixture against its own row passes" "good" smoke)
      bad := bad + (← run "the sorry fixture against the smoke row is refused" "bad" sorryT)
      bad := bad + (← run "a reply with a changed byte is refused" "bad" (smoke.replace "accepted" "rejected"))
      bad := bad + (← run "a reply without the trailing LF is refused" "bad" (smoke.dropEnd 1).toString)
      bad := bad + (← run "a proved claim with the binding removed is refused" "bad" (smoke.replace "\"binding\":\"as_written\"," ""))
      bad := bad + (← run "an empty reply is refused" "bad" "")
      -- the invariant of the trust review (P1, P2): no `proved` beside a replay that did not accept it, unless a floor item explains
      let replayProblems (txt : String) : Array String :=
        match Json.parse txt with
        | .ok j => (invariants j txt).filter fun m => (m.splitOn "no floor item that explains it").length > 1
        | .error _ => #[]
      let check (label : String) (txt : String) (wantBad : Bool) : IO Nat := do
        if (!(replayProblems txt).isEmpty) == wantBad then IO.println s!"oracle self-test ok: {label}"; return 0
        else IO.println s!"oracle self-test FAILED: {label}"; return 1
      bad := bad + (← check "a proved claim beside a rejected replay and no floor item is refused" (smoke.replace "\"value\":\"accepted\"" "\"value\":\"rejected\"") true)
      bad := bad + (← check "a proved claim beside a missing replay result is refused"
        (smoke.replace "\"declaration_in_export\":true,\"provenance\":\"lean_library\",\"value\":\"accepted\"" "\"cause\":\"timeout\",\"provenance\":\"lean_library\",\"value\":\"no_result\"") true)
      bad := bad + (← check "a proved claim beside an accepted replay is not refused for it" smoke false)
      -- the disposition of EVERY fixture of the fake is the worst of its claims; two weak computations must each be caught
      let index ← IO.FS.readFile (fx / "index.json")
      let fixtures := ((Json.parse index).toOption.getD Json.null |>.getObjValD "fixtures").getArr?.toOption.getD #[]
      let mut seen := 0
      let mut weakFirstCaught := false
      let mut weakNoFloorCaught := false
      for f in fixtures do
        let file := (str? f "file").getD ""
        let j := (Json.parse (← IO.FS.readFile (fx / file))).toOption.getD Json.null
        let claims := (j.getObjValD "claims").getArr?.toOption.getD #[]
        if claims.isEmpty then continue
        seen := seen + 1
        if str? j "disposition" != some (impliedDisposition claims) then
          IO.println s!"oracle self-test FAILED: fixture {file} has a disposition that is not the worst of its claims"
          bad := bad + 1
        let first := impliedDisposition (claims.extract 0 1)
        let noFloor := impliedDisposition (claims.map fun c => c.setObjVal! "floor_items" (Json.arr #[]))
        if str? j "disposition" != some first then weakFirstCaught := true
        if str? j "disposition" != some noFloor then weakNoFloorCaught := true
      IO.println s!"oracle self-test ok: the disposition of {seen} fixtures with claims is the worst of their claims"
      if !weakFirstCaught then IO.println "oracle self-test FAILED: a disposition that reads only the first claim was not caught"; bad := bad + 1
      else IO.println "oracle self-test ok: a disposition that reads only the first claim is caught (multi_claim)"
      if !weakNoFloorCaught then IO.println "oracle self-test FAILED: a disposition that ignores floor items was not caught"; bad := bad + 1
      else IO.println "oracle self-test ok: a disposition that ignores floor items is caught"
    finally
      IO.FS.removeFile (tmp / "t.json")
      IO.FS.removeFile (tmp / "plant-smoke.json")
      IO.FS.removeDir tmp
    pure (if bad == 0 then 0 else 1)
  | [table, results, fixtures, proposed] =>
    let lines := (← IO.FS.readFile table).splitOn "\n" |>.filter (fun l => trim l != "" && !l.startsWith "#")
    let mut fails := 0
    for l in lines do
      match parseRow l with
      | none => IO.println s!"MISMATCH (malformed table row): {l}"; fails := fails + 1
      | some r =>
        let (bad, notes) ← checkRow r results fixtures proposed
        let tag := if r.id.startsWith "hole_" then " [KNOWN HOLE row: expects what the library does, not a pass of the trust model]" else ""
        for n in notes do IO.println s!"   {r.id}: {n}"
        if bad.isEmpty then IO.println s!"MATCH    {r.id}{tag}"
        else
          IO.println s!"MISMATCH {r.id}{tag}"
          for b in bad do IO.println s!"           - {b}"
          fails := fails + 1
    -- P4 (trust review): the same statement text over a bogus instance and over Lean's own must not print the same statement
    let stmtOf (id : String) : IO (Option String) := do
      let p : System.FilePath := (results : System.FilePath) / s!"{id}.json"
      if !(← p.pathExists) then return none
      let j := (Json.parse (← IO.FS.readFile p)).toOption.getD Json.null
      return (((j.getObjValD "claims").getArr?.toOption.getD #[])[0]?).bind fun c => str? c "elaborated_statement"
    if let (some a, some b) := (← stmtOf "honest_inst", ← stmtOf "bogus_inst") then
      if a == b then
        IO.println "MISMATCH instance pair: the honest and the bogus-instance claim print the same statement"
        fails := fails + 1
      else IO.println "MATCH    instance pair: the bogus-instance claim prints another statement than the honest one"
    IO.println s!"gbs-expect: {lines.length} rows, {fails} mismatching"
    pure (if fails == 0 then 0 else 1)
  | _ =>
    IO.eprintln "usage: gbs-expect <table> <results> <fixtures> <proposed> | --selftest <fixtures>"
    pure 2
