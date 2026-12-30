# links/: how the Lean and Python work relate

One Markdown file per element or collection, with YAML front matter:

```yaml
id: c2                     # unique in this repository
kind: element              # element | collection
level: element             # element | neighbourhood | body-of-work
lean: {decl: Work.c2, file: lean/Work/Basic.lean}
python: {input: ..., reflection: ..., checks: [...]}
members: [...]             # collections only
import: {source, commit, method, files: {path: sha256}}   # imported collections only
status:
  lean: proved             # proved | open | failed | refuted: Lean's verdict, re-checked on rebuild
  validation: confirmed    # confirmed | refused | not-yet: the responsible agent's verdict
  by: <responsible agent>
  pass: record/NNNN.md
supersedes / superseded_by: <id>
```

The body below the front matter is a human-readable statement of what the element is.
`scripts/rebuild.sh` fails if a path or declaration is missing, if a `proved` element
rests on `sorry`, or if a collection's Lean status is not what its members compose to.
Validation status is never computed: only the responsible agent sets it.
