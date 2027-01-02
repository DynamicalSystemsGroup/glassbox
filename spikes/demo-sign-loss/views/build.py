"""THROWAWAY SPIKE (S0/WP23-U6): builds the linked three-worlds page from the committed, validated records (R5, R18).

The page is one self-contained HTML text: inline CSS and JS, no network, no external resource. Every status, label and number on
it comes from the records or from `intent/labels.py`; nothing is retyped here except chrome (headings and explanations with no
number, status or label in them) and the user's own words (`open_record.USER_EXPECTATION`).

- The five statuses are U5's `status.compute_all`; the page only refuses to show green for a status it does not earn
  (`guard_status`, `guard_row`).
- U4's outputs are validated with `provenance.validate_outputs` against the current guarded record and pin before anything
  from them is drawn. A failed validation renders the exploration "not established" with the cause, and plots nothing.
- Selection is one key shared by the worlds (`data-sel`, the key named in the page data); the page script never names a variable.
- The confirmation is never written here: the page shows the command the designated user runs themself.
- Floats are used for drawing only.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import pathlib
import sys
from dataclasses import dataclass
from fractions import Fraction

_SPIKE = pathlib.Path(__file__).resolve().parents[1]
for _p in (_SPIKE, _SPIKE.joinpath("reflect")):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from explore import provenance  # noqa: E402
from intent import choices, labels, status, store  # noqa: E402
from views import open_record  # noqa: E402

SCHEMA = "s0-wp23-views-page-1"
GREEN = {labels.ESTABLISHED, labels.CONFIRMED}
CONFIG = {
    "select_attr": "data-sel",
    "selected_class": "selected",
    "excluded_class": "excluded",
    "on_class": "assumption-on",
    "toggle_id": "assume-toggle",
    "readout_id": "selection-readout",
    "corrected_id": "corrected-claim",
}
# label field -> the reviewers' words (imported, never retyped). A status that carries one of these fields is shown the constant.
CONSTANT_LABELS = {
    "route_b": labels.ROUTE_B,
    "u1_claims": labels.U1_CLAIMS,
    "u3_theorems": labels.U3_THEOREMS,
    "mathlib_row": labels.MATHLIB_ROW,
    "still_trusted": labels.STILL_TRUSTED,
    "route_c": labels.ROUTE_C,
    "simulation": labels.SIMULATION,
    "identity_check": labels.IDENTITY_CHECK,
    "confirm_action": labels.CONFIRM_ACTION,
}
FIELD_AS_CONSTANT = {"evidence_note": "simulation"}  # the rows record's own note is the same words (U5 refuses any other)
SKIPPED_AT_CARD = ("claims[",)  # the refutation wording is shown where the unrestricted claim is, not as a card label
REPLAY_TOOLS = ("leanchecker", "leanchecker-paranoid", "lean4lean")
CONFIRM_COMMAND = (
    "UV_PYTHON_PREFERENCE=only-managed uv run --project spikes/demo-sign-loss python -I "
    "spikes/demo-sign-loss/intent/confirm.py --store <store>"
)
NO_CLAIM_FILE = "made in a process that loaded no claim file"
OPERATOR_INPUTS = (
    "Not bound by this record: the packages directory the reflector reads (the GLASSBOX_PACKAGES_DIR input) and the identity of "
    "the Reflect module are unbound operator inputs, within P2."
)


@dataclass(frozen=True)
class Page:
    html: str
    open: dict
    statuses: list
    data: dict


# ---- small HTML helpers ----------------------------------------------------------------------------------------------


class Raw(str):
    """Markup this module built and escaped itself. Every other `str` given to `el` is text and is escaped there."""


def esc(value) -> Raw:
    return Raw(html.escape(str(value), quote=True))


def text_of(piece) -> str:
    return piece if isinstance(piece, Raw) else html.escape(str(piece), quote=True)


def el(tag: str, *content, cls: str | None = None, **attrs) -> Raw:
    """An element. A plain `str` in `content` is text and is escaped; markup passes only as `Raw` (what `el`, `esc`, `ns`,
    `code` and `label_box` return). Attribute names: `data_x` -> `data-x`, a trailing `_` is dropped; values are escaped."""
    parts = [tag]
    if cls:
        parts.append(f'class="{esc(cls)}"')
    for key, value in attrs.items():
        if value is None or value is False:
            continue
        name = key.rstrip("_").replace("_", "-")
        parts.append(name if value is True else f'{name}="{esc(value)}"')
    head = " ".join(parts)
    if tag in ("input", "meta"):
        return Raw(f"<{head}>")
    return Raw(f"<{head}>{''.join(text_of(c) for c in content)}</{tag}>")


def join(pieces, sep: str = "") -> Raw:
    """Joined markup: each piece is text (escaped) or `Raw`."""
    return Raw(text_of(sep).join(text_of(p) for p in pieces))


def ns(kind: str, text) -> str:
    """Text that belongs to another namespace or is a record's own words, named as such (R18)."""
    return el("span", esc(text), data_ns=kind)


def code(kind: str, text) -> str:
    return el("code", esc(text), data_ns=kind)


def label_box(field: str, text: str, source: str | None = None) -> str:
    return el("div", esc(text), cls="labelbox", data_label=field, data_ns="label", data_source=source)


def state_span(state: str) -> str:
    return el("span", esc(state), cls="state green" if state in GREEN else "state", data_row_state=state)


def cause_line(cause) -> str:
    return el("p", "cause: ", ns("record", cause), cls="cause", data_cause="1")


# ---- guards: a status is green only when its records earn it ------------------------------------------------------


def _down(item: dict, cause: str, to: str = labels.NOT_ESTABLISHED) -> dict:
    item["state"] = to
    item["text"] = to
    item["cause"] = cause
    item.pop("confirmed", None)
    return item


def guard_status(s: dict) -> dict:
    """A status the page may show. An unknown state, an empty text, a success that carries a cause, a confirmation with no
    record, or a failure with no cause is never shown green (a failure with no cause keeps its state and gains the cause that
    none was given)."""
    s = dict(s)
    state = s.get("state")
    if state not in status.STATES:
        return _down(s, f"the status carries the unknown state {state!r}")
    if not isinstance(s.get("text"), str) or not s["text"].strip():
        return _down(s, "the status carries no text")
    if state in (labels.NOT_ESTABLISHED, labels.NO_RESULT):
        if not (isinstance(s.get("cause"), str) and s["cause"].strip()):
            s["cause"] = "the record gave no cause for this state"
    elif state == labels.ESTABLISHED and s.get("cause"):
        return _down(s, f"a status that carries a cause cannot be established: {s['cause']}")
    elif state == labels.CONFIRMED:
        record = s.get("confirmed")
        if not (isinstance(record, dict) and record.get("words") and record.get("timestamp") and record.get("evidence")):
            return _down(s, "a confirmation must carry the words, the time and the evidence links; this one does not")
    if s.get("key") == "formal" and isinstance(s.get("declarations"), list):
        rows = [guard_row(r) for r in s["declarations"]]
        s["declarations"] = rows
        bad = [f"{r.get('name')}: {r.get('cause')}" for r in rows if r.get("state") != labels.ESTABLISHED]
        if state == labels.ESTABLISHED and bad:
            return _down(s, "; ".join(bad))
    return s


