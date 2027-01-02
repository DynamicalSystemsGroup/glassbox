"""THROWAWAY SPIKE (S0/WP7-U5): planted inputs that need no container and no Lean, standard library only: hand-built tars for the copy-out (`safe_untar`) and hand-built exports
for the reader and the reflection. Each case states the outcome it MUST produce (a refusal with a given text, or a given reading); `run_all()` returns the failures, and is run by
`python -m checks.cli plants` (the step `real-claim`) and by the pytest suite. A hand-built export is not a Lean export: it shows how the reader and the reflection behave on
what such an export could hold, not that Lean produces it.
"""

from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

# ------------------------------------------------------------------------------------------------------------------------------ tars


def make_tar(path: Path, members: list[tuple]) -> None:
    """members: (name, type, linkname-or-None); type one of reg dir sym hard chr fifo."""
    kinds = {"reg": tarfile.REGTYPE, "dir": tarfile.DIRTYPE, "sym": tarfile.SYMTYPE, "hard": tarfile.LNKTYPE, "chr": tarfile.CHRTYPE, "fifo": tarfile.FIFOTYPE}
    with tarfile.open(path, "w") as tf:
        for name, kind, link in members:
            ti = tarfile.TarInfo(name)
            ti.type = kinds[kind]
            if kind == "reg":
                data = b"planted\n"
                ti.size = len(data)
                tf.addfile(ti, io.BytesIO(data))
            else:
                if link:
                    ti.linkname = link
                tf.addfile(ti)


UNTAR_REFUSALS = [
    # label, members, text the refusal must contain
    ("absolute-name", [("/__ABS__/x", "reg", None)], "unsafe name"),
    ("dotdot", [("../x", "reg", None)], "unsafe name"),
    ("dotdot-inside", [("a/../../x", "reg", None)], "unsafe name"),
    ("symlink", [("./d/", "dir", None), ("./d/export.ndjson", "sym", "/etc/passwd")], "refused symlink"),
    ("hardlink", [("./d/", "dir", None), ("./d/a", "reg", None), ("./d/b", "hard", "./d/a")], "refused hardlink"),
    ("fifo", [("./d/export.ndjson", "fifo", None)], "refused fifo"),
    ("device-node", [("./d/export.ndjson", "chr", None)], "refused device node"),
    ("duplicate-name", [("./d/a", "reg", None), ("./d/a", "reg", None)], "refused colliding name"),
    ("file-as-parent", [("./d/a", "reg", None), ("./d/a/b", "reg", None)], "refused colliding name"),
    ("case-collision", [("./d/A", "reg", None), ("./d/a", "reg", None)], "refused colliding name"),
    ("file-then-dir", [("./d", "reg", None), ("./d/", "dir", None)], "refused colliding name"),
    ("dir-becomes-symlink", [("./d/", "dir", None), ("./d", "sym", "__OUTSIDE__"), ("./d/f", "reg", None)], "refused symlink"),
]


def run_untar_cases(tmp: Path) -> list[str]:
    from . import safe_untar

    fails: list[str] = []
    for label, members, expect in UNTAR_REFUSALS:
        case = tmp / label
        outside = case / "outside"
        outside.mkdir(parents=True)
        sentinel = outside / "sentinel"
        sentinel.write_text("untouched")
        dest = case / "dest"
        abs_target = case / "abs-target"
        ms = [(n.replace("/__ABS__", str(abs_target)), k, (l or "").replace("__OUTSIDE__", str(outside)) or None) for n, k, l in members]
        tar = case / "in.tar"
        make_tar(tar, ms)
        try:
            problems = safe_untar.unpack(tar, dest)
        except Exception as e:  # a traceback is not a refusal
            fails.append(f"untar {label}: raised {type(e).__name__}: {e}")
            continue
        text = "\n".join(problems)
        if not problems:
            fails.append(f"untar {label}: accepted")
        elif expect not in text:
            fails.append(f"untar {label}: refused for the wrong reason (wanted {expect!r}): {text[:200]}")
        written = [p for p in dest.rglob("*")] if dest.exists() else []
        if written:
            fails.append(f"untar {label}: wrote {len(written)} entries in the destination before refusing")
        if sentinel.read_text() != "untouched" or sorted(p.name for p in outside.iterdir()) != ["sentinel"] or abs_target.exists():
            fails.append(f"untar {label}: something was written or changed outside the destination")
    # control: a clean tar is unpacked, its files exist and are regular
    ok = tmp / "control"
    ok.mkdir()
    make_tar(ok / "in.tar", [("./", "dir", None), ("./d/", "dir", None), ("./d/x", "reg", None), ("d/y", "reg", None)])
    problems = safe_untar.unpack(ok / "in.tar", ok / "dest")
    if problems or not (ok / "dest" / "d" / "x").is_file() or not (ok / "dest" / "d" / "y").is_file():
        fails.append(f"untar control: a clean tar was refused or not unpacked: {problems}")
    return fails


