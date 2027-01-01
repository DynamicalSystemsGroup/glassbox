"""Structure tests for the design record of S0/WP4a: requirements R1 and R4 to R9.

These tests prove FORM. The reviewers' reading (the trust reviewer for LD1 to LD3 and the manifest, the architecture
reviewer for the map and the matrix) proves CONTENT; neither stands in for the other.

Each check is a function from a document's text to a dict of findings {code: message}. Three kinds of test use it:

* the real document under docs/design/ must give no findings (red until the document is written);
* a GOOD fixture under fixtures/record/ must give none (so a check that refuses everything cannot pass);
* each PLANTED fixture must give exactly the one finding named for it (so a check that accepts everything cannot pass).

Fixtures the scope does not list as files (the R9 entries, a few extra LD cases) are made at run time from a good
fixture by `mutated`, which refuses a mutation that changes nothing.

The fixed layouts these tests encode (ops/work-packages/S0/WP4a-scope-of-work.md) and the finer points the scope left to
the tests (a change goes back to the scope, not to the test):

* decomposition.md: a table `subsystem | verdict | reason` with one row per S1 to S10 (verdict: `keep`,
  `merge into S<k>`, `split into <a>, <b>`); a table `item | owner` for the listed docs/users.md section 8 items, one
  `S<k>` each; a section headed "Active PM count" holding `<N> of <pm_sessions>`.
* logical-decisions.md: headings LD1, LD2, LD3, each with the sub-headings Decision, Guarantees, Does not guarantee,
  Alternatives refused, Negative tests for the contracts, Provisional until. Lists are markdown list items. LD3 carries
  two fenced yaml examples whose first line is the comment `# links/<name>.yaml` and `# record/<name>.yaml`.
  The links example has the keys declarations, inputs, reflection_id; the record (Confirm) example has reflection_id,
  hash, reflection (a mapping with id and hash, the copy as issued), level, responsible_agent.
* external-interfaces.md: one heading `Interface: <name>` per interface (MCP, the REPL, Lean Beam, the language
  server, Loogle, git, the container boundary, the client matrix) whose body has the list items `provider`,
  `adapter owner`, `adapter capability`, `pinned version`, `contract form`, `fake kind`, `adapter test`,
  `status-bearing` (each written `- field: value`); plus a WebAssembly section and a contract-language section.

Layout fixed by these tests beyond the scope text (for U3 to U6 and the reviewers; the ACE confirms or corrects):

* LD3 key names: links example `declarations`, `inputs`, `reflection_id`; record example `reflection_id`, `hash`,
  `reflection` (`id`, `hash`), `level`, `responsible_agent`; all backticked in the Decision; example values quoted.
* `Interface: <name>` headings and the eight `- field: value` items above; `adapter capability` is a capability id of
  the map whose owner is the `adapter owner`; the REPL, Lean Beam and the language server say `status-bearing: yes`
  and their adapter test names a planted `sorry` and a planted `axiom`; every adapter test says "real" and "drift".
* decomposition.md: a section headed "Active PM count" holding `<N> of <cap>` beside the word `pm_sessions`; a
  split part is named as written in the verdict and an item owner may be a split part (`S3a`).
* LD2 Does not guarantee items are matched on their TITLES (bold lead, or the text before the first colon): the
  titles contain "presentation" (or display, unaltered), "responsible agent read", "caller identity",
  "designation provenance", "relay through an assistant"; every item says "residual".
* LD1 Decision states that the schema Rust checks a reply against is the library's own.
* LD1 and an unparseable file (the amended R4): the cause list includes "unparseable input"; some sentence says a
  reader (S7, S8 or "reader") emits `no_result` for a record file it cannot parse (emitted by whichever reader fails,
  relayed unchanged by the transport or the verify output), and some sentence says the Lean library emits it for a
  typed request it cannot parse. A sentence that has the transport, the worker or plain Rust emit it for something
  that cannot be parsed, or that has any reader or Rust actor yield a status, unknown, unconfirmed or confirmed for
  it, is refused (codes LD1-unparseable-emitter and LD1-rust-reader-status). The phrase "cannot parse" (fails to
  parse, cannot be parsed) is not counted as negation. The negative-test title "a Rust reader's no_result for an
  unparseable record file is never a status" is required.

Deciding verbs the LD1 check refuses a Rust, transport or worker subject to have (unless the sentence is negated):
emit, write, set, assign, compute, derive, decide, classify, aggregate, default (to). Object: `unknown`,
`unconfirmed`, `validation status` or `status`. Relaying verbs (return, report, produce, relay, pass, store, route)
are not refused. LD2 refuses "detects" only with glassbox, the server or the service as subject; a later human
comparison may detect an altered reflection.

Known limit (a prose check cannot be complete): the LD1 deciding-verb check (verbs emits, writes, sets, assigns,
computes, derives, decides, classifies, aggregates, defaults, with an object directly after the verb or after
as/to/into) does not cover these deciding phrasings, so a sentence in which a Rust actor (rust, transport, worker,
orchestration, relay) chooses unknown, unconfirmed or a status with them passes: labels, maps to, turns into,
concludes, marks, falls back to, and "reports" (ambiguous with relaying). The trust reviewer's reading of LD1's
Decision, Guarantees and Negative-tests sentences by eye is what proves content, and these phrasings are on the trust
reviewer's acceptance checklist. The probes that found these gaps covered the Guarantees section only.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
DESIGN = REPO / "docs" / "design"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "record"
MISSION = REPO / "org" / "missions" / "1" / "mission.yaml"
LIMITS = REPO / "ops" / "limits.yaml"

LISTED_ITEMS = (1, 2, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 18, 19, 20, 22, 23)
FIXTURE_ITEMS = (1, 2, 6)
FIXTURE_CAP = 6


# ----------------------------------------------------------------- shared helpers


def require(path: Path) -> str:
    """Read a document, failing with a plain message when it is not written yet."""
    if not path.exists():
        pytest.fail(f"{path.relative_to(REPO)} is not written yet", pytrace=False)
    return path.read_text(encoding="utf-8")


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def mutated(text: str, old: str, new: str) -> str:
    """A planted variant of a good fixture; refuses a mutation that changes nothing."""
    assert old in text, f"mutation target not found in the good fixture: {old!r}"
    return text.replace(old, new, 1)


def mission_subsystems() -> list[str]:
    data = yaml.safe_load(MISSION.read_text(encoding="utf-8"))
    return [s["id"] for s in data["subsystems"] if s["id"] != "S0"]


def pm_sessions_cap() -> int:
    data = yaml.safe_load(LIMITS.read_text(encoding="utf-8"))

    def find(node):
        if isinstance(node, dict):
            if "pm_sessions" in node:
                return node["pm_sessions"]
            for v in node.values():
                hit = find(v)
                if hit is not None:
                    return hit
        return None

    cap = find(data)
    assert isinstance(cap, int)
    return cap


def norm(s: str) -> str:
    """Lower case, straight quotes, no emphasis or code marks, one space between words."""
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    s = re.sub(r"[`*\"]", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def norm_title(s: str) -> str:
    return norm(s).rstrip(":. ")


# ---------------------------------------------------------------- markdown readers


def parse_headings(text: str) -> list[tuple[int, int, str]]:
    """(line index, level, title) of each heading outside fenced code."""
    out = []
    fenced = False
    for i, line in enumerate(text.splitlines()):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def section_body(text: str, matches) -> str | None:
    """Body (subsections included) of the first heading whose title satisfies `matches`."""
    lines = text.splitlines()
    heads = parse_headings(text)
    for k, (line, level, title) in enumerate(heads):
        if matches(title):
            end = len(lines)
            for line2, level2, _ in heads[k + 1 :]:
                if level2 <= level:
                    end = line2
                    break
            return "\n".join(lines[line + 1 : end])
    return None


def nonblank(body: str | None) -> bool:
    if body is None:
        return False
    return bool(re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL).strip())


def list_items(body: str | None) -> list[str]:
    items: list[list[str]] = []
    cur: list[str] | None = None
    for line in (body or "").splitlines():
        m = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$", line)
        if m:
            cur = [m.group(1).strip()]
            items.append(cur)
        elif cur is not None and line.strip() and line[0] in " \t":
            cur.append(line.strip())
        else:
            cur = None
    return [" ".join(i) for i in items]


def item_title(item: str) -> str:
    m = re.match(r"\s*\*\*(.+?)\*\*", item)
    head = m.group(1) if m else re.split(r"[:\u2014]|\s-\s|\.\s", item, maxsplit=1)[0]
    return norm_title(head)


def md_tables(text: str) -> list[dict]:
    tables: list[dict] = []
    cur = None
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            cur = None
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if cur is None:
            cur = {"header": cells, "rows": []}
            tables.append(cur)
        elif all(re.fullmatch(r":?-+:?", c.replace(" ", "")) for c in cells if c):
            continue
        else:
            cur["rows"].append(cells)
    return tables


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?;])\s+|\n\s*\n|\n(?=\s*(?:[-*+]|\d+[.)])\s)", text)
    return [p for p in parts if p.strip()]


NEG = re.compile(
    r"\b(never|not|no|cannot|neither|nor|nothing|without|refused?|refuses|forbidden)\b|n't"
)


# "cannot parse" says what failed, not that the sentence is a prohibition: strip it before testing for negation.
PARSE_PHRASE = re.compile(
    r"(?:cannot|can't|can not|fails? to|unable to)\s+(?:be\s+)?pars\w*"
)


def negated(clause: str) -> bool:
    c = norm(clause).replace("not proved", "").replace("no result", "")
    return bool(NEG.search(PARSE_PHRASE.sub("", c)))


def check_subsections(tag: str, subs: dict, found: dict) -> None:
    for name, body in subs.items():
        if body is None:
            found[f"{tag}-subheading-missing:{name}"] = (
                f"{tag} has no sub-heading {name!r}"
            )
        elif not nonblank(body):
            found[f"{tag}-subheading-empty:{name}"] = f"{tag}: {name!r} is empty"


SUBHEADINGS = (
    "Decision",
    "Guarantees",
    "Does not guarantee",
    "Alternatives refused",
    "Negative tests for the contracts",
    "Provisional until",
)


def ld_body(text: str, n: int) -> str | None:
    return section_body(
        text, lambda t: re.match(rf"ld{n}\b", norm_title(t)) is not None
    )


def subsections(body: str) -> dict[str, str | None]:
    return {
        s: section_body(body, lambda t, s=s: norm_title(t) == s.lower())
        for s in SUBHEADINGS
    }


# ------------------------------------------------------------- R1: the decomposition

VERDICT_KEEP = re.compile(r"keep")
VERDICT_MERGE = re.compile(r"merge into (s\d+)")
VERDICT_SPLIT = re.compile(r"split into (.+)")


def read_verdicts(text: str) -> tuple[dict[str, tuple], list[tuple[str, str]], dict]:
    """Return ({id: (kind, arg)}, [(id, reason)], findings) from the subsystem table."""
    found: dict[str, str] = {}
    verdicts: dict[str, tuple] = {}
    reasons: list[tuple[str, str]] = []
    table = next(
        (
            t
            for t in md_tables(text)
            if norm(t["header"][0]) == "subsystem"
            and "verdict" in map(norm, t["header"])
        ),
        None,
    )
    if table is None:
        found["DEC-subsystem-table-missing"] = "no table `subsystem | verdict | reason`"
        return verdicts, reasons, found
    for row in table["rows"]:
        if len(row) < 3:
            found["DEC-row-short"] = f"a row has fewer than three cells: {row}"
            continue
        sid = norm(row[0]).upper()
        verdict = norm(row[1])
        if sid in verdicts:
            found[f"DEC-duplicate:{sid}"] = f"{sid} appears twice"
        if VERDICT_KEEP.fullmatch(verdict):
            verdicts[sid] = ("keep", None)
        elif m := VERDICT_MERGE.fullmatch(verdict):
            verdicts[sid] = ("merge", m.group(1).upper())
        elif m := VERDICT_SPLIT.fullmatch(verdict):
            raw = re.sub(r"(?i)^split into ", "", re.sub(r"[`*]", "", row[1]).strip())
            parts = [p.strip() for p in re.split(r",|\band\b", raw) if p.strip()]
            verdicts[sid] = ("split", tuple(parts))
        else:
            found[f"DEC-verdict-invalid:{sid}"] = (
                f"{sid}: verdict {row[1]!r} is not keep, merge into or split into"
            )
        reasons.append((sid, row[2]))
    return verdicts, reasons, found


def remaining_ids(verdicts: dict[str, tuple]) -> list[str]:
    """The subsystems left after the merges: a merged one drops out, a split one adds its parts."""
    out: list[str] = []
    for sid, (kind, arg) in verdicts.items():
        if kind == "keep":
            out.append(sid)
        elif kind == "split":
            out.extend(arg)
    return out


def check_decomposition(
    text: str, subsystems, items, cap: int, cap_in_limits: int
) -> dict[str, str]:
    verdicts, reasons, found = read_verdicts(text)
    if "DEC-subsystem-table-missing" in found:
        return found
    for sid in subsystems:
        if sid not in verdicts:
            found[f"DEC-missing:{sid}"] = f"the subsystem table has no row for {sid}"
    for sid in verdicts:
        if sid not in subsystems:
            found[f"DEC-unknown-subsystem:{sid}"] = (
                f"{sid} is not a subsystem of the mission"
            )
    for sid, (kind, arg) in verdicts.items():
        if kind == "merge":
            if arg not in subsystems:
                found[f"DEC-merge-target-missing:{sid}"] = (
                    f"{sid} merges into {arg}, which does not exist"
                )
            elif arg == sid or verdicts.get(arg, ("keep",))[0] == "merge":
                found[f"DEC-merge-target-merged:{sid}"] = (
                    f"{sid} merges into {arg}, which is itself merged away"
                )
    for sid, reason in reasons:
        if not norm(reason):
            found[f"DEC-reason-empty:{sid}"] = f"{sid} has no reason"
    remaining = set(remaining_ids(verdicts))
    table = next(
        (
            t
            for t in md_tables(text)
            if norm(t["header"][0]) == "item"
            and any("owner" in norm(h) for h in t["header"])
        ),
        None,
    )
    if table is None:
        found["DEC-item-table-missing"] = "no table `item | owner`"
    else:
        seen: dict[int, list[str]] = {}
        for row in table["rows"]:
            num = re.search(r"\d+", row[0])
            if num:
                seen.setdefault(int(num.group()), []).append(
                    row[-1] if len(row) > 1 else ""
                )
        for n in items:
            owners = seen.get(n, [])
            if not owners:
                found[f"DEC-item-missing:{n}"] = f"item {n} has no row"
                continue
            if len(owners) > 1:
                found[f"DEC-item-duplicate:{n}"] = f"item {n} has {len(owners)} rows"
            cell = " ".join(owners)
            # an owner is a remaining id as a whole word (so a split part such as S3a reads), or any S<n>[letters]
            ids = set(re.findall(r"\bS\d+[a-z]*\b", cell)) | {
                r for r in remaining if re.search(rf"(?<!\w){re.escape(r)}(?!\w)", cell)
            }
            if len(ids) != 1:
                found[f"DEC-item-owner-count:{n}"] = (
                    f"item {n} names {len(ids)} owners ({sorted(ids)}), not one"
                )
            elif not ids <= remaining:
                found[f"DEC-item-owner-unknown:{n}"] = (
                    f"item {n} is owned by {sorted(ids)}, not a remaining subsystem"
                )
    body = section_body(text, lambda t: "active pm" in norm(t))
    if body is None:
        found["DEC-active-pm-missing"] = "no 'Active PM count' section"
    else:
        m = re.search(r"(\d+)\s+of\s+(\d+)", body)
        if m is None or "pm_sessions" not in body:
            found["DEC-active-pm-missing"] = (
                "the Active PM count section has no '<N> of <pm_sessions>'"
            )
        else:
            if int(m.group(2)) != cap_in_limits:
                found["DEC-pm-cap-mismatch"] = (
                    f"states a cap of {m.group(2)}, ops/limits.yaml has {cap_in_limits}"
                )
            if int(m.group(1)) > cap:
                found["DEC-active-pm-over-cap"] = (
                    f"{m.group(1)} active PMs exceed pm_sessions {cap}"
                )
    return found


DECOMP_PLANTED = [
    ("decomp-missing-subsystem.md", "DEC-missing:S7"),
    ("decomp-merge-into-nonexistent.md", "DEC-merge-target-missing:S10"),
    ("decomp-item-two-owners.md", "DEC-item-owner-count:2"),
]


def run_decomp_fixture(name: str) -> dict[str, str]:
    return check_decomposition(
        fixture_text(name),
        [f"S{i}" for i in range(1, 11)],
        FIXTURE_ITEMS,
        FIXTURE_CAP,
        FIXTURE_CAP,
    )


def test_decomposition_document_passes_form():
    text = require(DESIGN / "decomposition.md")
    found = check_decomposition(
        text, mission_subsystems(), LISTED_ITEMS, pm_sessions_cap(), pm_sessions_cap()
    )
    assert found == {}, found


def test_decomposition_good_fixture_passes():
    assert run_decomp_fixture("decomp-good.md") == {}


@pytest.mark.parametrize(
    ("name", "code"), DECOMP_PLANTED, ids=[p[0] for p in DECOMP_PLANTED]
)
def test_decomposition_planted_fixture_is_refused_with_its_named_message(name, code):
    found = run_decomp_fixture(name)
    assert set(found) == {code}, found
    assert found[code]


def test_decomposition_merged_subsystem_drops_out_and_split_adds_its_parts():
    verdicts, _, found = read_verdicts(fixture_text("decomp-merge-split.md"))
    assert found == {}
    assert sorted(remaining_ids(verdicts)) == sorted(
        ["S1", "S2", "S3a", "S3b", "S4", "S5", "S6", "S7", "S9"]
    )
    assert run_decomp_fixture("decomp-merge-split.md") == {}


def test_decomposition_item_owned_by_a_merged_away_subsystem_is_refused():
    text = mutated(fixture_text("decomp-merge-split.md"), "| 6 | S9 |", "| 6 | S8 |")
    found = run_decomp_fixture_text(text)
    assert set(found) == {"DEC-item-owner-unknown:6"}, found


def test_decomposition_active_pm_count_over_the_cap_is_refused():
    text = mutated(fixture_text("decomp-good.md"), "5 of 6", "7 of 6")
    assert set(run_decomp_fixture_text(text)) == {"DEC-active-pm-over-cap"}


def test_decomposition_cap_must_equal_the_limits_file():
    found = check_decomposition(
        fixture_text("decomp-good.md"),
        [f"S{i}" for i in range(1, 11)],
        FIXTURE_ITEMS,
        FIXTURE_CAP,
        FIXTURE_CAP + 1,
    )
    assert set(found) == {"DEC-pm-cap-mismatch"}


def run_decomp_fixture_text(text: str) -> dict[str, str]:
    return check_decomposition(
        text, [f"S{i}" for i in range(1, 11)], FIXTURE_ITEMS, FIXTURE_CAP, FIXTURE_CAP
    )


# --------------------------------------------------------------------- R4: LD1

TITLE_KEYS = {
    "fake-passthrough": "a fake lean emitter's verdict passes through rust unchanged",
    "no-rust-parse": "no rust crate parses status text",
    "llm-claim": "an llm's text claiming a proof is never reported as a status",
    "floor-aggregation": "aggregation up the levels never drops a floor item",
    "no-result-render": "no_result is never rendered as a status, as not proved or as failed",
    "unparseable-record": "an unparseable record yields no_result, never unconfirmed or confirmed",
    "rust-reader-no-result": "a rust reader's no_result for an unparseable record file is never a status",
    "schema-failure": (
        "on a schema failure rust emits only no_result, never a status, a partial status or unknown, "
        "and never for a reply that passes the schema"
    ),
    "fake-is-input": (
        "a fake's verdict is test input and no contract test with a fake is evidence that a status "
        "came from lean"
    ),
}
FLOOR_KINDS = (
    "sorry",
    "axiom",
    "partial def",
    "implemented_by",
    "extern",
    "opaque",
    "native_decide",
)
RUST_OPERATIONS = ("compare", "classify", "aggregate", "default", "parse")
CAUSES = ("timeout", "crash", "malformed", "unparseable input")
# The phrase lists of the forbidden renderings of no_result (kept here, as for LD2's client phrases).
RENDER_FORBIDDEN = (
    r"(?:failed|unproved|not proved|unconfirmed|confirmed|unknown|proved|a status)"
)
RENDER_TABLE_FORBIDDEN = re.compile(
    r"\b(failed|unproved|not proved|unconfirmed|confirmed|unknown|proved)\b"
)
RENDER_RULE = re.compile(
    r"no_result\b.*\b(render\w*|shown|show\w*|display\w*|mapped?|maps|reported|reads?|treated|presented|labell?ed)\b"
    rf".*\b(as|to)\s+{RENDER_FORBIDDEN}"
)
# Deciding verbs only (listed in the module docstring). Relaying verbs (returns, reports, produces, relays, passes,
# stores, routes) are deliberately absent: "the transport returns the status unchanged" is correct relay wording.
VERB = r"(?:emits?|writes?|sets?|assigns?|computes?|derives?|decides?|classif(?:y|ies)|aggregates?|defaults?(?: to)?)"
OBJ = r"(?:an?\s+|the\s+)?(?:(?:partial|default)\s+)?"
RUST_ACTOR = re.compile(r"\b(rust|transport|worker|orchestration|relay)\b")
# The object follows the verb directly ("writes unknown") or after "as", "to" or "into" ("classifies the claim as
# unconfirmed"); the relaying sentences (forwards, passes through, hands to, returns, reports) have no deciding verb.
AS_TO = r"[^.;]*?\b(?:as|to|into)\s+"
RUST_WRITES_UNKNOWN = re.compile(
    rf"\b{VERB}\b(?:\s+{OBJ}|{AS_TO}{OBJ})(unknown|unconfirmed|validation status)\b"
)
RUST_EMITS_STATUS = re.compile(rf"\b{VERB}\b(?:\s+{OBJ}|{AS_TO}{OBJ})status\b")
ACTOR = re.compile(
    r"\b(lean library|rust reader|lean reader|reader|transport|rust|worker|s7|s8)\b"
)
# Who may emit no_result for a file that cannot be parsed: the reader that fails to parse it (S7's Rust reader,
# S8's Lean reader). The transport, the worker and plain Rust may only relay it.
PARSE_EMITTERS = {"lean library", "rust reader", "lean reader", "reader", "s7", "s8"}
PARSE_FAIL = re.compile(
    r"cannot (?:be )?pars|can't (?:be )?pars|unparseable|fails? to pars|malformed (?:record|request)"
)
EMIT_VERB = re.compile(r"\b(emits?|yields?|produces?|writes?|returns?)\b")
# In a sentence about an unparseable file, a reader or Rust actor may not yield a status, unknown, unconfirmed or
# confirmed (the verbs here are wider than VERB because the context is narrow).
PC_VERB = (
    r"(?:yields?|emits?|writes?|returns?|produces?|gives?|reports?|sets?|classif(?:y|ies)|marks?|labels?|treats?|"
    r"maps?|turns?|concludes?|assigns?|computes?|decides?|defaults?(?: to)?)"
)
PC_OBJECT = r"(status|unconfirmed|confirmed|unknown)\b"
READER_STATUS = re.compile(rf"\b{PC_VERB}\b(?:\s+{OBJ}|{AS_TO}{OBJ}){PC_OBJECT}")
PC_ACTOR = re.compile(r"\b(rust|transport|worker|orchestration|relay|reader|s7|s8)\b")


def check_ld1(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    body = ld_body(text, 1)
    if body is None:
        return {"LD1-section-missing": "no heading LD1"}
    subs = subsections(body)
    check_subsections("LD1", subs, found)
    decision = norm(subs["Decision"] or "")
    for tok in ("status", "floor item", "label", "validation status"):
        if tok not in decision:
            found[f"LD1-typed-field:{tok}"] = (
                f"the Decision does not name the typed field {tok!r}"
            )
    if (
        "no_result" not in decision
        or "outside the status set" not in decision
        or any(c not in decision for c in CAUSES)
    ):
        found["LD1-no-result-variant"] = (
            "the Decision has no `no_result` variant outside the status set with a cause (timeout, crash, malformed reply)"
        )
    if "lean library" not in decision or not re.search(r"\bs2\b", decision):
        found["LD1-owner"] = (
            "the Decision does not say that one Lean library, owned by S2, computes status"
        )
    for op in RUST_OPERATIONS:
        if op not in decision:
            found["LD1-rust-operations"] = (
                f"the Decision does not list {op!r} among what Rust may not do"
            )
    if not re.search(r"schema[^.;]*library's own", decision):
        found["LD1-schema-not-librarys-own"] = (
            "the Decision does not say that the schema Rust checks a reply against is the library's own"
        )
    negative = subs["Negative tests for the contracts"] or ""
    nt = norm(negative)
    for key, title in TITLE_KEYS.items():
        if title not in nt:
            found[f"LD1-negative-test-missing:{key}"] = (
                f"the negative test {title!r} is not present"
            )
    agg = next(
        (i for i in list_items(negative) if "drops a floor item" in norm(i)), None
    )
    if agg is not None:
        for kind in FLOOR_KINDS:
            if kind not in norm(agg):
                found[f"LD1-floor-kind-missing:{kind}"] = (
                    f"the aggregation test has no planted {kind}"
                )
    # Who writes unknown, unconfirmed or a status: read the sentences that state the decision and its guarantees.
    scan = "\n".join(
        subs[s] or ""
        for s in ("Decision", "Guarantees", "Negative tests for the contracts")
    )
    for sent in sentences(scan):
        n = norm(sent)
        if negated(sent):
            continue
        if PARSE_FAIL.search(n):
            # a sentence about an unparseable file: a reader or Rust actor may not yield a status or unconfirmed
            if PC_ACTOR.search(n) and READER_STATUS.search(n):
                found["LD1-rust-reader-status"] = (
                    f"a reader or Rust actor yields a status, unknown, unconfirmed or confirmed for an unparseable file: {sent.strip()!r}"
                )
            continue
        if not RUST_ACTOR.search(n):
            continue
        if RUST_WRITES_UNKNOWN.search(n):
            found["LD1-rust-writes-unknown-or-unconfirmed"] = (
                f"Rust is given unknown or unconfirmed: {sent.strip()!r}"
            )
        if RUST_EMITS_STATUS.search(n):
            found["LD1-rust-emits-status"] = f"Rust is given a status: {sent.strip()!r}"
    # How no_result may be rendered: a table row or a rule sentence that maps it to a status word.
    for row in (r for t in md_tables(body) for r in t["rows"]):
        if norm(row[0]).strip() in ("no_result", "no result"):
            for cell in row[1:]:
                if not negated(cell) and RENDER_TABLE_FORBIDDEN.search(norm(cell)):
                    found["LD1-no-result-rendered-as-status"] = (
                        f"no_result is rendered as {cell!r}"
                    )
    for sent in sentences(body):
        if "|" in sent or negated(sent):
            continue
        if RENDER_RULE.search(norm(sent)):
            found["LD1-no-result-rendered-as-status"] = (
                f"no_result is rendered as a status: {sent.strip()!r}"
            )
    # Who emits no_result for what cannot be parsed: the Lean library for a typed request, the reader that fails
    # to parse a record file (S7's Rust reader, S8's Lean reader); never the transport, the worker or plain Rust.
    reader_emits = False
    library_emits = False
    for sent in sentences(body):
        n = norm(sent)
        m = PARSE_FAIL.search(n)
        emits = re.search(r"\bemit\w*", n) and "no_result" in n
        if m and emits and re.search(r"\b(s7|s8|reader)\b", n):
            reader_emits = True
        if emits and "lean library" in n and "typed request" in n and "pars" in n:
            library_emits = True
        if m and not negated(sent):
            actors = [a for a in ACTOR.finditer(n) if a.start() < m.start()]
            if (
                actors
                and actors[-1].group(1) not in PARSE_EMITTERS
                and EMIT_VERB.search(n[actors[-1].end() : m.start()])
            ):
                found["LD1-unparseable-emitter"] = (
                    f"the transport, the worker or Rust is named as emitter: {sent.strip()!r}"
                )
    if not reader_emits:
        found["LD1-unparseable-emitter"] = (
            "no sentence says which reader emits no_result for an unparseable record file"
        )
    if not library_emits:
        found["LD1-unparseable-emitter"] = (
            "no sentence says the Lean library emits no_result for a typed request it cannot parse"
        )
    return found


LD1_PLANTED = [
    ("ld1-empty-does-not-guarantee.md", "LD1-subheading-empty:Does not guarantee"),
    ("ld1-missing-negative-test.md", "LD1-negative-test-missing:no-rust-parse"),
    ("ld1-rust-writes-unknown.md", "LD1-rust-writes-unknown-or-unconfirmed"),
    ("ld1-no-no-result-variant.md", "LD1-no-result-variant"),
    ("ld1-no-result-rendered-failed.md", "LD1-no-result-rendered-as-status"),
    ("ld1-no-result-rendered-unconfirmed.md", "LD1-no-result-rendered-as-status"),
    ("ld1-transport-emits-unparseable.md", "LD1-unparseable-emitter"),
    ("ld1-rust-status-on-schema-failure.md", "LD1-rust-emits-status"),
    ("ld1-rust-reader-status-on-unparseable.md", "LD1-rust-reader-status"),
]


def test_LD1_document_passes_form():
    found = check_ld1(require(DESIGN / "logical-decisions.md"))
    assert found == {}, found


def test_LD1_good_fixture_passes():
    assert check_ld1(fixture_text("ld1-good.md")) == {}


@pytest.mark.parametrize(("name", "code"), LD1_PLANTED, ids=[p[0] for p in LD1_PLANTED])
def test_LD1_planted_fixture_is_refused_with_its_named_message(name, code):
    found = check_ld1(fixture_text(name))
    assert set(found) == {code}, found
    assert found[code]


LD1_MUTATIONS = [
    (
        "a floor kind missing from the aggregation test",
        "`native_decide`",
        "`opaque`",
        "LD1-floor-kind-missing:native_decide",
    ),
    (
        "the fake-is-input title missing",
        "A fake's verdict is test input",
        "A verdict is a fact",
        "LD1-negative-test-missing:fake-is-input",
    ),
    (
        "the schema-failure title missing",
        "and never for a reply that passes the schema",
        "",
        "LD1-negative-test-missing:schema-failure",
    ),
    (
        "the validation status not a typed field",
        "audit and validation status",
        "audit",
        "LD1-typed-field:validation status",
    ),
    (
        "the schema Rust checks is no longer the library's own",
        "is the library's own",
        "is Rust's own",
        "LD1-schema-not-librarys-own",
    ),
    (
        "the worker classifies the claim as unconfirmed",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- The worker classifies the claim as unconfirmed.",
        "LD1-rust-writes-unknown-or-unconfirmed",
    ),
    (
        "the worker classifies the claim as unknown",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- The worker classifies the claim as unknown.",
        "LD1-rust-writes-unknown-or-unconfirmed",
    ),
    (
        "Rust classifies each declaration as unconfirmed",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- Rust classifies each declaration as unconfirmed.",
        "LD1-rust-writes-unknown-or-unconfirmed",
    ),
    (
        "Rust classifies each declaration as a status of its own",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- Rust classifies each declaration as a status of its own.",
        "LD1-rust-emits-status",
    ),
    (
        "(c) the Lean library's typed-request clause removed",
        "The Lean library emits `no_result` for a typed request it cannot parse. ",
        "",
        "LD1-unparseable-emitter",
    ),
    (
        "(d) the transport emits no_result for a file it cannot parse",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- The transport emits `no_result` for a record file it cannot parse.",
        "LD1-unparseable-emitter",
    ),
    (
        "(e) the reader classifies an unparseable file as unconfirmed",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- The Rust reader classifies a record file it cannot parse as unconfirmed.",
        "LD1-rust-reader-status",
    ),
    (
        "(f) S7's Rust reader emits a status for a file it cannot parse",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- S7's Rust reader emits a status for a record file it cannot parse.",
        "LD1-rust-reader-status",
    ),
    (
        "(g) the reader's-no_result title missing",
        '- "a Rust reader\'s no_result for an unparseable record file is never a status".\n',
        "",
        "LD1-negative-test-missing:rust-reader-no-result",
    ),
    (
        "(h) a worker emits no_result for a record it cannot be parsed",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- The worker emits `no_result` for a record file that cannot be parsed.",
        "LD1-unparseable-emitter",
    ),
]


@pytest.mark.parametrize(
    ("why", "old", "new", "code"), LD1_MUTATIONS, ids=[m[0] for m in LD1_MUTATIONS]
)
def test_LD1_run_time_mutations_of_the_good_fixture_are_refused(why, old, new, code):
    found = check_ld1(mutated(fixture_text("ld1-good.md"), old, new))
    assert code in found, found


def test_LD1_no_sentence_naming_a_reader_as_the_emitter_for_an_unparseable_file_is_refused():
    text = mutated(
        fixture_text("ld1-good.md"),
        "S7's Rust reader and S8's Lean reader each emit `no_result`, with cause unparseable input, for a record file they cannot parse; the transport and the verify output only relay it. ",
        "",
    )
    text = mutated(
        text,
        "emitted by whichever reader fails to parse it (S7's Rust reader or S8's Lean reader) and relayed unchanged",
        "relayed unchanged",
    )
    assert "LD1-unparseable-emitter" in check_ld1(text)


# ------------------------------------------------ R4: LD1's `export_check` and its caption (the follow-up tests)
#
# Where each check reads (the sentence-level regexes are those of check_ld1). The audit part, the caption, the surface
# rule, the not-run case and the cause list are read in LD1's Decision subsection only: the Does not guarantee and
# Guarantees text must not keep a rule alive once the Decision has lost it. That `export_check` is a required field
# and that an absent one is a malformed reply are read in the whole document, because the ruling's home is open
# point 22. The scan for a Rust-side actor that handles `export_check` or the caption reads LD1's whole body.
#
# Known limits, stated once for all of them. They prove FORM (the sentence is there and says it, or a sentence says
# the forbidden thing); they cannot prove that a contract or a crate obeys it (S1's and S2's contract tests do, with a
# fake that emits `export_check` and the caption). The forbidden-handler scan uses a fixed list of actors and verbs,
# so a phrasing outside the lists passes. It also skips, by design: a negated sentence (any of never, not, no, cannot,
# without, refuse ...; so "No check stops the worker from comparing it" is skipped, and so is a sentence that holds a
# prohibition and a permission together), a table row (a line with `|`), and nothing else; a passive sentence ("it is
# compared by the worker") has no verb directly after an actor in the form the regex reads, but the regex reads any
# verb before the object, so it is flagged only when an actor word appears anywhere in the same sentence. A sentence is
# judged alone: a prohibition in one sentence and its exception in the next are not joined. Open points outside LD1 are
# not scanned for handlers: scanning them was tried and is recorded in the delivery report. The trust reviewer's
# reading of the text is the content check.


# Actors that are Rust or Rust-side (the surface included): none may handle `export_check` or the caption.
XC_ACTOR = re.compile(
    r"\b(rust|transport|worker|orchestrat(?:or|ors|ion)|relay|surface|reader|renderer)\b"
)
XC_VERB = (
    r"(?:compar\w*|fills?(?: in)?|filling|derives?|defaults?(?: to)?|chooses?|decides?|computes?|writes?|"
    r"sets?|assigns?|parses?|reads?|infers?|synthesi[sz]es?|adds?|emits?|classif(?:y|ies)|aggregates?|treats?|judges?|interprets?)"
)
XC_OBJECT = re.compile(rf"\b{XC_VERB}\b[^.;]*\b(?:export_check|caption)\b")


def check_ld1_export(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    body = ld_body(text, 1)
    if body is None:
        return {"LD1-section-missing": "no heading LD1"}
    body_sentences = [
        norm(s) for s in sentences(decision_of(text))
    ]  # the Decision only
    all_sentences = [(s, norm(s)) for s in sentences(text)]  # the whole document
    # `export_check` is named as a part of the label's audit part.
    if not any(
        "label" in n and re.search(r"\baudit\b[^.;]*export_check", n)
        for n in body_sentences
    ):
        found["LD1X-not-in-audit-part"] = (
            "no sentence of LD1 names `export_check` as a part of the label's audit part"
        )
    # ... and is a required field: an absent one is a malformed reply, which gives no_result.
    required = any(
        re.search(r"export_check is a required field of the label", n)
        for _, n in all_sentences
    )
    absent = any(
        re.search(r"an absent one is a malformed reply[^.;]*no_result", n)
        for _, n in all_sentences
    )
    if not (required and absent):
        found["LD1X-not-required"] = (
            "the document does not say that `export_check` is a required field of the label's schema "
            "and that an absent one is a malformed reply giving `no_result`"
        )
    # The caption: the library emits it for any value but `accepted`.
    if not any(
        "not confirmed by the export route" in n
        and re.search(r"library emits for any value but accepted", n)
        for n in body_sentences
    ):
        found["LD1X-caption-not-library-emitted"] = (
            "no sentence says the library emits the caption 'not confirmed by the export route' "
            "for any value but `accepted`"
        )
    # A surface never fills in an absent `export_check`.
    if not any(
        re.search(
            r"surface never (?:fills? in|derives?|defaults?)[^.;]*export_check", n
        )
        for n in body_sentences
    ):
        found["LD1X-surface-fills-in"] = (
            "no sentence says a surface never fills in an absent `export_check`"
        )
    # The interactive path before the route has run.
    if not any(
        re.search(
            r"before the route has run[^.;]*export_check is no_result with cause not run",
            n,
        )
        for n in body_sentences
    ):
        found["LD1X-not-run"] = (
            "no sentence says that before the route has run `export_check` is `no_result` with cause 'not run'"
        )
    # The closed cause list of no_result.
    cause_list = ("timeout", "crash", "malformed reply", "unparseable input")
    if not any(
        "no_result" in n
        and re.search(r"cause: ", n)
        and all(c in n for c in cause_list)
        and "untrusted channel" in n
        and re.search(r"for export_check only,? not run", n)
        for n in body_sentences
    ):
        found["LD1X-cause-list"] = (
            "no sentence lists the `no_result` causes timeout, crash, malformed reply, unparseable input, "
            "untrusted channel and, for `export_check` only, not run"
        )
    # No Rust actor compares, fills in, derives, defaults or parses `export_check` or writes the caption.
    for sent in sentences(body):
        n = norm(sent)
        if negated(sent) or "|" in sent:
            continue
        if XC_ACTOR.search(n) and XC_OBJECT.search(n):
            found["LD1X-rust-handles-export-check"] = (
                f"a Rust actor or surface handles `export_check` or the caption: {sent.strip()!r}"
            )
    return found


LD1X_PLANTED = [
    (
        "ld1x-rust-compares-export-check.md",
        "LD1X-rust-handles-export-check",
    ),
    (
        "ld1x-orchestrator-compares-export-check.md",
        "LD1X-rust-handles-export-check",
    ),
    (
        "ld1x-worker-treats-absent-export-check.md",
        "LD1X-rust-handles-export-check",
    ),
]


def test_LD1_export_check_document_passes_form():
    found = check_ld1_export(require(DESIGN / "logical-decisions.md"))
    assert found == {}, found


def test_LD1_export_check_good_fixture_passes_both_checks():
    assert check_ld1_export(fixture_text("ld1x-good.md")) == {}
    assert check_ld1(fixture_text("ld1x-good.md")) == {}


@pytest.mark.parametrize(
    ("name", "code"), LD1X_PLANTED, ids=[p[0] for p in LD1X_PLANTED]
)
def test_LD1_export_check_planted_fixture_is_refused_with_its_named_message(name, code):
    found = check_ld1_export(fixture_text(name))
    assert set(found) == {code}, found
    assert found[code]


LD1X_MUTATIONS = [
    (
        "export_check is not part of the label's audit",
        "the audit (pins, axioms, open roads, the floor items beneath and `export_check`)",
        "the audit (pins, axioms, open roads and the floor items beneath)",
        "LD1X-not-in-audit-part",
    ),
    (
        "export_check is optional",
        "is a required field of the label's schema",
        "is an optional field of the label's schema",
        "LD1X-not-required",
    ),
    (
        "an absent export_check is no longer a malformed reply",
        "an absent one is a malformed reply and gives `no_result`",
        "an absent one is read as accepted",
        "LD1X-not-required",
    ),
    (
        "the caption is emitted only for a rejection",
        "for any value but `accepted`",
        "for `rejected` only",
        "LD1X-caption-not-library-emitted",
    ),
    (
        "the caption is no longer the library's",
        "that the library emits for any value but `accepted`",
        "that the surface adds for any value but `accepted`",
        "LD1X-caption-not-library-emitted",
    ),
    (
        "the surface may fill in an absent export_check",
        "a surface never fills in an absent `export_check`",
        "a surface fills in an absent `export_check` as `no_result`",
        "LD1X-surface-fills-in",
    ),
    (
        "Rust derives the caption from export_check",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- The worker derives the caption from `export_check`.",
        "LD1X-rust-handles-export-check",
    ),
    (
        "the surface defaults export_check to accepted",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- The surface defaults `export_check` to `accepted`.",
        "LD1X-rust-handles-export-check",
    ),
    (
        "the reader parses export_check from the route's text",
        "- The transport returns the status to the caller unchanged.",
        "- The transport returns the status to the caller unchanged.\n- The Rust reader parses `export_check` from the route's text.",
        "LD1X-rust-handles-export-check",
    ),
    (
        "the interactive path before the route has run is not no_result",
        'Before the route has run, `export_check` is `no_result` with cause "not run".',
        "Before the route has run, `export_check` is `accepted`.",
        "LD1X-not-run",
    ),
    (
        "the not-run cause is missing",
        '`no_result` with cause "not run"',
        '`no_result` with cause "timeout"',
        "LD1X-not-run",
    ),
    (
        "the cause list lacks untrusted channel",
        "unparseable input, untrusted channel or, for `export_check` only, not run",
        "unparseable input or, for `export_check` only, not run",
        "LD1X-cause-list",
    ),
    (
        "the cause list lacks timeout",
        "`cause`: timeout, crash, malformed reply, unparseable input, untrusted",
        "`cause`: crash, malformed reply, unparseable input, untrusted",
        "LD1X-cause-list",
    ),
    (
        "not run is a cause of every member, not of export_check only",
        "or, for `export_check` only, not run",
        "or not run",
        "LD1X-cause-list",
    ),
]


@pytest.mark.parametrize(
    ("why", "old", "new", "code"), LD1X_MUTATIONS, ids=[m[0] for m in LD1X_MUTATIONS]
)
def test_LD1_export_check_run_time_mutations_of_the_good_fixture_are_refused(
    why, old, new, code
):
    found = check_ld1_export(mutated(fixture_text("ld1x-good.md"), old, new))
    assert code in found, found


def test_LD1_export_check_run_time_mutation_of_the_real_document_is_refused():
    """The same check on the real text, so a later edit of the document that drops the caption rule is caught."""
    text = require(DESIGN / "logical-decisions.md")
    assert "LD1X-caption-not-library-emitted" in check_ld1_export(
        mutated(
            text,
            "that the library emits for any value but",
            "that the surface adds for any value but",
        )
    )


def decision_of(text: str) -> str:
    return subsections(ld_body(text, 1) or "")["Decision"] or ""


def drop_carriers(text: str, scope: str, pattern: str) -> str:
    """The document with every sentence of `scope` ("decision": LD1's Decision subsection only; "document": the whole
    text) that matches `pattern` (on the normalised sentence) removed. Refuses a plant that removes nothing."""
    region = decision_of(text) if scope == "decision" else text
    kept = region
    dropped = [s for s in sentences(region) if re.search(pattern, norm(s))]
    assert dropped, f"no sentence of the {scope} carries {pattern!r}"
    for piece in dropped:
        kept = kept.replace(piece, "", 1)
    return text.replace(region, kept, 1)


# Where each check reads. In the Decision subsection only: the audit part, the caption, the surface rule, the
# not-run case and the cause list (LD1 states them there; the text elsewhere in LD1, the Does not guarantee
# sentences in particular, must not satisfy them). In the whole document: that `export_check` is required and that
# an absent one is a malformed reply, because the ruling's home is open point 22. The forbidden-handler scan reads
# LD1's body.
XC_CARRIERS = [
    ("LD1X-not-in-audit-part", "decision", r"\baudit\b[^.;]*export_check"),
    (
        "LD1X-caption-not-library-emitted",
        "decision",
        r"library emits for any value but accepted",
    ),
    (
        "LD1X-surface-fills-in",
        "decision",
        r"surface never (?:fills? in|derives?|defaults?)[^.;]*export_check",
    ),
    (
        "LD1X-not-run",
        "decision",
        r"before the route has run[^.;]*export_check is no_result with cause not run",
    ),
    ("LD1X-cause-list", "decision", r"untrusted channel"),
    ("LD1X-not-required", "document", r"export_check is a required field of the label"),
    ("LD1X-not-required", "document", r"an absent one is a malformed reply"),
]


@pytest.mark.parametrize(
    ("code", "scope", "pattern"),
    XC_CARRIERS,
    ids=[f"{c}:{p[:28]}" for c, _, p in XC_CARRIERS],
)
def test_LD1_export_check_removing_the_sentence_that_carries_a_rule_from_the_real_document_fails_its_check(
    code, scope, pattern
):
    """No other sentence of the real document may keep the rule alive once the sentence that states it is gone."""
    text = require(DESIGN / "logical-decisions.md")
    assert code in check_ld1_export(drop_carriers(text, scope, pattern))


def test_LD1_export_check_deleting_the_surface_clause_from_the_real_document_is_refused():
    text = require(DESIGN / "logical-decisions.md")
    cut = mutated(text, ", and a surface never fills in an absent `export_check`", "")
    assert "LD1X-surface-fills-in" in check_ld1_export(cut)


def test_LD1_export_check_deleting_the_caption_rule_from_the_real_document_is_refused():
    text = require(DESIGN / "logical-decisions.md")
    cut = mutated(
        text,
        " is a field of the audit part that the library emits for any value but `accepted`",
        " is a field of the audit part",
    )
    assert "LD1X-caption-not-library-emitted" in check_ld1_export(cut)


OUTSIDE_DECISION = [
    (
        "LD1X-surface-fills-in",
        "a surface never fills in an absent `export_check`",
        "A surface never fills in an absent `export_check`.",
    ),
    (
        "LD1X-caption-not-library-emitted",
        "that the library emits for any value but `accepted`",
        "The caption 'not confirmed by the export route' is one that the library emits for any value but `accepted`.",
    ),
    (
        "LD1X-not-run",
        'Before the route has run, `export_check` is `no_result` with cause "not run".',
        'Before the route has run, `export_check` is `no_result` with cause "not run".',
    ),
]


@pytest.mark.parametrize(
    ("code", "cut", "elsewhere"), OUTSIDE_DECISION, ids=[o[0] for o in OUTSIDE_DECISION]
)
def test_LD1_export_check_a_rule_stated_only_outside_the_decision_does_not_keep_its_check_green(
    code, cut, elsewhere
):
    """The rule is cut from the Decision and restated in Does not guarantee; the check must still fail."""
    text = mutated(fixture_text("ld1x-good.md"), cut, "")
    assert code in check_ld1_export(text)  # cut alone is caught
    planted = mutated(
        text,
        "- That the Lean library is correct: a fake's verdict is test input and proves nothing about Lean.",
        "- That the Lean library is correct: a fake's verdict is test input and proves nothing about Lean.\n"
        f"- {elsewhere}",
    )
    assert code in check_ld1_export(planted), (
        f"{code} was satisfied outside the Decision"
    )


def test_LD1_export_check_a_rust_actor_handling_it_in_an_open_point_is_refused():
    text = mutated(
        fixture_text("ld1x-good.md"),
        "so a surface always has a row for it.",
        "so a surface always has a row for it. The worker fills in `accepted` when it is absent.",
    )
    assert "LD1X-rust-handles-export-check" in check_ld1_export(text)


# --------------------------------------------------------------------- R5: LD2

CONFIRM_INPUTS = {
    "reflection id": r"reflection'?s? id",
    "hash": r"\bhash\b",
    "level": r"\blevel\b",
    "responsible agent": r"responsible agent",
}
CONFIRM_REFUSALS = {
    "unknown reflection id": r"unknown reflection id",
    "stale hash": r"no longer match",
    "earlier revision": r"earlier revision",
    "replay": r"\breplay\b",
    "undesignated agent": r"did not name|undesignated|not designated",
    "commit": r"\bcommit\b",
}
# The client-behaviour phrases no Guarantees item may contain.
CLIENT_PHRASES = ("displayed", "shown", "read by", "rendered")
GAPS = {
    "client-alteration": r"presentation|display|unaltered|alter",
    "agent-read": r"responsible agent read",
    "caller-identity": r"caller identity",
    "designation-provenance": r"designation provenance",
    "relay-through-assistant": r"relay through an assistant",
}
ALTERATION = re.compile(r"alter|tamper|paraphras|modif")
CLAIMS_DETECTION = re.compile(
    r"\b(glassbox|the server|the service|server)\b[^.]*\bdetects?\b"
)


def check_ld2(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    body = ld_body(text, 2)
    if body is None:
        return {"LD2-section-missing": "no heading LD2"}
    subs = subsections(body)
    check_subsections("LD2", subs, found)
    decision = norm(subs["Decision"] or "")
    for name, rx in CONFIRM_INPUTS.items():
        if not re.search(rx, decision):
            found[f"LD2-confirm-input-missing:{name}"] = (
                f"the Decision does not name the Confirm's input {name!r}"
            )
    for name, rx in CONFIRM_REFUSALS.items():
        if not re.search(rx, decision):
            found[f"LD2-refusal-missing:{name}"] = (
                f"the Decision does not name the refusal {name!r}"
            )
    guarantees = list_items(subs["Guarantees"])
    gaps = list_items(subs["Does not guarantee"])
    for item in guarantees:
        hit = [p for p in CLIENT_PHRASES if p in norm(item)]
        if hit:
            found["LD2-guarantee-client-phrase"] = (
                f"a Guarantees item rests on client behaviour ({hit}): {item!r}"
            )
    shared = {item_title(i) for i in guarantees} & {item_title(i) for i in gaps}
    if shared - {""}:
        found["LD2-item-in-both-lists"] = (
            f"in both Guarantees and Does not guarantee: {sorted(shared)}"
        )
    for key, rx in GAPS.items():
        if not any(re.search(rx, item_title(i)) for i in gaps):
            found[f"LD2-gap-missing:{key}"] = (
                f"Does not guarantee has no item for the gap {key!r}"
            )
    for item in gaps:
        if "residual" not in norm(item):
            found["LD2-no-residual-check"] = (
                f"a Does not guarantee item names no residual check: {item!r}"
            )
    for sent in sentences(body):
        n = norm(sent)
        # Only glassbox, the server or the service may not claim detection; a later human comparison may.
        if CLAIMS_DETECTION.search(n) and ALTERATION.search(n) and not negated(sent):
            found["LD2-claims-detection"] = (
                f"the record says glassbox detects an altered reflection: {sent.strip()!r}"
            )
    prov = norm(subs["Provisional until"] or "")
    if "wp7b" not in prov or "not measured" not in prov:
        found["LD2-provisional"] = (
            "Provisional until does not name S0/WP7b and the 'not measured' rows"
        )
    return found


LD2_PLANTED = [
    ("ld2-guarantee-client-phrase.md", "LD2-guarantee-client-phrase"),
    ("ld2-item-in-both-lists.md", "LD2-item-in-both-lists"),
    ("ld2-no-residual-check.md", "LD2-no-residual-check"),
    ("ld2-missing-caller-identity.md", "LD2-gap-missing:caller-identity"),
    ("ld2-claims-detection.md", "LD2-claims-detection"),
]


def test_LD2_document_passes_form():
    found = check_ld2(require(DESIGN / "logical-decisions.md"))
    assert found == {}, found


def test_LD2_good_fixture_passes():
    assert check_ld2(fixture_text("ld2-good.md")) == {}


@pytest.mark.parametrize(("name", "code"), LD2_PLANTED, ids=[p[0] for p in LD2_PLANTED])
def test_LD2_planted_fixture_is_refused_with_its_named_message(name, code):
    found = check_ld2(fixture_text(name))
    assert set(found) == {code}, found
    assert found[code]


LD2_MUTATIONS = [
    ("the replay refusal missing", "(replay)", "", "LD2-refusal-missing:replay"),
    (
        "the level input missing",
        "the level, and",
        "and",
        "LD2-confirm-input-missing:level",
    ),
    (
        "the provisional line missing its row note",
        "not measured",
        "unknown",
        "LD2-provisional",
    ),
    (
        "the caller identity gap untitled (its words only in the body)",
        "- Caller identity: plain MCP",
        "- Authentication: caller identity is not checked, plain MCP",
        "LD2-gap-missing:caller-identity",
    ),
]


@pytest.mark.parametrize(
    ("why", "old", "new", "code"), LD2_MUTATIONS, ids=[m[0] for m in LD2_MUTATIONS]
)
def test_LD2_run_time_mutations_of_the_good_fixture_are_refused(why, old, new, code):
    found = check_ld2(mutated(fixture_text("ld2-good.md"), old, new))
    assert code in found, found


# --------------------------------------------------------------------- R6: LD3


class StrictYamlError(ValueError):
    def __init__(self, violations: list[str]):
        self.violations = violations
        super().__init__("; ".join(violations))


_RESOLVER = yaml.resolver.Resolver()


def strict_load(text: str):
    """Load the restricted YAML subset of LD3, or raise StrictYamlError naming every violation.

    Refuses duplicate keys (PyYAML's safe loader alone keeps the last), anchors, aliases, tags (a binary field is a
    tag), flow collections and implicit typing (a plain scalar that resolves to anything but a string: `no`, `1e3`,
    an empty value).
    """
    try:
        events = list(yaml.parse(text, Loader=yaml.SafeLoader))
        root = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError as err:
        raise StrictYamlError([f"not valid YAML: {err}"]) from err
    violations: list[str] = []
    for ev in events:
        if isinstance(ev, yaml.AliasEvent):
            violations.append("alias")
        if getattr(ev, "anchor", None):
            violations.append(f"anchor &{ev.anchor}")
        tag = getattr(ev, "tag", None)
        if tag:
            violations.append(
                "binary field (tag !!binary)"
                if tag.endswith(":binary")
                else f"tag {tag}"
            )
        if (
            isinstance(ev, yaml.MappingStartEvent | yaml.SequenceStartEvent)
            and ev.flow_style
        ):
            violations.append("flow style collection")
        if isinstance(ev, yaml.ScalarEvent) and not tag and ev.implicit[0]:
            resolved = _RESOLVER.resolve(yaml.ScalarNode, ev.value, (True, False))
            if resolved != "tag:yaml.org,2002:str":
                violations.append(
                    f"implicit typing: plain {ev.value!r} reads as {resolved.rsplit(':', 1)[-1]}"
                )
    seen: set[int] = set()

    def walk(node) -> None:
        if node is None or id(node) in seen:
            return
        seen.add(id(node))
        if isinstance(node, yaml.MappingNode):
            keys = [k.value for k, _ in node.value if isinstance(k, yaml.ScalarNode)]
            for k in sorted({k for k in keys if keys.count(k) > 1}):
                violations.append(f"duplicate key {k!r}")
            for k, v in node.value:
                walk(k)
                walk(v)
        elif isinstance(node, yaml.SequenceNode):
            for v in node.value:
                walk(v)

    walk(root)
    if violations:
        raise StrictYamlError(violations)
    return yaml.safe_load(text)


def check_confirm_consistent(confirm: dict) -> dict[str, str]:
    """A Confirm cites a reflection id and hash; the copy stored beside it must carry the same two."""
    found: dict[str, str] = {}
    copy = confirm.get("reflection") or {}
    if confirm.get("hash") != copy.get("hash"):
        found["LD3-hash-mismatch"] = (
            "the Confirm's hash does not match the reflection it cites"
        )
    if confirm.get("reflection_id") != copy.get("id"):
        found["LD3-id-mismatch"] = (
            "the Confirm's reflection id does not match the reflection it cites"
        )
    return found


LINKS_KEYS = ("declarations", "inputs", "reflection_id")
RECORD_KEYS = ("reflection_id", "hash", "reflection", "level", "responsible_agent")
LD3_DECISION_TERMS = {
    "plain-yaml": r"plain yaml",
    "no-database": r"database",
    "anchors": r"anchors?",
    "aliases": r"aliases",
    "tags": r"\btags\b",
    "duplicate-keys": r"duplicate keys?",
    "implicit-typing": r"implicit typing",
    "both-readers": r"both readers",
    "commit-never-confirms": r"commit never writes a confirm",
}


def yaml_examples(body: str) -> dict[str, str]:
    """The fenced yaml blocks of LD3 by the directory their first comment line names."""
    out: dict[str, str] = {}
    for block in re.findall(r"```ya?ml\n(.*?)```", body, flags=re.DOTALL):
        m = re.match(r"#\s*(links|record)/\S+", block)
        if m:
            out[m.group(1)] = block
    return out


def check_ld3(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    body = ld_body(text, 3)
    if body is None:
        return {"LD3-section-missing": "no heading LD3"}
    subs = subsections(body)
    check_subsections("LD3", subs, found)
    decision = norm(subs["Decision"] or "")
    for key, rx in LD3_DECISION_TERMS.items():
        if not re.search(rx, decision):
            found[f"LD3-decision-term-missing:{key}"] = (
                f"the Decision does not say {key!r}"
            )
    examples = yaml_examples(body)
    for directory, keys in (("links", LINKS_KEYS), ("record", RECORD_KEYS)):
        if directory not in examples:
            found[f"LD3-example-missing:{directory}"] = (
                f"no fenced yaml example whose first line is '# {directory}/<name>.yaml'"
            )
            continue
        try:
            data = strict_load(examples[directory])
        except StrictYamlError as err:
            found[f"LD3-example-not-strict:{directory}"] = str(err)
            continue
        if not isinstance(data, dict):
            found[f"LD3-example-not-a-mapping:{directory}"] = (
                f"the {directory}/ example is not a mapping"
            )
            continue
        for k in keys:
            if k not in data:
                found[f"LD3-example-field-missing:{directory}:{k}"] = (
                    f"the {directory}/ example has no field {k!r}"
                )
            if f"`{k}`" not in (subs["Decision"] or ""):
                found[f"LD3-field-not-named:{k}"] = (
                    f"the Decision does not name the field `{k}`"
                )
        if directory == "record":
            found.update(check_confirm_consistent(data))
    gaps = norm(subs["Does not guarantee"] or "")
    if not (re.search(r"forged|hand-written", gaps) and "consistent" in gaps):
        found["LD3-forged-confirm-not-named"] = (
            "Does not guarantee does not name the forged but consistent Confirm"
        )
    if "signature" not in gaps or "git history" not in gaps:
        found["LD3-provenance"] = (
            "Does not guarantee does not say: no signature; the residual is git history"
        )
    nt = norm(subs["Negative tests for the contracts"] or "")
    if "same document" not in nt or "both readers" not in nt:
        found["LD3-same-document-test"] = (
            "the negative tests carry no same-document test in both readers"
        )
    return found


LD3_PLANTED_FILES = [
    ("ld3-duplicate-key.yaml", ["duplicate key 'responsible_agent'"]),
    ("ld3-anchor-alias.yaml", ["anchor", "alias"]),
    ("ld3-tag.yaml", ["tag tag:yaml.org,2002:str"]),
    ("ld3-implicit-typed-agent.yaml", ["implicit typing: plain 'no' reads as bool"]),
    ("ld3-binary-field.yaml", ["binary field"]),
    ("ld3-flow-style.yaml", ["flow style"]),
]


def test_LD3_document_passes_form():
    found = check_ld3(require(DESIGN / "logical-decisions.md"))
    assert found == {}, found


def test_LD3_good_fixture_passes():
    assert check_ld3(fixture_text("ld3-good.md")) == {}


@pytest.mark.parametrize(
    ("name", "needles"), LD3_PLANTED_FILES, ids=[p[0] for p in LD3_PLANTED_FILES]
)
def test_LD3_strict_loader_refuses_planted_file_with_its_named_message(name, needles):
    with pytest.raises(StrictYamlError) as err:
        strict_load(fixture_text(name))
    for needle in needles:
        assert needle in str(err.value), str(err.value)


def test_LD3_safe_loader_alone_accepts_the_duplicate_key_so_the_strict_loader_is_needed():
    data = yaml.safe_load(fixture_text("ld3-duplicate-key.yaml"))
    assert isinstance(data, dict)


def test_LD3_strict_loader_accepts_the_good_record_file():
    data = strict_load(fixture_text("ld3-good-confirm.yaml"))
    assert check_confirm_consistent(data) == {}


def test_LD3_confirm_whose_hash_does_not_match_the_reflection_it_cites_is_refused():
    data = strict_load(fixture_text("ld3-confirm-hash-mismatch.yaml"))
    assert set(check_confirm_consistent(data)) == {"LD3-hash-mismatch"}


LD3_MUTATIONS = [
    (
        "the forged Confirm not named",
        "forged",
        "invented",
        "LD3-forged-confirm-not-named",
    ),
    (
        "the restricted subset's duplicate keys not named",
        "duplicate keys",
        "repeated names",
        "LD3-decision-term-missing:duplicate-keys",
    ),
    ("no same-document test", "same document", "same file", "LD3-same-document-test"),
    (
        "an example field missing",
        'reflection_id: "r-0001"\ndeclarations',
        "declarations",
        "LD3-example-field-missing:links:reflection_id",
    ),
    (
        "an implicit-typed example",
        'responsible_agent: "alice"',
        "responsible_agent: no",
        "LD3-example-not-strict:record",
    ),
]


@pytest.mark.parametrize(
    ("why", "old", "new", "code"), LD3_MUTATIONS, ids=[m[0] for m in LD3_MUTATIONS]
)
def test_LD3_run_time_mutations_of_the_good_fixture_are_refused(why, old, new, code):
    found = check_ld3(mutated(fixture_text("ld3-good.md"), old, new))
    assert code in found, found


# ------------------------------------------------------- R9: the external interfaces

EXTERNAL = {
    "mcp": r"\bmcp\b",
    "repl": r"\brepl\b",
    "lean beam": r"lean beam",
    "language server": r"language server",
    "loogle": r"loogle",
    "git": r"\bgit\b",
    "container boundary": r"container",
    "client matrix": r"client matrix",
}
STATUS_BEARING = ("repl", "lean beam", "language server")
EXT_FIELDS = (
    "provider",
    "adapter owner",
    "adapter capability",
    "pinned version",
    "contract form",
    "fake kind",
    "adapter test",
    "status-bearing",
)


def interface_sections(text: str) -> list[tuple[str, dict[str, str]]]:
    out = []
    for _, _, title in parse_headings(text):
        m = re.match(r"interface:\s*(.+)$", norm_title(title))
        if not m:
            continue
        body = section_body(text, lambda t, title=title: t == title) or ""
        fields: dict[str, str] = {}
        last = None
        for line in body.splitlines():
            line = line.replace("**", "")
            m2 = re.match(r"^\s*[-*]\s+([A-Za-z][A-Za-z \-]*?)\s*:\s*(.*)$", line)
            if m2:
                last = m2.group(1).strip().lower()
                fields[last] = m2.group(2).strip()
            elif last and line.strip() and line[0] in " \t":
                fields[last] += " " + line.strip()
            else:
                last = None
        out.append((m.group(1), fields))
    return out


def check_external(text: str, map_owners: dict[str, str]) -> dict[str, str]:
    found: dict[str, str] = {}
    seen: dict[str, dict[str, str]] = {}
    for name, fields in interface_sections(text):
        key = next((k for k, rx in EXTERNAL.items() if re.search(rx, name)), None)
        if key is None:
            found[f"EXT-unknown-interface:{name.lower()}"] = (
                f"{name!r} is not one of the eight external interfaces"
            )
        elif key in seen:
            found[f"EXT-duplicate-interface:{key}"] = f"{key} has two sections"
        else:
            seen[key] = fields
    for key in EXTERNAL:
        if key not in seen:
            found[f"EXT-missing-interface:{key}"] = f"no section for {key}"
    for key, fields in seen.items():
        for field in EXT_FIELDS:
            if not norm(fields.get(field, "")):
                found[f"EXT-field-missing:{key}:{field}"] = (
                    f"{key}: field {field!r} is absent or empty"
                )
        owner = norm(fields.get("adapter owner", "")).upper()
        cap = norm(fields.get("adapter capability", ""))
        if owner and not re.fullmatch(r"S([1-9]|10)", owner):
            found[f"EXT-adapter-owner-invalid:{key}"] = (
                f"{key}: adapter owner {owner!r} is not S1 to S10"
            )
        elif owner and cap and map_owners.get(cap) != owner:
            found[f"EXT-adapter-owner-mismatch:{key}"] = (
                f"{key}: the capability map names {map_owners.get(cap)!r} as owner of {cap!r}, not {owner!r}"
            )
        sb = norm(fields.get("status-bearing", ""))
        if sb and not sb.startswith(("yes", "no")):
            found[f"EXT-status-bearing-invalid:{key}"] = (
                f"{key}: status-bearing must be yes or no"
            )
        if key in STATUS_BEARING and sb and not sb.startswith("yes"):
            found[f"EXT-status-bearing-not-flagged:{key}"] = (
                f"{key} bears status and must say so"
            )
        adapter = norm(fields.get("adapter test", ""))
        fake = norm(fields.get("fake kind", ""))
        if adapter and (
            adapter == fake
            or "real" not in adapter
            or re.search(r"against (?:the |a )?fake", adapter)
        ):
            found[f"EXT-fake-as-adapter-test:{key}"] = (
                f"{key}: the adapter test is not a run against the real tool"
            )
        elif adapter and "drift" not in adapter:
            found[f"EXT-adapter-test-drift:{key}"] = (
                f"{key}: the adapter test does not name what drift makes it fail"
            )
        if sb.startswith("yes") and not ("sorry" in adapter and "axiom" in adapter):
            found[f"EXT-planted-declarations:{key}"] = (
                f"{key}: the adapter test does not name a planted sorry and a planted axiom"
            )
    wasm = norm(section_body(text, lambda t: "webassembly" in norm(t)) or "")
    if "deferred" not in wasm or "trade study" not in wasm:
        found["EXT-webassembly-deferral"] = (
            "WebAssembly is not recorded as deferred until a trade study finds a case"
        )
    lang = norm(section_body(text, lambda t: "contract language" in norm(t)) or "")
    if "item 15" not in lang or "open" not in lang or "language-neutral" not in lang:
        found["EXT-contract-language-open"] = (
            "the contract language (item 15) is not recorded as open with a language-neutral form"
        )
    return found


EXTERNAL_MAP_STUB = {
    "adapter-mcp": "S1",
    "adapter-repl": "S2",
    "adapter-lean-beam": "S2",
    "adapter-language-server": "S2",
    "adapter-loogle": "S2",
    "adapter-git": "S7",
    "adapter-container": "S1",
    "adapter-client-matrix": "S10",
}


def map_owners() -> dict[str, str]:
    data = yaml.safe_load(require(DESIGN / "capability-map.yaml"))
    return {norm(c["capability"]): c["owner"] for c in data}


def ext_section(name: str) -> str:
    """Start of the good fixture's section for one interface, for the run-time mutations below."""
    return f"## Interface: {name}"


