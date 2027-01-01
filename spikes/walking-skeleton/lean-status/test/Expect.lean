/- THROWAWAY SPIKE (S0/WP7-U4): the TEST ORACLE, not part of the status path. It compares an emitter's reply to the outcome the test
   expects (test/expected.txt), and prints one field's bytes so the step can hash it. It decides nothing that reaches a user: it
   reads a file the emitter wrote and exits 0 (matches) or 1 (mismatch). It is Lean so that no shell or Rust code reads a status.
   usage: Expect <reply.json> <status> <floor kinds or -> <export_check or *> <text the messages must contain or ->
          Expect --field <reply.json> <field name> -/
import Lean
open Lean

def loadReply (path : String) : IO Json := do
  let text ← IO.FS.readFile path
  match Json.parse text with
  | .ok j => pure j
  | .error e => throw (IO.userError s!"not a JSON reply: {e}")

def statusTag (j : Json) : String :=
  let s := j.getObjValD "status"
  match s.getObjVal? "value" with
  | .ok v => v.getStr?.toOption.getD "?"
  | .error _ =>
    let nr := s.getObjValD "no_result"
    s!"no_result:{(nr.getObjValD "cause").getStr?.toOption.getD "?"}"

def floorKinds (j : Json) : String :=
  let kinds := ((j.getObjValD "floor_items").getArr?.toOption.getD #[]).toList.map fun i =>
    (i.getObjValD "kind").getStr?.toOption.getD "?"
  let kinds := (kinds.toArray.qsort (· < ·)).toList
  if kinds.isEmpty then "-" else ",".intercalate kinds

def exportTag (j : Json) : String :=
  let e := j.getObjValD "export_check"
  match e.getObjVal? "value" with
  | .ok v => v.getStr?.toOption.getD "?"
  | .error _ =>
    let nr := e.getObjValD "no_result"
    s!"no_result:{(nr.getObjValD "cause").getStr?.toOption.getD "?"}"

def main (args : List String) : IO UInt32 := do
  match args with
  | ["--field", file, name] =>
    let j ← loadReply file
    IO.println (j.getObjValD name).compress
    pure 0
  | [file, status, floor, export_, contains] =>
    let j ← loadReply file
    let mut bad : Array String := #[]
    if statusTag j != status then bad := bad.push s!"status is {statusTag j}, expected {status}"
    if floorKinds j != floor then bad := bad.push s!"floor items are {floorKinds j}, expected {floor}"
    if export_ != "*" && exportTag j != export_ then bad := bad.push s!"export_check is {exportTag j}, expected {export_}"
    if contains != "-" then
      let msgs := (j.getObjValD "lean_messages").compress
      if (msgs.splitOn contains).length < 2 then bad := bad.push s!"the quoted Lean messages do not contain '{contains}'"
    if bad.isEmpty then
      IO.println s!"MATCH status={statusTag j} floor={floorKinds j} export_check={exportTag j}"
      pure 0
    else
      for b in bad do IO.println s!"MISMATCH: {b}"
      pure 1
  | _ =>
    IO.eprintln "usage: Expect <reply.json> <status> <floor> <export_check|*> <contains|->"
    pure 2