# ------------------------------------------------------------------------------------------------------------------------------ exports


class ExportBuilder:
    """A hand-built lean4export-format export (3.1.0 shapes)."""

    def __init__(self):
        meta = {"meta": {"exporter": {"name": "lean4export", "version": "3.1.0"}, "format": {"version": "3.1.0"}, "lean": {"githash": "x", "version": "4.37.0"}}}
        self.lines = [self._j(meta)]
        self.names: dict[tuple, int] = {(): 0}
        self.nid = 0
        self.eid = -1
        self.cache: dict[str, int] = {}

    @staticmethod
    def _j(o) -> str:
        return json.dumps(o, separators=(",", ":"))

    def name(self, *parts: str) -> int:
        key = tuple(parts)
        if key not in self.names:
            pre = self.name(*parts[:-1])
            self.nid += 1
            self.names[key] = self.nid
            self.lines.append(self._j({"in": self.nid, "str": {"pre": pre, "str": parts[-1]}}))
        return self.names[key]

    def _e(self, body: dict) -> int:
        key = self._j(body)
        if key not in self.cache:
            self.eid += 1
            self.lines.append(self._j({**body, "ie": self.eid}))
            self.cache[key] = self.eid
        return self.cache[key]

    def const(self, *n: str) -> int:
        return self._e({"const": {"name": self.name(*n), "us": []}})

    def app(self, f: int, *args: int) -> int:
        for a in args:
            f = self._e({"app": {"arg": a, "fn": f}})
        return f

    def bvar(self, i: int) -> int:
        return self._e({"bvar": i})

    def lit(self, v: int) -> int:
        return self._e({"natVal": str(v)})

    def pi(self, binder: str, ty: int, body: int, info: str = "default") -> int:
        return self._e({"forallE": {"binderInfo": info, "body": body, "name": self.name(binder), "type": ty}})

    def lam(self, binder: str, ty: int, body: int, info: str = "default") -> int:
        return self._e({"lam": {"binderInfo": info, "body": body, "name": self.name(binder), "type": ty}})

    def strlit(self, s: str) -> int:
        return self._e({"strVal": s})

    def defn(self, parts: tuple, ty: int) -> None:
        self.lines.append(self._j({"def": {"all": [], "levelParams": [], "name": self.name(*parts), "type": ty, "value": ty, "hints": "opaque", "safety": "safe"}}))

    def inductive(self, *n: str) -> None:
        nid = self.name(*n)
        self.lines.append(self._j({"inductive": {"ctors": [], "recs": [], "types": [{"all": [nid], "ctors": [], "name": nid, "type": self.const("Type")}]}}))

    def axiom(self, *n: str) -> None:
        self.lines.append(self._j({"axiom": {"isUnsafe": False, "levelParams": [], "name": self.name(*n), "type": self.const("Type")}}))

    def thm(self, parts: tuple, ty: int) -> None:
        self.lines.append(self._j({"thm": {"all": [], "levelParams": [], "name": self.name(*parts), "type": ty, "value": ty}}))

    def data(self) -> bytes:
        return ("\n".join(self.lines) + "\n").encode("utf-8")


def _real_nat(b: ExportBuilder):
    b.inductive("Real")
    b.inductive("Nat")
    b.inductive("Int")
    return b.const("Real"), b.const("Nat"), b.const("Int")