def guard_row(row: dict) -> dict:
    """A declaration row is green only when both routes name an accepted result."""
    row = dict(row)
    state = row.get("state")
    if state == labels.ESTABLISHED:
        routes = row.get("routes") or {}
        bad = [f"route ({r}) is {routes.get(r, 'missing')!r}, not accepted" for r in ("a", "b") if routes.get(r) != "accepted"]
        if row.get("cause"):
            bad.append(str(row["cause"]))
        if bad:
            return _down(row, "; ".join(bad))
    elif state in (labels.NOT_ESTABLISHED, labels.NO_RESULT):
        if not (isinstance(row.get("cause"), str) and row["cause"].strip()):
            row["cause"] = "the record gave no cause for this state"
    else:
        return _down(row, f"the row carries the unknown state {state!r}")
    return row


def audit_preconditions(report_path) -> list[str]:
    """A small backstop, read from audit/report.json itself (the full route (b) precondition list lives in U5 only): the report
    names exactly the three replay tools, once each, all accepted. Returns the problems (empty: it does)."""
    try:
        report = json.loads(pathlib.Path(report_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        return [f"audit/report.json is unreadable: {err}"]
    tools = report.get("tools") if isinstance(report, dict) else None
    if not isinstance(tools, list):
        return ["the audit report names no replay tools"]
    names = [t.get("tool") if isinstance(t, dict) else None for t in tools]
    problems = []
    for want in REPLAY_TOOLS:
        if names.count(want) != 1:
            problems.append(f"replay tool {want} appears {names.count(want)} times, not once")
    unknown = [str(n) for n in names if n not in REPLAY_TOOLS]
    if unknown:
        problems.append(f"unknown replay tools: {', '.join(unknown)}")
    rejected = [str(t.get("tool")) for t in tools if isinstance(t, dict) and t.get("result") != "accepted"]
    if rejected:
        problems.append(f"replay tools not accepted: {', '.join(rejected)}")
    return problems


def guard_cross(statuses: list[dict], tool_problems: list[str]) -> list[dict]:
    """Two facts a reader checks by eye. The audit is green only if the report names exactly the three replay tools, each once
    and accepted; formal and every formal (route (b)) row are green only if the audit badge is green."""
    out = [dict(s) for s in statuses]
    audit = next((s for s in out if s["key"] == "audit"), None)
    if audit is not None and tool_problems and audit["state"] == labels.ESTABLISHED:
        _down(audit, "the replay tools in the audit report do not hold (" + "; ".join(tool_problems) + ")")
    audit_green = audit is not None and audit["state"] == labels.ESTABLISHED
    if not audit_green:
        cause = "the export audit is not established" + (f": {audit['cause']}" if audit and audit.get("cause") else "")
        for s in out:
            if s["key"] == "formal":
                if s["state"] == labels.ESTABLISHED:
                    _down(s, cause)
                s["declarations"] = [_down(dict(r), cause) if r.get("state") == labels.ESTABLISHED else dict(r) for r in s.get("declarations", [])]
    return out


# ---- gathering the records -----------------------------------------------------------------------------------------------


def _frac(text) -> Fraction:
    return Fraction(str(text))


def _gap_problems(rows: list[dict]) -> list[str]:
    """The gap expression (0 for x >= 0, -2x for x < 0) against the rows, exactly."""
    out = []
    for r in rows:
        x = _frac(r["input"])
        want = Fraction(0) if x >= 0 else -2 * x
        if _frac(r["gap"]) != want:
            out.append(f"{r['sample_id']}: gap {r['gap']} is not the gap expression at input {r['input']}")
    return out


def _load_explore(explore_out, record_path, pin_path) -> dict:
    try:
        problems = provenance.validate_outputs(explore_out, record_path, pin_path)
    except Exception as err:
        problems = [f"{type(err).__name__}: {err}"]
    out = pathlib.Path(explore_out)
    doc = curve = None
    if not problems:
        try:
            doc = json.loads(out.joinpath("rows.json").read_text(encoding="utf-8"))
            curve = json.loads(out.joinpath("curve.json").read_text(encoding="utf-8"))
            ids = [r["sample_id"] for r in doc["rows"]]
            if len(ids) != len(set(ids)) or not ids:
                problems.append("the sample ids are not unique")
            problems.extend(_gap_problems(doc["rows"]))
        except (OSError, ValueError, KeyError, TypeError) as err:
            problems.append(f"{type(err).__name__}: {err}")
    if problems:
        shown = "; ".join(problems[:3]) + (f" (and {len(problems) - 3} more)" if len(problems) > 3 else "")
        return {"valid": False, "cause": f"explore/out failed validation against the current record and pin: {shown}", "doc": None, "curve": None}
    return {"valid": True, "cause": None, "doc": doc, "curve": curve}


def _try(fn, *args):
    try:
        return fn(*args), None
    except Exception as err:
        return None, f"{type(err).__name__}: {err}"


def collect(root, record_path, pin_path, explore_out, store_dir, checkers, timeout) -> dict:
    paths = status.Paths.under(root, store_dir)
    explore = _load_explore(explore_out, record_path, pin_path)
    statuses = [guard_status(s) for s in status.compute_all(paths, checkers=checkers, timeout=timeout)]
    statuses = guard_cross(statuses, audit_preconditions(paths.report))
    if not explore["valid"]:
        for i, s in enumerate(statuses):
            if s["key"] == "simulation":
                cause = explore["cause"] if s["state"] == labels.ESTABLISHED else f"{s['cause']}; {explore['cause']}"
                statuses[i] = _down(dict(s), cause)
    out = {c: None for c in choices.CHOICES}
    choice_cause = {}
    for name in choices.CHOICES:
        out[name], choice_cause[name] = _try(choices.choose, paths, name)
    claim, claim_cause = _try(choices.current_claim, paths, paths.store)
    role, role_cause = _try(store.designated_role, paths.designated)
    loaded_meta, load_cause = _try(provenance.load_reflection, record_path)
    record = None
    if loaded_meta is not None:
        try:
            record = json.loads(pathlib.Path(record_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            record = None
    links, links_cause = _try(provenance.make_links, record_path, pin_path)
    return {
        "paths": paths,
        "explore": explore,
        "statuses": statuses,
        "choices": out,
        "choice_cause": choice_cause,
        "claim": claim,
        "claim_cause": claim_cause,
        "role": role,
        "role_cause": role_cause,
        "loaded": loaded_meta[0] if loaded_meta else None,
        "load_cause": load_cause,
        "record": record,
        "links": links,
        "links_cause": links_cause,
        "route_c": status.comparator_note(paths),
        "open": open_record.build_open(record_path, pin_path),
    }


# ---- pieces ----------------------------------------------------------------------------------------------------------------


def _record_label(lab: dict) -> str | None:
    """One label a status carries: the reviewers' constant for a constant field, else the record's own words, verbatim."""
    field = FIELD_AS_CONSTANT.get(lab["field"], lab["field"])
    if field in CONSTANT_LABELS:
        return label_box(field, CONSTANT_LABELS[field])
    if any(field.startswith(p) for p in SKIPPED_AT_CARD):
        return None
    return label_box(field, lab["text"], source=lab.get("source"))


def status_card(s: dict, extra: str = "") -> str:
    state = s["state"]
    parts = [
        el("h4", ns("record", s["title"])),
        el("span", esc(state), cls="badge green" if state in GREEN else "badge", data_badge=s["key"], data_state=state),
        el("p", ns("record", s["text"]), cls="statustext"),
    ]
    if s.get("cause"):
        parts.append(cause_line(s["cause"]))
    parts.append(extra)
    seen = set()
    for lab in s.get("labels", []):
        box = _record_label(lab)
        if box is not None and box not in seen:
            seen.add(box)
            parts.append(box)
    return el("article", *parts, cls="status", data_status_card=s["key"], id=f"status-{s['key']}")


def formal_row(row: dict, ident: str | None = None) -> str:
    routes = row.get("routes") or {}
    route_spans = []
    for r in ("a", "b"):
        result = routes.get(r, "missing")
        route_spans.append(el("span", f"route ({r}): ", ns("record", result), cls="route", data_route=r, data_result=result))
    if row.get("text") == labels.REFUTED and row.get("state") == labels.ESTABLISHED:
        said = el("span", esc(labels.REFUTED), cls="refuted", data_label="refuted", data_ns="label")
    else:
        said = ns("record", row.get("text", ""))
    parts = [
        el("h4", code("Lean", row["name"]), " ", state_span(row["state"])),
        el("p", join(route_spans, " · "), cls="routes"),
        el("p", said, cls="said"),
    ]
    if row.get("cause"):
        parts.append(cause_line(row["cause"]))
    for lab in row.get("labels", []):
        if lab["field"] in CONSTANT_LABELS:
            parts.append(label_box(lab["field"], CONSTANT_LABELS[lab["field"]]))
    return el("div", *parts, cls="frow", data_formal_row=row["name"], id=ident or f"frow-{row['name']}")


def _links_cells(links: dict) -> Raw:
    return join(
        (
            el("a", "record", href="../" + links["record_path"]),
            el("a", "pin", href="../" + links["pin_file"]),
            el("a", "pinned source", href=links["declaration_link"]),
        ),
        " ",
    )


def _f(value) -> float:
    return float(_frac(value))


def _num(v: float) -> str:
    return f"{v:.1f}"


def conceptual_figure(rows, curve, control_ids, excluded=frozenset()) -> str:
    width, height, left, right, top = 640, 420, 46, 20, 18
    plot_bottom, line_y = 300, 370
    xs = [_f(r["input"]) for r in rows]
    ys = [_f(r["lhs"]) for r in rows]
    lo_y, hi_y = min(xs + ys + [0.0]), max(xs + ys + [0.0])
    lo_x, hi_x = min(xs), max(xs)

    def px(x):
        return left + (x - lo_x) * (width - left - right) / (hi_x - lo_x)

    def py(y):
        return plot_bottom - (y - lo_y) * (plot_bottom - top) / (hi_y - lo_y)

    parts = [
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="signed number line, result graph and identity diagonal" id="figure-signed">',
        f'<line class="axis" x1="{_num(left)}" y1="{_num(py(0))}" x2="{_num(width - right)}" y2="{_num(py(0))}"/>',
        f'<line class="axis" x1="{_num(px(0))}" y1="{_num(top)}" x2="{_num(px(0))}" y2="{_num(plot_bottom)}"/>',
        f'<line class="axis" x1="{_num(left)}" y1="{_num(line_y)}" x2="{_num(width - right)}" y2="{_num(line_y)}"/>',
        '<polyline class="aid diag" points="' + " ".join(f"{_num(px(x))},{_num(py(x))}" for x in xs) + '"/>',
        '<polyline class="aid vee" points="' + " ".join(f"{_num(px(x))},{_num(py(y))}" for x, y in zip(xs, ys, strict=True)) + '"/>',
    ]
    for tick in range(int(lo_x), int(hi_x) + 1, 4):
        parts.append(f'<text class="tick" x="{_num(px(tick))}" y="{_num(line_y + 18)}" text-anchor="middle">{tick}</text>')
    for r, x, y in zip(rows, xs, ys, strict=True):
        sid = r["sample_id"]
        ctl = " control" if sid in control_ids else ""
        parts.append(
            el(
                "g",
                el("title", esc(f"{sid}: input {r['input']}, left side {r['lhs']}, gap {r['gap']}")),
                el("a", Raw(f'<circle class="pt nl{ctl}" cx="{_num(px(x))}" cy="{_num(line_y)}" r="5"/>'), href=f"#row-{sid}"),
                Raw(f'<circle class="pt vee{ctl}" cx="{_num(px(x))}" cy="{_num(py(y))}" r="4"/>'),
                Raw(f'<circle class="pt diag{ctl}" cx="{_num(px(x))}" cy="{_num(py(x))}" r="3"/>'),
                cls="mark",
                data_sel=sid,
                data_excluded="true" if sid in excluded else None,
                tabindex="0",
                role="button",
            )
        )
    mid = _num(px(0) - 50)
    parts.append(f'<text class="legend vee" x="{mid}" y="30">result (the V)</text>')
    parts.append(f'<text class="legend diag" x="{mid}" y="46">identity diagonal</text>')
    parts.append(f'<text class="legend" x="{_num(left)}" y="{_num(line_y + 38)}">signed number line</text>')
    parts.append("</svg>")
    notes = [curve.get("connecting_lines"), curve.get("identity_diagonal"), curve.get("drawing")]
    return el("div", Raw("".join(str(x) for x in parts)), *[el("p", ns("record", n), cls="note") for n in notes if n], cls="figure")


def area_picture(control: dict, partner: str | None) -> str:
    side = _f(control["nonnegative_square_root"])
    unit = 40.0
    box = side * unit
    x0, y0 = 150.0, 20.0
    parts = [
        f'<svg viewBox="0 0 440 {_num(y0 + box + 60)}" role="img" aria-label="the area shared by two inputs" id="area-picture">',
        f'<rect class="area" x="{_num(x0)}" y="{_num(y0)}" width="{_num(box)}" height="{_num(box)}"/>',
        f'<text class="areatext" x="{_num(x0 + box / 2)}" y="{_num(y0 + box / 2)}" text-anchor="middle">area {esc(control["square"])}</text>',
        f'<text class="tick" x="20" y="{_num(y0 + box / 2)}">from {esc(control["input"])}</text>',
        f'<line class="arrow" x1="70" y1="{_num(y0 + box / 2 - 4)}" x2="{_num(x0 - 4)}" y2="{_num(y0 + box / 2 - 4)}"/>',
    ]
    if partner is not None:
        parts.append(f'<text class="tick" x="{_num(x0 + box + 20)}" y="{_num(y0 + box / 2)}">from {esc(partner)}</text>')
        parts.append(
            f'<line class="arrow" x1="{_num(x0 + box + 16)}" y1="{_num(y0 + box / 2 - 4)}" x2="{_num(x0 + box + 2)}" y2="{_num(y0 + box / 2 - 4)}"/>'
        )
    parts.append(f'<text class="tick" x="{_num(x0 + box / 2)}" y="{_num(y0 + box + 18)}" text-anchor="middle">side {esc(control["nonnegative_square_root"])}</text>')
    parts.append("</svg>")
    caption = (
        f"Squaring sends {control['input']}"
        + (f" and {partner}" if partner is not None else "")
        + f" to the same area {control['square']}. The nonnegative square root of that area is {control['nonnegative_square_root']}, "
        "so the result cannot say which sign you started with."
    )
    return el("div", Raw("".join(str(x) for x in parts)), el("p", caption, cls="note"), cls="figure")


def _partner(rows, control) -> str | None:
    want = -_frac(control["input"])
    for r in rows:
        if _frac(r["input"]) == want:
            return r["input"]
    return None


# ---- the page ------------------------------------------------------------------------------------------------------------


def _not_established(title: str, cause: str, ident: str | None = None) -> str:
    return el(
        "div",
        el("p", el("span", esc(labels.NOT_ESTABLISHED), cls="state"), " ", esc(title)),
        cause_line(cause),
        cls="box notest",
        id=ident,
    )


def _opening(d: dict) -> str:
    o = d["open"]
    parts = [
        el("h2", "The expectation"),
        el("blockquote", esc(o["expectation"]), cls="expectation", data_source="user"),
    ]
    if o.get("control") is None:
        parts.append(_not_established("the signed-input control", o.get("cause", ""), "opening-control"))
    else:
        c = o["control"]
        dl = []
        for key, word in (
            ("input", "input"),
            ("square", "square"),
            ("nonnegative_square_root", "nonnegative square root"),
            ("expected_by_cancellation", "expected by cancellation"),
        ):
            dl.append(el("dt", esc(word)))
            dl.append(el("dd", esc(c[key]), data_value=key))
        parts.append(
            el(
                "div",
                el("p", "The signed-input control, computed exactly (", esc(o["control_kind"]), ") from the reflected expression:"),
                el("dl", *dl, cls="control"),
                el("p", f"Domain: {o['domain']}. No nonnegativity assumption is added.", cls="domain"),
                cls="box",
            )
        )
        auth = o["authoritative"]
        parts.append(
            el(
                "p",
                "Authoritative content: the reflection ",
                code("record", auth["reflection_id"]),
                " of ",
                code("Lean", auth["declaration"]),
                ", ",
                code("SymPy", auth["expression"]),
                ".",
                cls="authoritative",
            )
        )
    n = o["narration"]
    parts.append(
        el(
            "p",
            el("strong", "Supplementary narration (source: ", esc(n["source"]), "): "),
            esc(n["text"]),
            el("span", " " + esc(n["note"]), cls="note"),
            cls="narration",
            data_narration="1",
        )
    )
    unrestricted = next((r for r in (d["by_key"]["formal"].get("declarations") or []) if r["name"] == "unrestricted_false"), None)
    if unrestricted is not None and unrestricted["state"] == labels.ESTABLISHED and unrestricted["text"] == labels.REFUTED:
        verdict = el("span", esc(labels.REFUTED), cls="refuted", data_label="refuted", data_ns="label")
    elif unrestricted is not None:
        verdict = el("span", state_span(unrestricted["state"]), " ", cause_line(unrestricted.get("cause") or ""))
    else:
        verdict = el("span", state_span(labels.NOT_ESTABLISHED), cause_line("the record has no row for the unrestricted claim"))
    parts.append(
        el(
            "p",
            "The expectation as an unrestricted claim, for every real number: ",
            verdict,
            " ",
            el("a", "check reports", href="#frow-unrestricted_false"),
            cls="verdict",
        )
    )
    return el("section", *parts, id="opening")


def _toolbar(d: dict) -> str:
    excluded = d["toggle"]["excluded"]
    claim_cause = d["toggle"].get("cause")
    bits = [
        el(
            "label",
            el("input", type="checkbox", id=CONFIG["toggle_id"], data_assumption=d["toggle"]["assumption"]),
            " assume ",
            el("strong", esc(d["toggle"]["assumption"])),
        ),
        el("span", f"highlights the {len(excluded)} sample points it excludes, in every panel", cls="note"),
        el("output", "no sample selected", id=CONFIG["readout_id"], cls="readout"),
    ]
    if claim_cause:
        bits.append(cause_line(claim_cause))
    return el("header", *bits, id="toolbar")


def _symbolic(d: dict) -> str:
    ex = d["explore"]
    loaded = d["loaded"]
    parts = [el("h2", "Proceptual-symbolic world", id="title-symbolic")]
    if loaded is not None:
        left, right = loaded.relation.lhs, loaded.relation.rhs
        parts.append(
            el(
                "div",
                el("p", "The live relation, unevaluated, as the reflection holds it:"),
                el("pre", esc(str(loaded.relation)), data_ns="SymPy", id="relation"),
                el("p", "left side ", code("SymPy", str(left)), ", right side ", code("SymPy", str(right))),
                cls="box",
            )
        )
    else:
        parts.append(_not_established("the live relation", d["load_cause"] or "the reflection could not be loaded"))
    parts.append(
        el(
            "div",
            el("p", "Absolute value, by cases: |x| = x if 0 ≤ x, and |x| = −x if x < 0."),
            el("p", "Gap from x: 0 for x ≥ 0, and −2x for x < 0" + (" (checked against every row below)." if ex["valid"] else ".")),
            cls="box",
            id="definitions",
        )
    )
    if not ex["valid"]:
        parts.append(_not_established("the exact sample table", ex["cause"], "symbolic-table-note"))
        return el("section", *parts, cls="world", data_world="symbolic", id="world-symbolic")
    doc = ex["doc"]
    counts = doc["counts"]
    note = el(
        "div",
        el("p", f"{doc['population']}: {counts['theorem_agreements']} of {counts['rows']} agree with the relation; "
                f"{counts['negative_inputs_failing_cancellation']} of {counts['negative_inputs']} negative inputs fail cancellation; "
                f"{counts['nonnegative_inputs_satisfying_cancellation']} of {counts['nonnegative_inputs']} nonnegative inputs satisfy it."),
        label_box("simulation", labels.SIMULATION),
        cls="box",
        id="symbolic-table-note",
    )
    cancel = d["choices"]["cancellation"]
    assumed = {r["sample_id"]: r for r in (cancel or {}).get("rows", [])}
    excluded = set(d["toggle"]["excluded"])
    head = el(
        "tr",
        *[el("th", esc(h)) for h in ("sample", "input", "left side", "right side", "gap", "relation", "cancellation")],
        el("th", esc(d["toggle"]["assumption"]), cls="assume-only"),
        el("th", "provenance"),
    )
    body = []
    for r in doc["rows"]:
        sid = r["sample_id"]
        cls_ = assumed.get(sid)
        if cls_ is None:
            cell = "not established: no classification"
        else:
            cell = cls_["status"] + (" (a counterexample to the expectation)" if not cls_["in_domain"] else "")
        body.append(
            el(
                "tr",
                el("td", esc(sid)),
                el("td", esc(r["input"])),
                el("td", esc(r["lhs"])),
                el("td", esc(r["rhs"])),
                el("td", esc(r["gap"])),
                el("td", "agrees" if r["theorem_agrees"] else "differs"),
                el("td", "agrees" if r["expectation_agrees"] else "fails"),
                el("td", esc(cell), cls="assume-only", data_cell="assumed"),
                el("td", _links_cells(r["links"]), cls="prov"),
                id=f"row-{sid}",
                data_sel=sid,
                data_excluded="true" if sid in excluded else None,
                tabindex="0",
            )
        )
    table = el("div", el("table", el("thead", head), el("tbody", *body), id="sample-table"), cls="scroll")
    return el("section", *parts, note, table, cls="world", data_world="symbolic", id="world-symbolic")


def _conceptual(d: dict) -> str:
    ex = d["explore"]
    parts = [
        el("h2", "Conceptual-embodied world", id="title-conceptual"),
        el("p", "Squaring sends opposite signs to one place; a nonnegative square root does not recover which side you came from.", cls="note"),
    ]
    o = d["open"]
    if ex["valid"]:
        doc = ex["doc"]
        control_ids = set()
        if o.get("control"):
            control_ids.add(o["control"]["sample_id"])
            partner = _partner(doc["rows"], o["control"])
            control_ids.update(r["sample_id"] for r in doc["rows"] if partner is not None and r["input"] == partner)
        parts.append(conceptual_figure(doc["rows"], ex["curve"], control_ids, frozenset(d["toggle"]["excluded"])))
    else:
        parts.append(_not_established("the number line and the result graph", ex["cause"]))
    if o.get("control") and ex["valid"]:
        parts.append(area_picture(o["control"], _partner(ex["doc"]["rows"], o["control"])))
    elif o.get("control") is None:
        parts.append(_not_established("the area picture", o.get("cause", "")))
    else:
        parts.append(_not_established("the area picture", ex["cause"]))
    return el("section", *parts, cls="world", data_world="conceptual", id="world-conceptual")


def _formal(d: dict) -> str:
    by_key = d["by_key"]
    record, loaded = d["record"], d["loaded"]
    links = d["links"]
    parts = [el("h2", "Axiomatic-formal world", id="title-formal")]
    if loaded is not None and links is not None:
        variables = ", ".join(str(v) for v in loaded.variables)
        hyps = [str(h) for h in loaded.hypotheses]
        parts.append(
            el(
                "div",
                el("p", "The imported claim is Lean's ", code("Lean", "theorem"), " ", code("Lean", loaded.declaration), ", from the pinned Mathlib."),
                el(
                    "p",
                    f"Explicit domain: every variable ({variables}) ranges over all real numbers, quantifier {loaded.quantifier}; "
                    + ("premises: none." if not hyps else "premises: " + ", ".join(hyps) + "."),
                ),
                el("p", "Relation: ", code("SymPy", str(loaded.relation))),
                el(
                    "p",
                    "Where Lean's proof is: ",
                    el("a", "the claim in the pinned source", href=links["declaration_link"]),
                    " (a plain link you may follow; the page fetches nothing), ",
                    el("a", "the pin file", href="../" + links["pin_file"]),
                    ", ",
                    el("a", "the reflection record", href="../" + links["record_path"]),
                    ".",
                ),
                cls="box",
                id="imported-claim",
            )
        )
    else:
        parts.append(_not_established("the imported claim", d["load_cause"] or d["links_cause"] or "the record could not be read", "imported-claim"))
    parts.append(_reflection_box(d))
    rows = by_key["formal"].get("declarations") or []
    legend = join([ns("record", labels.ROUTE_NAMES[r]) for r in ("a", "b")], " · ")
    frows = [formal_row(r) for r in rows] or [_not_established("the check reports", by_key["formal"].get("cause") or "no declaration rows")]
    parts.append(
        el(
            "div",
            el("h3", "Check reports, each with its route"),
            el("p", "Routes: ", legend, " · (c) the optional comparator trial, below.", cls="note"),
            *frows,
            id="formal-rows",
            cls="box",
        )
    )
    parts.append(
        el("div", el("h3", "The five statuses"), *[status_card(s) for s in d["statuses"]], id="statuses", cls="box")
    )
    parts.append(_corrected(d))
    parts.append(_formal_samples(d))
    return el("section", *parts, cls="world", data_world="formal", id="world-formal")


def _reflection_box(d: dict) -> str:
    record = d["record"]
    if record is None:
        return _not_established("the reflection record", d["load_cause"] or "the record could not be read", "reflection-box")
    pinned = record.get("origin") == "pinned Mathlib" and record.get("loaded_modules_outside_core_mathlib") == ["Reflect"]
    trust = record["trust"]
    shown_trust = trust
    if not pinned and NO_CLAIM_FILE in trust:
        # U2's display rule: "loaded no claim file" is a label only for a pinned origin; otherwise it is not shown
        shown_trust = trust.split(NO_CLAIM_FILE)[0].rstrip("; ")
    items = [
        el("p", "Reflection ", code("record", record["reflection_id"]), f", version {record['reflection_version']}, record hash ", code("record", record["record_sha256"]), "."),
        el("p", "Origin: ", ns("record", record.get("origin")), " (pinned)" if pinned else ""),
        el("p", ns("record", shown_trust), cls="trustnote"),
        "" if pinned else cause_line(f"the origin is {record.get('origin')!r}, not the pinned Mathlib, so the statement that no claim file was loaded is not shown"),
        el("p", esc(OPERATOR_INPUTS), cls="note", data_note="operator-inputs"),
    ]
    for att in record.get("attachments", []):
        items.append(el("p", el("strong", ns("record", att["title"])), ": ", ns("record", att["text"]), cls="attachment"))
    return el("div", el("h3", "The reflection record"), *items, cls="box", id="reflection-box")


def _binding_note(formal: dict) -> str:
    """U10: what "checked by Lean" covers on the corrected claim. Said only when a fresh, accepted binding exists (route (a), one generated
    statement), with the binding record's own limit words verbatim; else the cause is the only thing said (nothing is claimed)."""
    binding = formal.get("binding") or {}
    if formal.get("state") != labels.ESTABLISHED or not binding.get("bound"):
        return ""  # the row above carries its own cause (the status names the failed condition); nothing is claimed here
    limit = next((lab for lab in formal.get("labels", []) if lab.get("field") == "caveat" and lab.get("source") == binding.get("source")), None)
    if limit is None:
        return ""
    return el(
        "div",
        el(
            "p",
            "The binding record states that Lean (route (a), exit code ",
            ns("record", str(binding["exit_code"])),
            ", ",
            ns("record", str(binding["lean_version"])),
            ") accepted this claim's record, compiled to ",
            code("Lean", str(binding["statement"]).split(" := ", 1)[-1]),
            ", against the type of the constant ",
            code("Lean", formal["name"]),
            ". That holds for this one generated text only. Route (b) covers the constant ",
            code("Lean", formal["name"]),
            ", not what this record says.",
            cls="note",
            data_note="corrected-binding",
        ),
        label_box("caveat", limit["text"], source=limit["source"]),
        id="corrected-binding",
    )


def _corrected(d: dict) -> str:
    ch = d["choices"]["cancellation"]
    cause = d["choice_cause"]["cancellation"]
    if ch is None:
        body = _not_established("the corrected claim", cause or "no record")
    else:
        claim = ch["claim"]
        formal = guard_row(ch["formal"])
        audit = d["by_key"]["audit"]
        if audit["state"] != labels.ESTABLISHED:  # this row bypasses guard_cross, so it needs the same audit condition
            formal = _down(dict(formal), f"the export audit is not established: {audit.get('cause') or audit['state']}")
            formal["routes"] = {**(formal.get("routes") or {}), "b": labels.NOT_ESTABLISHED}
        body = el(
            "div",
            el("p", ns("record", ch["text"])),
            el(
                "p",
                f"Corrected claim {claim['claim_id']}, version {claim['claim_version']}; reflection {claim['reflection']['id']}, "
                f"version {claim['reflection']['version']}; assumption {', '.join(claim['assumptions'])}.",
            ),
            el("p", code("SymPy", claim["expression"]), f", premises: {', '.join(claim['hypotheses'])}"),
            formal_row(formal, ident="corrected-frow-" + formal["name"]),
            _binding_note(formal),
            el("p", ns("record", ch["excluded_population"]["note"]), cls="note"),
        )
    return el("div", el("h3", "The corrected claim"), body, cls="box", id=CONFIG["corrected_id"], hidden=True)


def _formal_evidence_note(formal: dict) -> Raw:
    """The one sentence that says Lean checked something. It renders only when the formal status is established; otherwise
    the page says what the status says, with its cause."""
    if formal["state"] == labels.ESTABLISHED:
        return el("p", "Lean checked the claim on route (a) and route (b); the check reports above name each result.", data_note="formal-evidence")
    return el(
        "p",
        el("span", esc(formal["state"]), cls="state"),
        " for the formal statement and proof.",
        cause_line(formal.get("cause") or "no cause given"),
        data_note="formal-evidence",
    )


def _formal_samples(d: dict) -> str:
    ex = d["explore"]
    if not ex["valid"]:
        return el("div", _not_established("the claim at each sample", ex["cause"]), id="formal-samples")
    cancel = d["choices"]["cancellation"]
    assumed = {r["sample_id"]: r for r in (cancel or {}).get("rows", [])}
    excluded = set(d["toggle"]["excluded"])
    items = []
    for r in ex["doc"]["rows"]:
        sid = r["sample_id"]
        cls_ = assumed.get(sid)
        hyp = "not established: no classification" if cls_ is None else ("holds" if cls_["in_domain"] else "fails: out of domain")
        items.append(
            el(
                "li",
                f"{sid}: input {r['input']}; the same claim read at this input; cancellation premise {hyp}",
                data_sel=sid,
                data_excluded="true" if sid in excluded else None,
                tabindex="0",
            )
        )
    return el(
        "div",
        el("h3", "The claim at each sample"),
        el("p", "Each line is the same claim read at one input. It is not separate evidence; the evidence is in the statuses.", cls="note"),
        _formal_evidence_note(d["by_key"]["formal"]),
        el("ul", *items, cls="scroll"),
        cls="box",
        id="formal-samples",
    )


def _audit_rows(d: dict) -> str:
    s = d["by_key"]["audit"]
    rows = (s.get("details") or {}).get("rows")
    if s["state"] != labels.ESTABLISHED:  # a route (b) row is shown as a result only while the audit is established
        return el("div", el("h3", "Audit reports"), _not_established("the export audit rows", s.get("cause") or s["state"]), id="audit-rows", cls="box")
    if not rows:
        return el("div", el("h3", "Audit reports"), _not_established("the export audit rows", s.get("cause") or "the audit record holds no rows"), id="audit-rows", cls="box")
    membership = (s.get("details") or {}).get("membership") or {}
    items = []
    for row in rows:
        mem = membership.get(row["name"], {})
        facts = f"member of the export: {mem.get('member')}; axioms: {', '.join(str(a) for a in mem.get('axioms', []))}; closure size {mem.get('closure_size')}"
        items.append(
            el(
                "div",
                el("h4", code("Lean", row["name"]), " ", ns("record", row["scope"])),
                el("p", "route (b): ", ns("record", row["result"]), cls="route", data_route="b", data_result=row["result"]),
                el("p", ns("Lean", facts), cls="note"),
                *[label_box(lab["field"], CONSTANT_LABELS[lab["field"]]) for lab in row["labels"] if lab["field"] in CONSTANT_LABELS],
                cls="arow",
                data_audit_row=row["name"],
            )
        )
    tools = (s.get("details") or {}).get("tools") or []
    tool_rows = []
    for t in tools if isinstance(tools, list) else []:
        if isinstance(t, dict):
            tool_rows.append(el("li", ns("record", f"{t.get('tool')}: {t.get('result')}, exit code {t.get('exit_code')}, binary {str(t.get('binary_sha256'))[:12]}")))
    return el(
        "div",
        el("h3", "Audit reports"),
        el("ul", *tool_rows, cls="tools") if tool_rows else "",
        *items,
        id="audit-rows",
        cls="box",
    )


def _roundtrip_box(d: dict) -> str:
    s = d["by_key"]["roundtrip"]
    details = s.get("details") or {}
    if not details:
        return el("div", el("h3", "Reflection round trip"), _not_established("the round trip report", s.get("cause") or "no report"), id="roundtrip-box", cls="box")
    rows = [
        el("li", code("Lean", t["name"]), f": route ({t['route']}) ", ns("record", t["result"]), f", exit code {t['exit_code']}")
        for t in details.get("theorems", [])
    ]
    return el(
        "div",
        el("h3", "Reflection round trip"),
        el("p", "Generated reconstruction: ", code("Lean", details.get("generated_statement"))),
        el("ul", *rows),
        label_box("u3_theorems", labels.U3_THEOREMS),
        id="roundtrip-box",
        cls="box",
    )


def _route_c(d: dict) -> str:
    rc = d["route_c"]
    results = [
        el("li", ns("record", r["id"]), " (", ns("record", r["route"]), "): ", ns("record", r["result"]), ", exit code ", ns("record", r["exit_code"]))
        for r in rc.get("results", [])
    ]
    parts = [el("h3", "Route (c): the optional comparator trial"), el("ul", *results) if results else ""]
    if rc.get("cause"):
        parts.append(cause_line(rc["cause"]))
    parts.append(label_box("route_c", labels.ROUTE_C))
    return el("div", *parts, cls="box", id="route-c", data_route="c")


def _intent_state(d: dict) -> str:
    s = d["by_key"]["intent"]
    parts = [el("p", "User intent confirmed: ", el("span", esc(s["state"]), cls="state green" if s["state"] in GREEN else "state"), " ", ns("record", s["text"]))]
    if s.get("cause"):
        parts.append(cause_line(s["cause"]))
    def record_block(h, heading):
        ev = [
            el("li", el("a", esc(e["path"]), href="../" + e["path"]), " sha256 ", code("record", e["sha256"]))
            for e in h.get("evidence", [])
        ]
        return el(
            "div",
            el("p", heading, f" {h.get('file')}, {h.get('timestamp')}"),
            el("blockquote", esc(h.get("words", "")), cls="words"),
            el("p", f"claim {h.get('claim_id')} version {h.get('claim_version')}; reflection {h.get('reflection_id')} version {h.get('reflection_version')}"),
            el("ul", *ev),
            cls="confirmation",
        )

    if s["state"] == labels.CONFIRMED and isinstance(s.get("confirmed"), dict):
        parts.append(record_block(s["confirmed"], "Confirmation"))
    for h in s.get("history", []):
        if not (s.get("confirmed") and h.get("file") == s["confirmed"].get("file")):
            parts.append(record_block(h, "Earlier record (history, kept with its links):"))
    return el("div", *parts, id="intent-state", cls="box")


def _choice(d: dict) -> str:
    ch = d["choices"]
    claim = d["claim"]
    role = d["role"]
    confirm_parts = [el("h3", "Confirm")]
    if claim is not None:
        confirm_parts.append(
            el(
                "p",
                f"Keep the claim as reflected. It would bind claim {claim['claim_id']}, version {claim['claim_version']}, and reflection "
                f"{claim['reflection']['id']}, version {claim['reflection']['version']}"
                + (f", with the assumption {', '.join(claim['assumptions'])}." if claim["assumptions"] else ", with no added assumption."),
            )
        )
    else:
        confirm_parts.append(_not_established("the claim to confirm", d["claim_cause"] or "no claim"))
    confirm_parts += [
        el(
            "p",
            "This page cannot confirm anything and writes nothing. Only the designated user "
            + (f"(the role {role}) " if role else "")
            + "confirms, by running this command themself at a terminal, from the repository root (<store> is a directory they choose):",
        ),
        el("pre", esc(CONFIRM_COMMAND), data_ns="Python"),
        label_box("identity_check", labels.IDENTITY_CHECK),
        label_box("confirm_action", labels.CONFIRM_ACTION),
    ]
    rev = ch["cancellation"]
    if rev is None:
        revise = [_not_established("the cancellation path", d["choice_cause"]["cancellation"] or "no record")]
    else:
        revise = [
            el("p", "The cancellation path: restrict the claim to " + ", ".join(rev["claim"]["assumptions"]) + "."),
            el("p", ns("record", rev["text"])),
        ]
    ref = ch["neither"]
    if ref is None:
        refuse = [_not_established("refusing the reflection", d["choice_cause"]["neither"] or "no record")]
    else:
        gap = ref["gap"]
        where = "" if gap.get("failing_count") is None else f"The gap: the expected cancellation fails at {gap['failing_count']} of {gap['of']} sample points."
        refuse = [
            el("p", "Neither: state ", el("strong", esc(ref["state"])), ". Nothing is recorded as a claim."),
            el("p", ns("record", ref["text"])),
            el("p", esc(where)),
        ]
    return el(
        "section",
        el("h2", "Your choice"),
        el(
            "div",
            el("article", *confirm_parts, cls="choice", id="choice-confirm"),
            el("article", el("h3", "Revise"), *revise, cls="choice", id="choice-revise"),
            el("article", el("h3", "Refuse"), *refuse, cls="choice", id="choice-refuse"),
            cls="choices",
        ),
        _intent_state(d),
        id="choice",
    )


def _page_data(d: dict) -> dict:
    ex = d["explore"]
    cancel = d["choices"]["cancellation"]
    samples = {}
    if ex["valid"]:
        for r in ex["doc"]["rows"]:
            samples[r["sample_id"]] = {"input": r["input"], "links": r["links"], "provenance": r["provenance"]}
    toggle = {"assumption": None, "excluded": [], "claim": None}
    if cancel is not None and ex["valid"]:
        population = cancel["excluded_population"]
        unknown = [i for i in population["sample_ids"] if i not in samples]
        if unknown:
            toggle["cause"] = f"not established: the excluded sample ids {unknown[:3]} are not among the validated rows"
        else:
            toggle = {
                "assumption": population["assumption"],
                "excluded": list(population["sample_ids"]),
                "claim": {"id": cancel["claim"]["claim_id"], "version": cancel["claim"]["claim_version"]},
            }
    elif cancel is not None:
        toggle["assumption"] = cancel["excluded_population"]["assumption"]
        toggle["cause"] = "not established: the exploration outputs did not validate, so no population can be highlighted"
    else:
        toggle["cause"] = "not established: " + (d["choice_cause"]["cancellation"] or "no record of the corrected claim")
    if toggle["assumption"] is None:
        toggle["assumption"] = "assumption"
    return {
        "schema": SCHEMA,
        "selection_key": choices.SELECTION_KEY,
        "config": CONFIG,
        "toggle": toggle,
        "samples": samples,
        "open": d["open"],
    }


def _json_island(obj) -> Raw:
    text = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return Raw(text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


CSS = """
:root { --green:#1e7a3c; --red:#a3261a; --grey:#5a5a5a; --sel:#ffd54a; --ex:#f4c7c3; }
* { box-sizing: border-box; }
body { font: 14px/1.45 system-ui, sans-serif; margin: 0; color: #1c1c1c; background: #fafafa; }
header#toolbar { position: sticky; top: 0; z-index: 5; display: flex; gap: 14px; align-items: center; flex-wrap: wrap; padding: 8px 16px; background: #fff; border-bottom: 2px solid #333; }
main, section#opening, section#choice, section#evidence, h1.title { margin: 12px 16px; }
h1.title { font-size: 22px; }
h2 { font-size: 17px; margin: 0 0 8px; } h3 { font-size: 15px; margin: 8px 0 4px; } h4 { margin: 6px 0 2px; font-size: 14px; }
.worlds { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; align-items: start; }
.world { background: #fff; border: 1px solid #bbb; padding: 10px; max-height: 88vh; overflow: auto; }
.box { border: 1px solid #ccc; padding: 6px 8px; margin: 8px 0; background: #fcfcfc; }
.notest { border-color: var(--red); }
.labelbox { border-left: 4px solid var(--grey); background: #f0f0f0; padding: 4px 8px; margin: 6px 0; font-size: 12px; }
.note { color: var(--grey); font-size: 12px; }
.cause { color: var(--red); margin: 2px 0; }
.badge { display: inline-block; padding: 2px 10px; border-radius: 10px; border: 1px solid var(--grey); background: #eee; font-weight: 600; }
.badge.green, .state.green { background: var(--green); color: #fff; border-color: var(--green); }
.state { font-weight: 600; }
.state.green { padding: 0 6px; border-radius: 6px; }
.refuted { font-weight: 600; color: var(--red); }
blockquote { margin: 6px 0; padding: 4px 10px; border-left: 4px solid #999; background: #f6f6f6; white-space: pre-wrap; }
.expectation { font-size: 16px; }
dl.control { display: grid; grid-template-columns: max-content max-content; gap: 2px 14px; margin: 4px 0; }
dl.control dt { color: var(--grey); } dl.control dd { margin: 0; font-weight: 600; font-family: ui-monospace, monospace; }
table { border-collapse: collapse; width: 100%; font-size: 12px; }
th, td { border: 1px solid #ddd; padding: 2px 4px; text-align: left; } th { background: #eee; position: sticky; top: 0; }
tr[data-sel], li[data-sel] { cursor: pointer; }
.scroll { max-height: 340px; overflow: auto; }
ul.scroll { padding-left: 18px; font-size: 12px; }
.selected { background: var(--sel) !important; outline: 2px solid #b8860b; }
.excluded { background: var(--ex); }
g.mark.selected .pt { stroke: #b8860b; stroke-width: 3; }
g.mark.excluded .pt { stroke: var(--red); stroke-width: 2; }
svg { width: 100%; height: auto; background: #fff; border: 1px solid #ddd; }
.axis { stroke: #888; } .aid { fill: none; stroke-width: 1; } .aid.vee { stroke: #8aa9c9; } .aid.diag { stroke: #aaa; stroke-dasharray: 4 3; }
.pt.nl { fill: #333; } .pt.vee { fill: #1f5fa8; } .pt.diag { fill: #777; } .pt.control { fill: var(--red); }
.tick, .legend { font: 11px sans-serif; fill: #333; } .legend.vee { fill: #1f5fa8; } .legend.diag { fill: #777; }
.area { fill: #cfe3f7; stroke: #1f5fa8; } .areatext { font: 15px sans-serif; } .arrow { stroke: #333; marker-end: none; stroke-width: 2; }
g.mark { cursor: pointer; }
.choices { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.choice { border: 1px solid #999; padding: 8px; background: #fff; }
pre { background: #f0f0f0; padding: 6px; overflow-x: auto; white-space: pre-wrap; }
body:not(.assumption-on) .assume-only { display: none; }
@media (max-width: 1000px) { .worlds, .choices { grid-template-columns: 1fr; } }
"""

JS = """
(function () {
  "use strict";
  var data = JSON.parse(document.getElementById("page-data").textContent);
  var cfg = data.config;
  var attr = cfg.select_attr;
  var targets = document.querySelectorAll("[" + attr + "]");
  var toggle = document.getElementById(cfg.toggle_id);
  var readout = document.getElementById(cfg.readout_id);
  var corrected = document.getElementById(cfg.corrected_id);
  var excluded = Object.create(null);
  data.toggle.excluded.forEach(function (value) { excluded[value] = true; });
  function describe(value) {
    var meta = data.samples[value];
    return data.selection_key + " = " + value + (meta ? " (input " + meta.input + ")" : "");
  }
  function select(value) {
    Array.prototype.forEach.call(targets, function (el) {
      el.classList[el.getAttribute(attr) === value ? "add" : "remove"](cfg.selected_class);
    });
    readout.textContent = describe(value);
  }
  function apply(on) {
    document.body.classList[on ? "add" : "remove"](cfg.on_class);
    Array.prototype.forEach.call(targets, function (el) {
      el.classList[on && excluded[el.getAttribute(attr)] ? "add" : "remove"](cfg.excluded_class);
    });
    if (corrected) {
      if (on) { corrected.removeAttribute("hidden"); } else { corrected.setAttribute("hidden", ""); }
    }
  }
  Array.prototype.forEach.call(targets, function (el) {
    el.addEventListener("click", function (ev) { select(ev.currentTarget.getAttribute(attr)); });
    el.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); select(ev.currentTarget.getAttribute(attr)); }
    });
  });
  toggle.addEventListener("change", function () { apply(toggle.checked); });
  apply(toggle.checked);
})();
"""


def _csp_hash(text: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii") + "'"


def render(d: dict) -> str:
    data = _page_data(d)
    d["toggle"] = data["toggle"]
    d["by_key"] = {s["key"]: s for s in d["statuses"]}
    body = [
        _toolbar(d),
        el("h1", "Where did the sign go?", cls="title"),
        _opening(d),
        el("main", _conceptual(d), _symbolic(d), _formal(d), cls="worlds"),
        el(
            "section",
            el("h2", "Evidence in full"),
            _audit_rows(d),
            _roundtrip_box(d),
            _route_c(d),
            id="evidence",
        ),
        _choice(d),
        el("script", _json_island(data), type="application/json", id="page-data"),
        el("script", Raw(JS), id="page-script"),
    ]
    # No inline permission: the one script and the one style run only because the policy carries their hashes.
    csp = (
        f"default-src 'none'; script-src {_csp_hash(JS)}; style-src {_csp_hash(CSS)}; "
        "form-action 'none'; base-uri 'none'"
    )
    return (
        "<!DOCTYPE html>\n"
        + el(
            "html",
            el(
                "head",
                el("meta", charset="utf-8"),
                el("meta", http_equiv="Content-Security-Policy", content=csp),
                el("meta", name="viewport", content="width=device-width, initial-scale=1"),
                el("title", "Where did the sign go?"),
                el("style", Raw(CSS)),
            ),
            el("body", *body),
            lang="en",
        )
        + "\n"
    )


def build_page(root=None, *, record_path=None, pin_path=None, explore_out=None, store=None, checkers=None, timeout: float = 120.0) -> Page:
    """The page and its opening record, from the records under `root` (the spike by default)."""
    root = pathlib.Path(root) if root is not None else _SPIKE
    record_path = pathlib.Path(record_path) if record_path is not None else root.joinpath("reflect", "out", "reflection.json")
    pin_path = pathlib.Path(pin_path) if pin_path is not None else root.joinpath("lean", "captures", "source-pin.txt")
    explore_out = pathlib.Path(explore_out) if explore_out is not None else root.joinpath("explore", "out")
    d = collect(root, record_path, pin_path, explore_out, store, checkers, timeout)
    d["toggle"] = {"excluded": [], "assumption": "assumption"}
    text = render(d)
    return Page(html=text, open=d["open"], statuses=d["statuses"], data=_page_data(d))
