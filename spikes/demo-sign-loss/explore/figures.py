"""THROWAWAY SPIKE (S0/WP23-U4): the two figures as plain SVG text (stdlib only). FLOATS FOR DRAWING ONLY.

Every exact value is converted to a float at the last step, here and nowhere else, to place a mark on the page. No verdict,
count or comparison depends on a drawn value: the rows and the bins are computed exactly elsewhere and passed in. Each
figure embeds its provenance as SVG <metadata>, beside its JSON sidecar.
"""

from __future__ import annotations

import json
from xml.sax.saxutils import escape

WIDTH, HEIGHT = 760, 560
LEFT, RIGHT, TOP, BOTTOM = 70, 30, 70, 110
COVERAGE_LABEL = "this grid of 33 points, not a probability law over the real numbers"
CURVE_AID_LABEL = "connecting lines: a visual aid only, drawn between the 33 exact points"
DIAGONAL_LABEL = "identity diagonal y = x (the expected cancellation)"
ALL_COLOUR, NEG_COLOUR, AID_COLOUR, DIAG_COLOUR = "#1f5fa8", "#c0392b", "#8aa9c9", "#777777"


def _f(value) -> float:
    return float(value)


def _num(v: float) -> str:
    return f"{v:.2f}"


def _metadata(prov: dict) -> str:
    return "<metadata>" + escape(json.dumps(prov, sort_keys=True, separators=(",", ":"))) + "</metadata>"


def _text(x: float, y: float, s: str, size: int = 12, anchor: str = "start", weight: str = "normal", extra: str = "") -> str:
    return (
        f'<text x="{_num(x)}" y="{_num(y)}" font-family="sans-serif" font-size="{size}" text-anchor="{anchor}" '
        f'font-weight="{weight}"{extra}>{escape(s)}</text>'
    )


def _open(title: str, prov: dict) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
        f"<title>{escape(title)}</title>",
        _metadata(prov),
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>',
    ]


