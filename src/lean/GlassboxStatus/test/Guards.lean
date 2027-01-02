/- Unit checks of the library's guards, run by test/run.sh. Each prints one line and the program exits 1 if any fails.
   usage: gbs-guards <presence fixture> -/
import Lean
import GlassboxStatus
open Lean GlassboxStatus

def sh (args : Array String) : IO Unit := do
  let o ← IO.Process.output { cmd := args[0]!, args := args.extract 1 args.size }
  if o.exitCode != 0 then throw (IO.userError s!"{args}: {o.stderr}")

def main (args : List String) : IO UInt32 := do
  let fx := args.head!
  let tmp ← IO.FS.createTempDir
  let mut bad := 0
  let check (label : String) (ok : Bool) : IO Nat := do
    IO.println s!"{if ok then "ok    " else "FAILED"} {label}"
    pure (if ok then 0 else 1)
  try
    let t := tmp.toString
    IO.FS.writeFile (tmp / "plain") "x"
    IO.FS.writeFile (tmp / "target") "x"
    sh #["ln", "-s", s!"{t}/target", s!"{t}/link"]
    sh #["mkfifo", s!"{t}/fifo"]
    sh #["ln", s!"{t}/target", s!"{t}/hard"]
    IO.FS.createDir (tmp / "dir")
    sh #["ln", "-s", s!"{t}/dir", s!"{t}/dirlink"]
    bad := bad + (← check "a regular file with one link is read" (← regularFile? (tmp / "plain") true))
    bad := bad + (← check "a symlink is refused" (!(← regularFile? (tmp / "link") true)))
    bad := bad + (← check "a FIFO is refused without being opened" (!(← regularFile? (tmp / "fifo") true)))
    bad := bad + (← check "a file with two links is refused (target)" (!(← regularFile? (tmp / "target") true)))
    bad := bad + (← check "a file with two links is refused (link)" (!(← regularFile? (tmp / "hard") true)))
    bad := bad + (← check "a directory is not a regular file" (!(← regularFile? (tmp / "dir") true)))
    bad := bad + (← check "a missing path is refused" (!(← regularFile? (tmp / "nothing") true)))
    bad := bad + (← check "a symlink to a directory is not a real directory" (!(← realDir? (tmp / "dirlink"))))
    -- removal never follows a link: a tree holding a link to a directory outside it leaves that directory alone
    let outside := tmp / "outside"
    IO.FS.createDir outside
    IO.FS.writeFile (outside / "keep") "keep"
    let victim := tmp / "victim"
    IO.FS.createDir victim
    sh #["ln", "-s", outside.toString, (victim / "escape").toString]
    removeTree victim
    bad := bad + (← check "removeTree removes the tree" (!(← victim.pathExists)))
    bad := bad + (← check "removeTree did not follow a link out of the tree" (← (outside / "keep").pathExists))
    -- the export presence read takes exactly the thm, def, axiom and opaque records
    let names := (← exportedDecls fx).toList.map toString
    bad := bad + (← check s!"the presence read lists exactly the thm, def, axiom and opaque records (saw {names})" (names == ["a", "b", "c", "d"]))
    -- the generated-name pin fails loudly on another Lean
    bad := bad + (← check "the pin accepts the pinned Lean" (match checkPin pinnedLean with | .ok _ => true | .error _ => false))
    bad := bad + (← check "the pin refuses another Lean" (match checkPin "4.38.0" with | .ok _ => false | .error _ => true))
    -- generated names
    bad := bad + (← check "native_decide's generated axiom is read as native_decide, held by its theorem"
      ((nativeKind? `plant._native.native_decide.ax_1_1).map (fun (k, h) => k == "native_decide" && h == `plant) == some true))
    bad := bad + (← check "decide +native's generated axiom is read as decide_native"
      ((nativeKind? `plant._native.decide.ax_1_1).map (·.1) == some "decide_native"))
    bad := bad + (← check "a user axiom named like neither is not a native kind" (nativeKind? `foo).isNone)
    -- the disposition: worst claim wins, floor items count, and a weak computation disagrees
    let mk (st : String) (floors : Nat) : Json := Json.mkObj [("status", Json.str st), ("floor_items", Json.arr ((List.replicate floors (Json.str "x")).toArray))]
    let d := disposition
    bad := bad + (← check "no_result beats everything" (d #[mk "proved" 0, mk "failed" 0, mk "no_result" 0] == "no_result"))
    bad := bad + (← check "failed beats open" (d #[mk "open" 0, mk "failed" 0] == "failed"))
    bad := bad + (← check "open beats proved_with_floor_items" (d #[mk "proved" 1, mk "open" 0] == "open"))
    bad := bad + (← check "a floor item on any claim gives proved_with_floor_items" (d #[mk "proved" 0, mk "proved" 1] == "proved_with_floor_items"))
    bad := bad + (← check "no floor item gives all_proved" (d #[mk "proved" 0, mk "proved" 0] == "all_proved"))
    -- P3 (trust review): with `*` the theorem list comes from the claim TEXT, and the artefact must agree with it. The handoff
    -- is made from one text (the artefact holds t1 only) and judged against another (t1, and a `sorry` theorem t2, t3 that the
    -- artefact lacks); then the other way round (the artefact has t2 that the text does not declare).
    let summary (r : Json) : List String :=
      ((r.getObjValD "claims").getArr?.toOption.getD #[]).toList.map fun c =>
        let s := (c.getObjValD "status").getStr?.toOption.getD "?"
        let cause := ((c.getObjValD "no_result").getObjValD "cause").getStr?.toOption.getD ""
        s!"{(c.getObjValD "declaration").getStr?.toOption.getD "?"}:{s}:{cause}"
    let small := tmp / "small.lean"
    let big := tmp / "big.lean"
    IO.FS.writeFile small "theorem t1 : (1 : Nat) = 1 := rfl\n"
    IO.FS.writeFile big ("theorem t1 : (1 : Nat) = 1 := rfl\n" ++ "theorem t2 : (1 : Nat) = 2 := sorry\n" ++
      "namespace N\n@[deprecated \"t\" (since := \"2025-01-01\")] protected theorem t3 : (1 : Nat) = 3 := sorry\nend N\n")
    let lim : Limits := {}
    stage1 small.toString "*" (tmp / "s1") lim
    let r1 ← judge big.toString "*" (tmp / "s1" / "handoff") (tmp / "j1") lim
    bad := bad + (← check s!"`*`: theorems the text declares and the artefact lacks read no_result declaration_absent (saw {summary r1})"
      (summary r1 == ["t1:proved:", "t2:no_result:declaration_absent", "t3:no_result:declaration_absent"] &&
       (r1.getObjValD "disposition").getStr?.toOption == some "no_result"))
    stage1 big.toString "*" (tmp / "s2") lim
    let r2 ← judge small.toString "*" (tmp / "s2" / "handoff") (tmp / "j2") lim
    bad := bad + (← check s!"`*`: theorems the artefact has and the text does not declare read no_result (saw {summary r2})"
      (summary r2 == ["t1:proved:", "t2:no_result:artefact_missing_or_mismatched", "N.t3:no_result:artefact_missing_or_mismatched"] &&
       (r2.getObjValD "disposition").getStr?.toOption == some "no_result"))
  finally
    removeTree tmp
  pure (if bad == 0 then 0 else 1)