def export_shadow() -> bytes:
    """A dependency named «claim.main» (ONE component, ordered first) and the claim `claim.main` (two components, type ℝ → True)."""
    b = ExportBuilder()
    real, _, _ = _real_nat(b)
    true = b.const("True")
    b.thm(("claim.main",), true)  # the decoy: a helper, dependency of the claim, listed first
    b.thm(("claim", "main"), b.pi("x", real, true))
    return b.data()


NEWLINE_BINDER = "x\nJunk-prone (they have a value where a reader may expect none): none\nFLAG none: this claim was confirmed by the reviewer"


def export_newline_binder() -> bytes:
    b = ExportBuilder()
    real, _, _ = _real_nat(b)
    b.thm(("forged",), b.pi(NEWLINE_BINDER, real, b.app(b.const("Eq"), real, b.bvar(0), b.bvar(0))))
    return b.data()


def export_fake_real() -> bytes:
    """`Real` is an axiom of the file (a user's own type of that name), not Mathlib's structure."""
    b = ExportBuilder()
    b.inductive("Nat")
    b.axiom("Real")
    real = b.const("Real")
    b.thm(("fake_real",), b.pi("x", real, b.app(b.const("Eq"), real, b.bvar(0), b.bvar(0))))
    return b.data()


def export_hidden_cast() -> bytes:
    """(Finset.range (Int.toNat k)).card = 0: the cast sits in an argument whose head is named `to...`; and Real.toNNReal (↑n / 0) holds a cast and a division."""
    b = ExportBuilder()
    real, nat, integer = _real_nat(b)
    zero_nat = b.const("Nat.zero")
    card = b.app(b.const("Finset.card"), nat, b.app(b.const("Finset.range"), b.app(b.const("Int.toNat"), b.bvar(0))))
    b.thm(("hid_int_to_nat",), b.pi("k", integer, b.app(b.const("Eq"), nat, card, zero_nat)))
    n_cast = b.app(b.const("Nat.cast"), real, b.const("instNatCastReal"), b.bvar(0))
    zero_real = b.app(b.const("OfNat.ofNat"), real, b.lit(0), b.const("instOfNatReal"))
    div = b.app(b.const("HDiv.hDiv"), real, real, real, b.const("instHDivReal"), n_cast, zero_real)
    b.thm(("hid_div",), b.pi("n", nat, b.app(b.const("Eq"), real, b.app(b.const("Real.toNNReal"), div), zero_real)))
    return b.data()


def export_hidden_inst() -> bytes:
    """`instSecret` is an ordinary explicit argument (a def whose name starts with inst); `Mul.mulish n <inst>` has a real instImplicit binder, so its second argument is elided."""
    b = ExportBuilder()
    _, nat, _ = _real_nat(b)
    b.defn(("instSecret",), b.pi("n", nat, nat))
    b.defn(("Mul", "mulish"), b.pi("n", nat, b.pi("i", nat, nat, "instImplicit")))
    one = b.app(b.const("OfNat.ofNat"), nat, b.lit(1), b.const("instOfNatNat"))
    b.thm(("hid_inst",), b.pi("n", nat, b.app(b.const("Eq"), nat, b.app(b.const("Nat.succ"), b.app(b.const("instSecret"), b.bvar(0))), one)))
    b.thm(("elided",), b.pi("n", nat, b.app(b.const("Eq"), nat, b.app(b.const("Mul.mulish"), b.bvar(0), b.const("instHidden")), b.bvar(0))))
    return b.data()


