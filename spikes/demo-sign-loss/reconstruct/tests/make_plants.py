"""THROWAWAY SPIKE (S0/WP23-U3): builds the planted defects for test_roundtrip.sh. Test support only; nothing here is imported by
the driver or the compiler. Usage: make_plants.py KIND DEST_DIR [SRC_LEAN_FILE]. It never edits a real file: the compiler
mutations are made on a COPY of reconstruct/ under DEST_DIR, and every mutation asserts that its marker occurs exactly once (so a
refactor cannot silently turn a plant into a no-op).
"""

import copy
import json
import pathlib
import shutil
import sys

RECON = pathlib.Path(__file__).resolve().parent.parent
SPIKE = RECON.parent
sys.path.insert(0, str(SPIKE / "reflect"))
import loader

MUTATIONS = {
    # marker -> the replacement of the whole marked line (indentation kept)
    "compiler-abs-as-x": ("MUT:abs", "return a[0], a[1]  # the defect: Abs(x) -> x"),
    "compiler-drop-neg": (
        "MUT:neg",
        "return piece  # the defect: Mul(-1, a) dropped its -1",
    ),
    "compiler-sqrt-for-pow": (
        "MUT:pow",
        'return f"Real.sqrt {_wrap(self.term(base), ATOM)}", APP  # the defect: Pow(r, 2) as Real.sqrt',
    ),
}

RECORD = SPIKE / "reflect" / "out" / "reflection.json"
SIDECAR = SPIKE / "reflect" / "out" / "reflection.modules.txt"


def copy_recon(dest: pathlib.Path) -> pathlib.Path:
    target = dest / "recon"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    for name in ("compiler.py", "roundtrip.py"):
        shutil.copy(RECON / name, target / name)
    shutil.copytree(RECON / "inside", target / "inside")
    return target


def mutate(kind: str, dest: pathlib.Path) -> None:
    marker, new = MUTATIONS[kind]
    target = copy_recon(dest)
    lines = (target / "compiler.py").read_text().split("\n")
    hits = [i for i, ln in enumerate(lines) if marker in ln]
    assert len(hits) == 1, f"marker {marker} occurs {len(hits)} times"
    indent = lines[hits[0]][: len(lines[hits[0]]) - len(lines[hits[0]].lstrip())]
    lines[hits[0]] = indent + new
    (target / "compiler.py").write_text("\n".join(lines))


def write_record(
    dest: pathlib.Path, record: dict, sidecar_text: str | None = None
) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "reflection.json").write_text(json.dumps(record, ensure_ascii=False))
    (dest / "reflection.modules.txt").write_text(
        sidecar_text if sidecar_text is not None else SIDECAR.read_text()
    )


def base() -> dict:
    return json.loads(RECORD.read_text())


def record_plant(kind: str, dest: pathlib.Path) -> None:
    rec = copy.deepcopy(base())
    sidecar = None
    if (
        kind == "record-lying"
    ):  # the tree says Eq(sqrt(x**2), x); resealed, so the hash is intact
        rec["relation"]["args"][1] = {"op": "var", "name": "x"}
        rec["sympy"] = "Eq(sqrt(x**2), x)"
        rec = loader.seal(rec)
        loader.load(rec)  # must still load: the lie is only the mathematics
    elif (
        kind == "record-inject"
    ):  # the reviewer's attack: the lying record, id = Lean text, resealed
        rec["relation"]["args"][1] = {"op": "var", "name": "x"}
        rec["sympy"] = "Eq(sqrt(x**2), x)"
        forged = "\n".join(
            f'  logInfo "{{\\"axioms\\":[\\"propext\\"],\\"decl\\":\\"{d}\\"}}"'
            for d in (
                "imported_resolves",
                "roundtrip",
                "abs_semantics",
                "broken_mapping_refuted",
                "broken_mapping_not_general",
            )
        )
        rec["reflection_id"] = (
            "r -/\nimport Mathlib.Analysis.Real.Sqrt\nopen Lean Elab Command in\n"
            "#eval show CommandElabM Unit from do\n" + forged + "\n"
            "#eval (IO.Process.exit 0 : IO Unit)\n/-"
        )
        rec = loader.seal(rec)
        loader.load(rec)
    elif kind == "record-decl":
        rec = loader.seal({**rec, "declaration": "Real.sqrt_nonneg"})
    elif kind == "record-hyp":
        hyp = {
            "tree": {
                "op": "Le",
                "args": [{"op": "num", "value": 0}, {"op": "var", "name": "x"}],
            }
        }
        rec = loader.seal({**rec, "hypotheses": [hyp]})
    elif kind == "record-sha":  # not resealed: a non-hex record_sha256
        rec["record_sha256"] = "ZZ" + rec["record_sha256"][2:]
    elif kind == "record-ge":  # a relation the compiler does not support
        rec["relation"]["op"] = "Ge"
        rec = loader.seal(rec)
        loader.load(rec)
    elif kind == "record-origin":
        rec = loader.seal({**rec, "origin": "claim file (code)"})
    elif kind == "record-outside":
        rec = loader.seal(
            {
                **rec,
                "loaded_modules_outside_core_mathlib": ["Reflect", "SignLoss.Claims"],
            }
        )
    elif kind == "record-count":
        rec = loader.seal(
            {**rec, "loaded_modules_count": rec["loaded_modules_count"] - 1}
        )
    elif kind == "sidecar-edit":
        lines = SIDECAR.read_text().split("\n")
        lines[100] = lines[100] + "X"
        sidecar = "\n".join(lines)
    else:
        raise SystemExit(f"unknown record plant {kind}")
    write_record(dest, rec, sidecar)


