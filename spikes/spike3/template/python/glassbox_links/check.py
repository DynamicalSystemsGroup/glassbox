"""Check every link against the repository and against Lean (spike 3, throwaway).

- every path a link names exists;
- every Lean declaration a link names exists, checked by Lean itself;
- a link marked `proved` or `refuted` rests on no `sorryAx` (Lean status is Lean's);
- collection members exist, and a collection's Lean status is what its members compose to.
"""
import json, pathlib, subprocess, sys, tempfile
import yaml

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()

def load_links():
    out = {}
    for f in sorted((ROOT / "links").glob("*.md")):
        text = f.read_text()
        if not text.startswith("---"):
            continue                      # e.g. links/README.md
        _, fm, _ = text.split("---", 2)
        d = yaml.safe_load(fm)
        out[d["id"]] = d
    return out

def lean_axioms(decls):
    lean_dir = ROOT / "lean"
    imports = sorted({p.stem for p in lean_dir.glob("*.lean")})
    src = "\n".join(f"import {m}" for m in imports) + "\n"
    src += "\n".join(f"#print axioms {d}" for d in decls) + "\n"
    with tempfile.NamedTemporaryFile("w", suffix=".lean", delete=False, dir=lean_dir) as t:
        t.write(src); path = t.name
    try:
        r = subprocess.run(["lake", "env", "lean", path], cwd=lean_dir, capture_output=True, text=True)
    finally:
        pathlib.Path(path).unlink()
    return r.returncode, r.stdout + r.stderr

def main():
    links, problems = load_links(), []
    for i, d in links.items():
        for side in ("lean", "python"):
            for k, v in (d.get(side) or {}).items():
                for p in (v if isinstance(v, list) else [v]):
                    if isinstance(p, str) and "/" in p and not (ROOT / p).exists():
                        problems.append(f"{i}: missing {p}")
        for m in d.get("members", []):
            if m not in links: problems.append(f"{i}: unknown member {m}")
    decls = {i: d["lean"]["decl"] for i, d in links.items() if d.get("lean")}
    code, out = lean_axioms(list(decls.values()))
    if code != 0: problems.append("lean: " + out.strip())
    for i, decl in decls.items():
        st = links[i]["status"]["lean"]
        if st in ("proved", "refuted") and f"'{decl}' depends on axioms: [sorryAx" in out:
            problems.append(f"{i}: marked {st} but rests on sorry")
    for i, d in links.items():
        if d["kind"] == "collection":
            composed = "proved" if all(links[m]["status"]["lean"] == "proved" for m in d["members"]) else "open"
            if d["status"]["lean"] != composed:
                problems.append(f"{i}: Lean status {d['status']['lean']} but members compose to {composed}")
    print(json.dumps({"links": len(links), "problems": problems, "lean_output": out.strip().splitlines()}, indent=1))
    sys.exit(1 if problems else 0)

if __name__ == "__main__":
    main()