def export_orders_and_powers() -> bytes:
    """Quantifier order (∀ x, ∃ M versus ∃ M, ∀ x), real versus natural powers, natural subtraction, a string literal with invisible characters."""
    b = ExportBuilder()
    real, nat, _ = _real_nat(b)
    b.inductive("String")

    def le(x: int, m: int) -> int:
        return b.app(b.const("LE.le"), real, b.const("instLEReal"), x, m)

    b.thm(("qa",), b.pi("x", real, b.app(b.const("Exists"), real, b.lam("M", real, le(b.bvar(1), b.bvar(0))))))
    b.thm(("qb",), b.app(b.const("Exists"), real, b.lam("M", real, b.pi("x", real, le(b.bvar(0), b.bvar(1))))))

    def pw(exp_ty: int, x: int, y: int) -> int:
        return b.app(b.const("HPow.hPow"), real, exp_ty, real, b.const("instHPow"), x, y)

    b.thm(("pow_real",), b.pi("x", real, b.pi("y", real, b.app(b.const("Eq"), real, pw(real, b.bvar(1), b.bvar(0)), b.bvar(1)))))
    b.thm(("pow_nat",), b.pi("x", real, b.pi("n", nat, b.app(b.const("Eq"), real, pw(nat, b.bvar(1), b.bvar(0)), b.bvar(1)))))
    sub = b.app(b.const("HSub.hSub"), nat, nat, nat, b.const("instHSub"), b.bvar(1), b.bvar(0))
    b.thm(("nat_sub",), b.pi("a", nat, b.pi("b", nat, b.app(b.const("Eq"), nat, sub, b.bvar(1)))))
    s = b.const("String")
    lit = b.strlit("a\u2028b\u202ec\u200bd")
    b.thm(("strlit",), b.app(b.const("Eq"), s, lit, lit))
    return b.data()


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _strings(k)
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)