def drop_field(text: str, section: str, field: str) -> str:
    start = text.index(ext_section(section))
    line = re.compile(rf"^- {re.escape(field)}:.*\n", re.MULTILINE)
    m = line.search(text, start)
    assert m, (section, field)
    return text[: m.start()] + text[m.end() :]


def test_external_document_passes_form():
    found = check_external(require(DESIGN / "external-interfaces.md"), map_owners())
    assert found == {}, found


def test_external_good_fixture_passes():
    assert check_external(fixture_text("external-good.md"), EXTERNAL_MAP_STUB) == {}


def test_external_planted_ninth_entry_is_refused():
    text = (
        fixture_text("external-good.md")
        + "\n## Interface: Postgres\n\n- provider: a database\n"
    )
    found = check_external(text, EXTERNAL_MAP_STUB)
    assert set(found) == {"EXT-unknown-interface:postgres"}, found


def test_external_planted_missing_adapter_test_is_refused():
    text = drop_field(fixture_text("external-good.md"), "Loogle", "adapter test")
    found = check_external(text, EXTERNAL_MAP_STUB)
    assert set(found) == {"EXT-field-missing:loogle:adapter test"}, found


def test_external_planted_status_bearing_interface_without_the_two_planted_declarations_is_refused():
    good = fixture_text("external-good.md")
    for old, new in (
        ("a planted `sorry` declaration and", "a planted declaration and"),
        ("a planted user `axiom` declaration", "a planted user declaration"),
    ):
        found = check_external(mutated(good, old, new), EXTERNAL_MAP_STUB)
        assert set(found) == {"EXT-planted-declarations:repl"}, (old, found)