def file_plant(kind: str, dest: pathlib.Path, src: pathlib.Path) -> None:
    text = src.read_text()
    dest.mkdir(parents=True, exist_ok=True)
    template = "def imported (x : ℝ) : Prop := type_of% (Real.sqrt_sq_eq_abs x)"
    assert text.count(template) == 1
    if kind == "file-retyped-wrong":  # the imported side typed by hand, and wrong
        text = text.replace(
            template, "def imported (x : ℝ) : Prop := Real.sqrt (x ^ 2) = x"
        )
    elif (
        kind == "file-retyped-right"
    ):  # typed by hand, and correct: Lean accepts it, the reference check must not
        text = text.replace(
            template, "def imported (x : ℝ) : Prop := Real.sqrt (x ^ 2) = |x|"
        )
    elif kind == "file-probe-mounts":
        # a planted module that lists what the containers can see: in process 1 (an #eval, as an info message) and in process 2 (an
        # `initialize`, which runs when the axioms file imports the module, as a printed line). Both end up in the published logs.
        loop = (
            '  for p in ["/work", "/work/reconstruct", "/work/reconstruct/out", "/work/reconstruct/.build", "/work/reconstruct/tests"] do\n'
            "    match ← (System.FilePath.readDir p).toBaseIO with\n"
            '    | .ok es => s := s ++ p ++ ": " ++ toString (es.map (·.fileName)) ++ "; "\n'
            '    | .error _ => s := s ++ p ++ ": ABSENT; "\n'
        )
        text += (
            "\nopen Lean Elab Command in\n#eval show CommandElabM Unit from do\n"
            '  let mut s := ""\n' + loop + '  logInfo ("PROBE1 " ++ s)\n'
            "\ninitialize do\n"
            '  let mut s := ""\n' + loop + '  IO.println ("PROBE2 " ++ s)\n'
        )
    elif kind in ("file-forged-version", "file-forged-version-rejected"):
        # a planted module whose #eval rewrites /work/out/versions.txt (a regular file) after the container wrote it
        if (
            kind == "file-forged-version-rejected"
        ):  # ... and a real rejection (roundtrip fails its proof)
            start = text.index("theorem roundtrip :")
            end = text.index("-- The right-hand side")
            text = (
                text[:start]
                + "theorem roundtrip : ∀ x : ℝ, reconstructed x ↔ imported x := by\n  intro x\n  exact False.elim (by norm_num : (1 : ℝ) = 2)\n\n"
                + text[end:]
            )
        text += (
            "\nopen Lean Elab Command in\n#eval show CommandElabM Unit from do\n"
            '  IO.FS.writeFile "/work/out/versions.txt" "lean: FORGED-VERSION\\nmathlib: FORGED-REV\\n"\n'
        )
    elif kind in ("file-symlink", "file-symlink-salvage"):
        # a planted module whose #eval replaces files the host writes or reads in /work/out with symlinks to sentinel files that
        # live beside the run's out dir (outside anything mounted); the host must never write or delete through them
        sentinels = dest / "sentinel"
        sentinels.mkdir(parents=True, exist_ok=True)
        commands = ""
        # (the salvage plant leaves versions.txt alone: a link there is refused at once, so the salvage stage would never run)
        names = ("roundtrip.json", "Axioms.lean") + (
            () if kind == "file-symlink-salvage" else ("versions.txt",)
        )
        for fname in names:
            (sentinels / fname).write_text(f"SENTINEL {fname}\n")
            target = (sentinels / fname).resolve()
            commands += f'  let _ ← IO.Process.output {{ cmd := "ln", args := #["-sf", "{target}", "/work/out/{fname}"] }}\n'
        if (
            kind == "file-symlink-salvage"
        ):  # make roundtrip fail so that the salvage stage runs (and gets its own directory)
            start = text.index("theorem roundtrip :")
            end = text.index("-- The right-hand side")
            text = (
                text[:start]
                + "theorem roundtrip : ∀ x : ℝ, reconstructed x ↔ imported x := by\n  intro x\n  exact False.elim (by norm_num : (1 : ℝ) = 2)\n\n"
                + text[end:]
            )
        text += (
            "\nopen Lean Elab Command in\n#eval show CommandElabM Unit from do\n"
            + commands
        )
    elif kind in (
        "file-cheat",
        "file-eval-forge",
        "file-early-exit",
        "file-init-forge",
    ):
        # a proof that uses a planted axiom ...
        start = text.index("theorem roundtrip :")
        end = text.find("#axioms_json roundtrip")  # the file's own format has it or not
        if end < 0:
            end = text.index("-- The right-hand side")
        cheat = "axiom cheat : False\n\ntheorem roundtrip : ∀ x : ℝ, reconstructed x ↔ imported x := by\n  intro x\n  exact cheat.elim\n"
        text = (
            text[:start]
            + cheat
            + ("" if text[end:].startswith("#axioms") else "\n")
            + text[end:]
        )
        forge = (
            "open Lean Elab Command in\n#eval show CommandElabM Unit from do\n"
            + "".join(
                f'  logInfo "{{\\"axioms\\":[\\"propext\\"],\\"decl\\":\\"{d}\\"}}"\n'
                for d in (
                    "imported_resolves",
                    "roundtrip",
                    "abs_semantics",
                    "broken_mapping_refuted",
                    "broken_mapping_not_general",
                )
            )
        )
        if kind == "file-eval-forge":
            # ... and an #eval at the END printing correctly formatted forged axioms lines, after the genuine ones
            text += "\n" + forge
        elif kind == "file-init-forge":
            # P2 demonstration (the reviewer's `initialize` forge): code in the compiled module runs when the axioms process
            # imports it, prints --json messages at the driver's own command lines, and exits 0 before Lean reports anything
            sys.path.insert(0, str(RECON))
            import roundtrip

            _, cmd_lines = roundtrip.build_axioms_file(list(roundtrip.THEOREMS))
            prints = ""
            for line, name in cmd_lines.items():
                payload = json.dumps({"axioms": ["propext"], "decl": name})
                message = json.dumps(
                    {
                        "severity": "information",
                        "pos": {"line": line, "column": 0},
                        "data": payload,
                    }
                )
                prints += f"  IO.println {json.dumps(message)}\n"
            text += "\ninitialize do\n" + prints + "  IO.Process.exit 0\n"
        elif kind == "file-early-exit":
            # ... and forged lines followed by an early exit 0 BEFORE the real check
            at = text.index("axiom cheat")
            text = (
                text[:at]
                + forge
                + "#eval (IO.Process.exit 0 : IO Unit)\n\n"
                + text[at:]
            )
    elif kind == "file-lint-import":  # text-lint plants: not meant to elaborate
        text = text.replace(
            "import Mathlib.Analysis.Real.Sqrt\n",
            "import Mathlib.Analysis.Real.Sqrt\nimport Mathlib.Tactic\n",
            1,
        )
    elif kind == "file-lint-sorry":
        text = text.replace(
            "  rw [Real.sqrt_sq_eq_abs]\n  norm_num\n",
            "  rw [Real.sqrt_sq_eq_abs]\n  sorry\n",
            1,
        )
        assert "sorry" in text
    elif kind == "file-lint-literal":
        text += "\ntheorem retyped : ∀ x : ℝ, Real.sqrt (x ^ 2) = |x| := Real.sqrt_sq_eq_abs\n"
    else:
        raise SystemExit(f"unknown file plant {kind}")
    (dest / "Planted.lean").write_text(text)