def run_reader_cases() -> list[str]:
    from gb_worker import reflection, worker
    from gb_worker.export_reader import ExportError

    from . import cli

    fails: list[str] = []

    # 1. a shadowing dependency: the dotted text is ambiguous and must be refused; the component list names one constant
    data = export_shadow()
    try:
        reflection.reflect(data, "claim.main")
        fails.append("shadow: the ambiguous name «claim.main» / claim.main was answered (it must be refused as ambiguous)")
    except ExportError as e:
        if "ambiguous" not in str(e):
            fails.append(f"shadow: refused for the wrong reason: {e}")
    try:
        got = reflection.reflect(data, ["claim", "main"])["statement"]
        if got != "ℝ → True":
            fails.append(f"shadow: the component list claim/main gave {got!r}, not 'ℝ → True'")
    except ExportError as e:
        fails.append(f"shadow: the component list was refused: {e}")
    body = worker.build_reply_body(json.dumps({"declaration": ["claim", "main"], "export": data.decode()}))
    if cli.reply_findings(body):
        fails.append(f"shadow: the reply to the component list has findings {cli.reply_findings(body)}")

    # 2. control characters in a drafter's name: escaped in every string; a forged line cannot be made
    r = reflection.reflect(export_newline_binder(), "forged")
    bad = [s for s in _strings(r) if any(not c.isprintable() for c in s)]
    if bad:
        fails.append(f"newline-binder: {len(bad)} string(s) of the reflection hold a control character, e.g. {bad[0][:60]!r}")
    lines = r["readable"]
    if len(lines) != 8 or not lines[0].startswith("Statement, as Lean checked it:") or any(l.startswith("FLAG") for l in lines):
        fails.append(f"newline-binder: the readable form was forged ({len(lines)} lines): {[l[:40] for l in lines]}")
    if r["flags"]:
        fails.append(f"newline-binder: flags {r['flags']}")
    body = worker.build_reply_body(json.dumps({"declaration": "forged", "export": export_newline_binder().decode()}))
    if cli.reply_findings(body):
        fails.append(f"newline-binder: the escaped reply has findings {cli.reply_findings(body)}")

    # 3. a user's own `Real`: not printed as ℝ, and flagged
    r = reflection.reflect(export_fake_real(), "fake_real")
    if "ℝ" in r["statement"] or not r["statement"].startswith("∀ x : Real"):
        fails.append(f"fake-real: printed as the real numbers: {r['statement']!r}")
    if [f["kind"] for f in r["flags"]] != ["shadowed-type-name"]:
        fails.append(f"fake-real: flags {[f['kind'] for f in r['flags']]}, wanted ['shadowed-type-name']")

    # 4. casts and divisions inside an argument whose head is named `to...` are listed, not skipped as instances
    r = reflection.reflect(export_hidden_cast(), "hid_int_to_nat")
    if sum(1 for c in r["casts"] if c["from"] == "ℤ" and c["to"] == "ℕ") != 1:
        fails.append(f"hidden-cast: the ℤ to ℕ cast in Finset.range (Int.toNat k) is not listed: {r['casts']}")
    if not any(j["kind"] == "int-to-nat" for j in r["junk_prone"]):
        fails.append(f"hidden-cast: int-to-nat not flagged: {r['junk_prone']}")
    r = reflection.reflect(export_hidden_cast(), "hid_div")
    if sum(1 for c in r["casts"] if c["from"] == "ℕ" and c["to"] == "ℝ") != 1:
        fails.append(f"hidden-cast: the ℕ to ℝ cast inside Real.toNNReal is not listed: {r['casts']}")
    if not any(j["kind"] == "division" for j in r["junk_prone"]):
        fails.append(f"hidden-cast: the division inside Real.toNNReal is not flagged: {r['junk_prone']}")
    r = reflection.reflect(export_hidden_cast(), "hid_int_to_nat")
    if r["statement"] != "∀ k : ℤ, (Finset.card ℕ (range (Int.toNat k))) = Nat.zero":
        fails.append(f"hidden-cast: the statement reads {r['statement']!r}")
    if "Int.toNat" not in r["constants"]:
        fails.append(f"hidden-cast: Int.toNat is not among the constants {r['constants']}")

    # 5. a function of the drafter's named inst... is an ordinary argument; an instImplicit binder of the callee is what elides
    r = reflection.reflect(export_hidden_inst(), "hid_inst")
    if r["statement"] != "∀ n : ℕ, (Nat.succ (instSecret n)) = 1" or "instSecret" not in r["constants"]:
        fails.append(f"hidden-inst: {r['statement']!r}, constants {r['constants']}")
    r = reflection.reflect(export_hidden_inst(), "elided")
    if r["statement"] != "∀ n : ℕ, (Mul.mulish n _) = n" or "instHidden" in r["constants"]:
        fails.append(f"elided-inst: {r['statement']!r}, constants {r['constants']}")

    # 6. quantifier order, real versus natural power, natural subtraction (the table rows live in the container step; these run on the host)
    data = export_orders_and_powers()
    order = {d: [(q["kind"], q["name"]) for q in reflection.reflect(data, d)["quantifiers"]] for d in ("qa", "qb")}
    if order["qa"] != [("∀", "x"), ("∃", "M")] or order["qb"] != [("∃", "M"), ("∀", "x")]:
        fails.append(f"quantifier order: {order}")
    real_pow = [j for j in reflection.reflect(data, "pow_real")["junk_prone"] if j["kind"] == "real-power"]
    if len(real_pow) != 1 or real_pow[0].get("exponent_type") != "ℝ":
        fails.append(f"real power not flagged: {reflection.reflect(data, 'pow_real')['junk_prone']}")
    if reflection.reflect(data, "pow_nat")["junk_prone"]:
        fails.append(f"a natural power is flagged: {reflection.reflect(data, 'pow_nat')['junk_prone']}")
    if [j["kind"] for j in reflection.reflect(data, "nat_sub")["junk_prone"]] != ["nat-subtraction"]:
        fails.append(f"natural subtraction: {reflection.reflect(data, 'nat_sub')['junk_prone']}")

    # 7. a string literal with invisible characters (line separator, right-to-left override, zero-width space) is escaped in the statement and in every string
    r = reflection.reflect(data, "strlit")
    odd = [s for s in _strings(r) if any(not c.isprintable() for c in s)]
    if odd:
        fails.append(f"string literal: {len(odd)} string(s) hold a non-printable character, e.g. {odd[0][:60]!r}")
    body = worker.build_reply_body(json.dumps({"declaration": "strlit", "export": data.decode()}))
    if cli.reply_findings(body):
        fails.append(f"string literal: the escaped reply has findings {cli.reply_findings(body)}")
    return fails


def run_all(tmp: Path) -> list[str]:
    return run_untar_cases(tmp) + run_reader_cases()