def test_external_planted_fake_standing_in_as_the_adapter_test_is_refused():
    good = fixture_text("external-good.md")
    start = good.index(ext_section("Loogle"))
    m = re.compile(r"^- adapter test:.*\n", re.MULTILINE).search(good, start)
    text = (
        good[: m.start()]
        + "- adapter test: the fake stands in; it runs against the fake\n"
        + good[m.end() :]
    )
    found = check_external(text, EXTERNAL_MAP_STUB)
    assert set(found) == {"EXT-fake-as-adapter-test:loogle"}, found


def test_external_adapter_owner_must_match_the_capability_map():
    owners = dict(EXTERNAL_MAP_STUB, **{"adapter-git": "S3"})
    found = check_external(fixture_text("external-good.md"), owners)
    assert set(found) == {"EXT-adapter-owner-mismatch:git"}, found


def test_external_webassembly_deferral_is_required():
    text = mutated(fixture_text("external-good.md"), "Deferred", "Planned")
    assert set(check_external(text, EXTERNAL_MAP_STUB)) == {"EXT-webassembly-deferral"}


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("stays language-neutral", "stays open"),
        ("item 15", "item 14"),
        ("is open for the trade studies", "is settled"),
    ],
)
def test_external_contract_language_open_rule_refuses_its_mutations(old, new):
    text = mutated(fixture_text("external-good.md"), old, new)
    found = check_external(text, EXTERNAL_MAP_STUB)
    assert set(found) == {"EXT-contract-language-open"}, found


def test_external_missing_interface_is_refused():
    good = fixture_text("external-good.md")
    start = good.index(ext_section("Loogle"))
    end = good.index(ext_section("git"))
    found = check_external(good[:start] + good[end:], EXTERNAL_MAP_STUB)
    assert set(found) == {"EXT-missing-interface:loogle"}, found