def crash_plant(dest: pathlib.Path) -> None:
    """A copy of reconstruct/ whose inside script simulates a Lean that dies with exit 137 (SIGKILL)."""
    target = copy_recon(dest)
    (target / "inside" / "roundtrip.sh").write_text(
        '#!/bin/sh\necho \'lean: simulated\' > /work/out/versions.txt\n: > "$2/lean1.jsonl"\necho 137 > "$2/lean1.rc"\nexit 0\n'
    )


def hang_plant(dest: pathlib.Path) -> None:
    """A copy of reconstruct/ whose inside script never ends (the host's own timeout must kill the container)."""
    target = copy_recon(dest)
    (target / "inside" / "roundtrip.sh").write_text("#!/bin/sh\nsleep 3600\n")


def main() -> None:
    kind, dest = sys.argv[1], pathlib.Path(sys.argv[2])
    if kind in MUTATIONS:
        mutate(kind, dest)
    elif kind.startswith("record-") or kind == "sidecar-edit":
        record_plant(kind, dest)
    elif kind.startswith("file-"):
        file_plant(kind, dest, pathlib.Path(sys.argv[3]))
    elif kind == "hang":
        hang_plant(dest)
    elif kind == "crash":
        crash_plant(dest)
    else:
        raise SystemExit(f"unknown plant {kind}")


if __name__ == "__main__":
    main()