def _ticks(lo: float, hi: float, step: float) -> list[float]:
    out, t = [], (int(lo // step)) * step
    while t <= hi + 1e-9:
        if t >= lo - 1e-9:
            out.append(t)
        t += step
    return out


def curve_svg(rows: list[dict], prov: dict) -> str:
    xs = [_f(r["input"]) for r in rows]
    ys = [_f(r["lhs"]) for r in rows]
    lo = min(min(xs), min(ys), 0.0)
    hi = max(max(xs), max(ys))
    pad = (hi - lo) * 0.05
    lo, hi = lo - pad, hi + pad
    pw, ph = WIDTH - LEFT - RIGHT, HEIGHT - TOP - BOTTOM

    def px(v: float) -> float:
        return LEFT + (v - lo) / (hi - lo) * pw

    def py(v: float) -> float:
        return TOP + ph - (v - lo) / (hi - lo) * ph

    out = _open("Reflected left side against x at 33 exact points", prov)
    out.append(_text(LEFT, 28, "Left side of the reflected claim against x: 33 exact points k/2", 15, weight="bold"))
    out.append(_text(LEFT, 48, "claim: " + prov["expression"] + "   (" + prov["theorem"] + ")", 12))
    for t in _ticks(lo, hi, 2.0):
        out.append(f'<line x1="{_num(px(t))}" y1="{TOP}" x2="{_num(px(t))}" y2="{TOP + ph}" stroke="#e3e3e3"/>')
        out.append(f'<line x1="{LEFT}" y1="{_num(py(t))}" x2="{LEFT + pw}" y2="{_num(py(t))}" stroke="#e3e3e3"/>')
        out.append(_text(px(t), TOP + ph + 16, f"{t:g}", 11, "middle"))
        out.append(_text(LEFT - 8, py(t) + 4, f"{t:g}", 11, "end"))
    out.append(f'<rect x="{LEFT}" y="{TOP}" width="{pw}" height="{ph}" fill="none" stroke="#444444"/>')
    out.append(f'<line x1="{_num(px(0.0))}" y1="{TOP}" x2="{_num(px(0.0))}" y2="{TOP + ph}" stroke="#999999"/>')
    out.append(f'<line x1="{LEFT}" y1="{_num(py(0.0))}" x2="{LEFT + pw}" y2="{_num(py(0.0))}" stroke="#999999"/>')
    # the identity diagonal y = x
    out.append(
        f'<line class="diagonal" x1="{_num(px(lo))}" y1="{_num(py(lo))}" x2="{_num(px(hi))}" y2="{_num(py(hi))}" '
        f'stroke="{DIAG_COLOUR}" stroke-width="1.5" stroke-dasharray="6 4"/>'
    )
    # the connecting lines: a visual aid
    pts = " ".join(f"{_num(px(x))},{_num(py(y))}" for x, y in zip(xs, ys))
    out.append(f'<polyline class="aid" points="{pts}" fill="none" stroke="{AID_COLOUR}" stroke-width="1.5"/>')
    # the 33 exact points; colour from the exact verdict already in the row
    for r, x, y in zip(rows, xs, ys):
        colour = ALL_COLOUR if r["expectation_agrees"] else NEG_COLOUR
        tip = f"{r['sample_id']}: x = {r['input']}, left side = {r['lhs']}, right side = {r['rhs']}, gap = {r['gap']}"
        out.append(
            f'<circle class="point" id="pt-{escape(r["sample_id"])}" cx="{_num(px(x))}" cy="{_num(py(y))}" r="4" '
            f'fill="{colour}"><title>{escape(tip)}</title></circle>'
        )
    out.append(_text((LEFT + pw / 2), TOP + ph + 34, "x (exact inputs k/2)", 12, "middle"))
    out.append(_text(16, TOP + ph / 2, "left side", 12, "middle", extra=f' transform="rotate(-90 16 {_num(TOP + ph / 2)})"'))
    ly = HEIGHT - 58
    out.append(f'<line x1="{LEFT}" y1="{ly}" x2="{LEFT + 30}" y2="{ly}" stroke="{DIAG_COLOUR}" stroke-width="1.5" stroke-dasharray="6 4"/>')
    out.append(_text(LEFT + 38, ly + 4, DIAGONAL_LABEL, 11))
    out.append(f'<line x1="{LEFT}" y1="{ly + 16}" x2="{LEFT + 30}" y2="{ly + 16}" stroke="{AID_COLOUR}" stroke-width="1.5"/>')
    out.append(_text(LEFT + 38, ly + 20, CURVE_AID_LABEL, 11))
    out.append(f'<circle cx="{LEFT + 15}" cy="{ly + 32}" r="4" fill="{ALL_COLOUR}"/>')
    out.append(_text(LEFT + 38, ly + 36, "exact point where left side equals x", 11))
    out.append(f'<circle cx="{LEFT + 330}" cy="{ly + 32}" r="4" fill="{NEG_COLOUR}"/>')
    out.append(_text(LEFT + 343, ly + 36, "exact point where left side differs from x", 11))
    out.append(_text(LEFT, HEIGHT - 6, "Evidence about a grid of points, never a proof. Floats are used for drawing only.", 10))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def histogram_svg(bins: list[dict], prov: dict, caption: str = COVERAGE_LABEL) -> str:
    counts = [b["count"] for b in bins]
    top = max(counts)
    pw, ph = WIDTH - LEFT - RIGHT, HEIGHT - TOP - BOTTOM
    slot = pw / len(bins)

    def py(c: float) -> float:
        return TOP + ph - c / top * ph

    out = _open("Histogram of the gap from expected cancellation", prov)
    out.append(_text(LEFT, 28, "Gap from expected cancellation (left side minus x), counted exactly", 15, weight="bold"))
    out.append(_text(LEFT, 48, "claim: " + prov["expression"] + "   (" + prov["theorem"] + ")", 12))
    for t in range(0, top + 1, max(1, top // 6)):
        out.append(f'<line x1="{LEFT}" y1="{_num(py(t))}" x2="{LEFT + pw}" y2="{_num(py(t))}" stroke="#e3e3e3"/>')
        out.append(_text(LEFT - 8, py(t) + 4, str(t), 11, "end"))
    for i, b in enumerate(bins):
        x0 = LEFT + i * slot
        h = b["count"] / top * ph
        out.append(
            f'<rect class="bar" x="{_num(x0 + 1)}" y="{_num(TOP + ph - h)}" width="{_num(slot - 2)}" height="{_num(h)}" '
            f'fill="{ALL_COLOUR}"><title>{escape(f"gap in [{b["lo"]}, {b["hi"]}): {b["count"]} points")}</title></rect>'
        )
        out.append(_text(x0 + slot / 2, TOP + ph - h - 4, str(b["count"]), 10, "middle"))
        out.append(_text(x0 + slot / 2, TOP + ph + 16, str(b["lo"]), 10, "middle"))
    out.append(f'<rect x="{LEFT}" y="{TOP}" width="{_num(pw)}" height="{_num(ph)}" fill="none" stroke="#444444"/>')
    out.append(_text(LEFT + pw / 2, TOP + ph + 34, "gap, in bins [lo, lo + 1) (lower edge shown)", 12, "middle"))
    out.append(_text(16, TOP + ph / 2, "points", 12, "middle", extra=f' transform="rotate(-90 16 {_num(TOP + ph / 2)})"'))
    out.append(_text(LEFT + pw / 2, HEIGHT - 44, caption, 13, "middle", "bold", ' class="caption"'))
    out.append(_text(LEFT, HEIGHT - 6, "Evidence about a grid of points, never a proof. Floats are used for drawing only.", 10))
    out.append("</svg>")
    return "\n".join(out) + "\n"
