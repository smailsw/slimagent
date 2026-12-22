"""Render the README visuals from benchmarks/results/*.jsonl and benchmarks/results/filter/*.jsonl.

    python benchmarks/chart.py

Writes docs/assets/{filter,benchmark}-{light,dark}.svg, banner.svg and social-preview.svg. Art direction:
a risograph print (warm paper, a few overprinted inks, grain), so the numbers stay data-driven
while the frame looks made by hand rather than generated.
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "benchmarks" / "results"
OUT = ROOT / "docs" / "assets"

SERIES = [  # fixed categorical order, validated (dataviz validate_palette) on both surfaces below
    ("pretty_json_objects", "Pretty JSON, objects out"),
    ("minified_json_ids", "Minified JSON, IDs out"),
    ("toon_ids", "TOON, IDs out"),
    ("slimagent", "SlimAgent"),
]
THEMES = {
    "light": {
        "surface": "#f6f1e7",
        "ink": "#1d1b18",
        "ink2": "#5f5a52",
        "grid": "#e2d9c8",
        "axis": "#b9ad97",
        "grain": 0.16,
        "series": ["#3255a4", "#ff6c2f", "#765ba7", "#00a95c"],
    },
    "dark": {
        "surface": "#15171c",
        "ink": "#efece6",
        "ink2": "#a19c93",
        "grid": "#2a2d34",
        "axis": "#4a4e57",
        "grain": 0.07,
        "series": ["#5f86e8", "#e8692f", "#a184de", "#22b573"],
    },
}
PAPER, INK, INK2 = "#f3ecdf", "#1d1b18", "#5f5a52"
RISO_BLUE, RISO_PINK, RISO_GREEN, RISO_ORANGE = "#3255a4", "#ff48b0", "#00a95c", "#ff6c2f"
SERIF = "Georgia, 'Times New Roman', serif"
SANS = "'Segoe UI', system-ui, -apple-system, Helvetica, Arial, sans-serif"
MONO = "Consolas, 'SFMono-Regular', Menlo, 'DejaVu Sans Mono', monospace"


def load() -> dict[str, dict[str, dict[str, float]]]:
    """model -> pipeline -> summed tokens and accuracy over every task and trial."""
    totals: dict[str, dict[str, dict[str, float]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(float))
    )
    for path in sorted(RESULTS.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("provider") == "ollama":  # the chart is cloud API usage; local runs are in report.py
                continue
            t = totals[r["model"]][r["pipeline"]]
            t["billed"] += r["input_tokens"] + r["output_tokens"] + r["thinking_tokens"]
            t["exact"] += r["exact"]
            t["n"] += 1
    return totals


def load_filter() -> dict[str, dict[str, list[dict[str, Any]]]]:
    """model -> "filter" or "rows" -> every scored call on a question a filter can answer."""
    calls: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for path in sorted((RESULTS / "filter").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["part"] in ("benchmark", "loose", "real") and "skipped" not in r:
                calls[r["model"]][r["mode"]].append(r)
            elif r["part"] == "scale" and r["mode"] == "filter" and r["tag"] == 10_000:
                calls[r["model"]]["10k"].append(r)
    return calls


def tokens(calls: list[dict[str, Any]]) -> float:
    return mean(r["tin"] + r["tout"] for r in calls if "tin" in r)


def exact(calls: list[dict[str, Any]]) -> float:
    return sum(r["exact"] for r in calls) / len(calls)


def shares(totals: dict[str, dict[str, dict[str, float]]]) -> dict[str, dict[str, float]]:
    return {
        m: {p: by[p]["billed"] / by["pretty_json_objects"]["billed"] for p, _ in SERIES}
        for m, by in totals.items()
    }


# ---------------------------------------------------------
# Shared print effects
# ---------------------------------------------------------


def grain_defs(fid: str = "grain") -> str:
    return (
        f'<filter id="{fid}" x="0" y="0" width="100%" height="100%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="7" stitchTiles="stitch"/>'
        '<feColorMatrix type="saturate" values="0"/></filter>'
    )


def grain_layer(w: int, h: int, opacity: float, fid: str = "grain") -> str:
    return (
        f'<rect width="{w}" height="{h}" filter="url(#{fid})" opacity="{opacity}" '
        'style="mix-blend-mode:multiply"/>'
    )


def halftone_defs(pid: str, color: str, cell: float = 10, dot: float = 3.2) -> str:
    return (
        f'<pattern id="{pid}" width="{cell}" height="{cell}" patternUnits="userSpaceOnUse" '
        f'patternTransform="rotate(22)"><circle cx="{cell / 2}" cy="{cell / 2}" r="{dot}" '
        f'fill="{color}"/></pattern>'
    )


def stamp(
    cx: float, cy: float, r: float, ring: str, big: str, small: str, color: str, angle: float, blend: bool
) -> str:
    """A rubber-stamp roundel: ring text with a gap where it starts/ends, a figure over a small label."""
    pid = f"stamp{int(cx)}{int(cy)}"
    style = ' style="mix-blend-mode:multiply"' if blend else ""
    fs = r * 0.27
    outer, inner = r + fs * 0.78 + 4, r - 5
    circ = 2 * 3.14159 * r
    gap = fs * 3.4  # clear space where the ring text starts and ends, centred on the 9 o'clock point
    return (
        f'<g transform="rotate({angle} {cx} {cy})"{style} opacity="0.9">'
        f'<path id="{pid}" d="M{cx - r},{cy} a{r},{r} 0 1 1 {2 * r},0 a{r},{r} 0 1 1 -{2 * r},0" '
        'fill="none"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{outer:.1f}" fill="none" stroke="{color}" stroke-width="2.4"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{inner:.1f}" fill="none" stroke="{color}" stroke-width="1.2"/>'
        f'<text font-family="{SANS}" font-size="{fs:.1f}" font-weight="700" fill="{color}">'
        f'<textPath href="#{pid}" startOffset="{gap / 2:.1f}" textLength="{circ - gap:.1f}" '
        f'lengthAdjust="spacing">{escape(ring)}</textPath></text>'
        f'<text x="{cx}" y="{cy - 1:.1f}" font-family="{SERIF}" font-size="{inner * 0.6:.1f}" '
        f'font-style="italic" font-weight="700" fill="{color}" text-anchor="middle">{escape(big)}</text>'
        f'<text x="{cx}" y="{cy + inner * 0.5:.1f}" font-family="{SANS}" font-size="{fs * 0.9:.1f}" '
        f'font-weight="700" letter-spacing="0.6" fill="{color}" text-anchor="middle">'
        f"{escape(small)}</text></g>"
    )


def falling_punctuation(x0: float, y0: float, x1: float, y1: float, n: int, seed: int) -> str:
    """JSON syntax and UUID scraps drifting down and away: the part of the prompt SlimAgent drops."""
    rng = random.Random(seed)
    glyphs = ['"', '"', '"', ":", ":", ",", ",", "{", "}", "[", "]", '":"', '","']
    scraps = rng.sample(["9f1a", "-4b6e-", "8a4d", "2c7d5e", "b3c9-"], 3)
    placed: list[tuple[float, float, float]] = []
    out = []
    for i in range(n):
        t = i / (n - 1)
        for _ in range(200):  # keep a breathing gap between pieces so the fall reads as composed
            x = x0 + (x1 - x0) * (0.1 + 0.9 * rng.random()) * (0.4 + 0.6 * t)
            y = y0 + (y1 - y0) * (t**1.3) + rng.uniform(-12, 12)
            size = 13 + 24 * t * rng.uniform(0.6, 1.0)
            if all((x - px) ** 2 + (y - py) ** 2 > ((size + ps) * 0.75) ** 2 for px, py, ps in placed):
                break
        is_scrap = scraps and i in (n // 6, n // 3, n // 2)
        if is_scrap:
            text, color, family, size = scraps.pop(), INK2, MONO, 11 + 5 * t
        else:
            text, color, family = rng.choice(glyphs), rng.choice([RISO_PINK, RISO_PINK, RISO_BLUE]), SERIF
        placed.append((x, y, size * (2.2 if is_scrap else 1)))
        out.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size:.1f}" font-weight="700" '
            f'fill="{color}" opacity="{0.95 - 0.45 * t:.2f}" transform="rotate({rng.uniform(-75, 75):.0f} '
            f'{x:.1f} {y:.1f})" style="mix-blend-mode:multiply">{escape(text)}</text>'
        )
    return "".join(out)


def json_specimen(x: float, y: float, lines: list[str], size: float) -> str:
    """A JSON record with its syntax inked pink, the way a proofreader would mark it for deletion."""
    out = []
    for i, line in enumerate(lines):
        spans = []
        for ch in line:
            colored = ch in '{}":,'
            fill = RISO_PINK if colored else INK2
            spans.append(f'<tspan fill="{fill}">{escape(ch)}</tspan>')
        out.append(
            f'<text x="{x}" y="{y + i * size * 1.45:.1f}" font-family="{MONO}" font-size="{size}" '
            f'xml:space="preserve">{"".join(spans)}</text>'
        )
    return "".join(out)


def wordmark(x: float, y: float, size: float) -> str:
    """Two-ink wordmark with a deliberate misregistration, like a riso pass that slipped."""
    common = f'font-family="{SERIF}" font-size="{size}" font-weight="700" letter-spacing="{-size * 0.02:.1f}"'
    return (
        f'<text x="{x + size * 0.028:.1f}" y="{y + size * 0.02:.1f}" {common} fill="{RISO_PINK}" '
        f'style="mix-blend-mode:multiply">SlimAgent</text>'
        f'<text x="{x}" y="{y}" {common} fill="{INK}" style="mix-blend-mode:multiply">Slim'
        f'<tspan fill="{RISO_BLUE}">Agent</tspan></text>'
    )


def wavy_underline(x: float, y: float, w: float, color: str) -> str:
    steps, amp = int(w / 14), 2.2
    d = f"M{x},{y}" + "".join(f" q{7},{-amp if i % 2 else amp} {14},0" for i in range(steps))
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.4" stroke-linecap="round"/>'


# ---------------------------------------------------------
# Benchmark chart
# ---------------------------------------------------------


def bar(x: float, y: float, w: float, h: float, fill: str) -> str:
    r = min(4.0, w / 2)  # rounded data end, square baseline end
    return (
        f'<path d="M{x},{y} h{w - r} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r} '
        f'a{r},{r} 0 0 1 -{r},{r} h-{w - r} z" fill="{fill}"/>'
    )


def render_chart(data: dict[str, dict[str, float]], t: dict[str, object], models: int, calls: int) -> str:
    width, left, right, top = 880, 214, 64, 188
    bar_h, bar_gap, group_gap = 21, 3, 32
    plot_w = width - left - right
    group_h = len(SERIES) * bar_h + (len(SERIES) - 1) * bar_gap
    height = top + len(data) * (group_h + group_gap) - group_gap + 108
    colors: list[str] = t["series"]  # type: ignore[assignment]

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{SANS}" role="img" '
        'aria-label="Billed tokens as a share of the pretty-JSON pipeline, per model: pretty JSON, '
        'minified JSON, TOON and SlimAgent">',
        f"<defs>{grain_defs()}</defs>",
        f'<rect width="{width}" height="{height}" rx="14" fill="{t["surface"]}"/>',
        f'<text x="28" y="44" font-family="{SERIF}" font-size="25" font-weight="700" fill="{t["ink"]}">'
        "Billed tokens per task round, relative to pretty JSON</text>",
        f'<text x="28" y="76" font-size="16.5" fill="{t["ink2"]}">'
        "Input + output + thinking tokens · lower is better</text>",
        f'<text x="28" y="100" font-size="16.5" fill="{t["ink2"]}">'
        "Every answer checked against ground truth</text>",
    ]
    lx = 28
    for (_, label), color in zip(SERIES, colors):
        out.append(f'<rect x="{lx}" y="130" width="15" height="15" rx="3" fill="{color}"/>')
        out.append(f'<text x="{lx + 22}" y="143" font-size="15.5" fill="{t["ink2"]}">{escape(label)}</text>')
        lx += 40 + len(label) * 8.1

    plot_bottom = height - 88
    for pct in (0, 25, 50, 75, 100):
        x = left + plot_w * pct / 100
        out.append(
            f'<line x1="{x}" y1="{top - 6}" x2="{x}" y2="{plot_bottom}" '
            f'stroke="{t["axis"] if pct == 0 else t["grid"]}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{x}" y="{plot_bottom + 23}" font-size="14.5" fill="{t["ink2"]}" '
            f'text-anchor="middle">{pct}%</text>'
        )

    y = top
    for model, share in data.items():
        out.append(
            f'<text x="{left - 14}" y="{y + group_h / 2 + 6}" font-size="16.5" font-weight="600" '
            f'fill="{t["ink"]}" text-anchor="end">{escape(model)}</text>'
        )
        for (key, _), color in zip(SERIES, colors):
            w = plot_w * share[key]
            out.append(bar(left + 1, y, w - 1, bar_h, color))
            strong = key == "slimagent"
            out.append(
                f'<text x="{left + w + 8}" y="{y + bar_h - 4.5}" font-size="15" '
                f'font-weight="{700 if strong else 400}" fill="{t["ink"] if strong else t["ink2"]}">'
                f"{share[key]:.0%}</text>"
            )
            y += bar_h + bar_gap
        y += group_gap - bar_gap

    out.extend(
        [
            f'<text x="28" y="{height - 40}" font-size="13.5" fill="{t["ink2"]}">'
            f"5 filtering tasks × 3 trials × {models} models · real API usage · "
            "data: benchmarks/results/</text>",
            f'<text x="28" y="{height - 19}" font-size="13.5" fill="{t["ink2"]}">'
            "TOON: official toon-format 1.2.0, prompted per its guide</text>",
        ]
    )
    # Editorial note beside the last SlimAgent bar; the toon_pointer pipeline backs it.
    last = data[list(data)[-1]]["slimagent"]
    ny, nx = y - group_gap - bar_h / 2 + 4, left + plot_w * last + 96
    out.append(
        f'<path d="M{nx - 6},{ny - 4} c-14,-6 -24,-4 -30,2" fill="none" stroke="{t["ink2"]}" '
        f'stroke-width="1.3" stroke-linecap="round"/>'
        f'<path d="M{nx - 40},{ny - 6} l6,5 l-1,-7" fill="none" stroke="{t["ink2"]}" stroke-width="1.3" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        f'<text x="{nx}" y="{ny - 5}" font-family="{SERIF}" font-size="16" font-style="italic" '
        f'fill="{t["ink"]}">most of the gap: no UUIDs sent,</text>'
        f'<text x="{nx}" y="{ny + 15}" font-family="{SERIF}" font-size="16" font-style="italic" '
        f'fill="{t["ink"]}">replies are row numbers</text>'
    )
    light = t["surface"] == THEMES["light"]["surface"]
    out.append(
        stamp(width - 88, 76, 48, "MEASURED · NOT CLAIMED", str(calls), "API CALLS", colors[3], -8, light)
    )
    out.append(grain_layer(width, height, t["grain"]))  # type: ignore[arg-type]
    out.append("</svg>")
    return "\n".join(out)


def render_filter_chart(data: dict[str, dict[str, list[dict[str, Any]]]], t: dict[str, Any]) -> str:
    width, left, right, top, bar_h, group_gap = 880, 168, 250, 156, 30, 34
    plot_w, group_h = width - left - right, bar_h * 2 + 4
    height = top + len(data) * (group_h + group_gap) + 34
    rows_ink, filter_ink = t["series"][1], t["series"][3]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{SANS}" role="img" '
        'aria-label="Exact answers per model: writing a filter against reading the rows">',
        f"<defs>{grain_defs()}</defs>",
        f'<rect width="{width}" height="{height}" rx="14" fill="{t["surface"]}"/>',
        f'<text x="28" y="44" font-family="{SERIF}" font-size="25" font-weight="700" fill="{t["ink"]}">'
        "How often the answer is exactly right</text>",
        f'<text x="28" y="74" font-size="16.5" fill="{t["ink2"]}">'
        "Every matching record found, and nothing extra</text>",
    ]
    lx = 28
    for label, color in (("Model writes a filter", filter_ink), ("Model reads the rows", rows_ink)):
        out.append(f'<rect x="{lx}" y="102" width="15" height="15" rx="3" fill="{color}"/>')
        out.append(f'<text x="{lx + 22}" y="115" font-size="15.5" fill="{t["ink2"]}">{label}</text>')
        lx += 206
    y = top
    for model, modes in data.items():
        out.append(
            f'<text x="{left - 16}" y="{y + group_h / 2 + 6}" font-size="16.5" font-weight="600" '
            f'fill="{t["ink"]}" text-anchor="end">{escape(model)}</text>'
        )
        for mode, color in (("filter", filter_ink), ("rows", rows_ink)):
            calls, strong = modes[mode], mode == "filter"
            w = max(6.0, plot_w * exact(calls))
            out.append(bar(left, y, w, bar_h, color))
            out.append(
                f'<text x="{left + w + 10}" y="{y + 21}" font-size="16" fill="{t["ink2"]}">'
                f'<tspan font-weight="{700 if strong else 600}" fill="{t["ink"]}">'
                f"{sum(r['exact'] for r in calls)} of {len(calls)}</tspan>"
                f' <tspan dx="6">{tokens(calls):,.0f} tokens each</tspan></text>'
            )
            y += bar_h + 4
        y += group_gap - 4
    out += [
        f'<line x1="{left}" y1="{top - 8}" x2="{left}" y2="{y - group_gap + 8}" stroke="{t["axis"]}"/>',
        f'<text x="28" y="{height - 22}" font-size="13.5" fill="{t["ink2"]}">'
        "Made-up and real data, 40 to 3,201 records · local models · data: benchmarks/results/filter/</text>",
        grain_layer(width, height, t["grain"]),
        "</svg>",
    ]
    return "\n".join(out)


# ---------------------------------------------------------
# Banner and social preview
# ---------------------------------------------------------

SPECIMEN = [
    '{"uuid":"3f2b9c1e-8a4d-4b6e-9f1a-',
    '2c7d5e8b0a13","name":"Omar Haddad",',
    '"status":"suspended","plan":"pro"}',
]
FILTER_LINES = ('r["status"] == "suspended"', 'and r["plan"] == "pro"')


def filter_specimen(x: float, y: float, size: float) -> str:
    return "".join(
        f'<text x="{x}" y="{y + i * size * 1.4:.1f}" font-family="{MONO}" font-size="{size}" '
        f'font-weight="700" fill="{INK}">{escape(line)}</text>'
        for i, line in enumerate(FILTER_LINES)
    )


def render_banner(tagline: str, subline: str) -> str:
    w, h = 1280, 420
    return "".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            'role="img" '
            f'aria-label="SlimAgent. {escape(tagline)}">',
            f"<defs>{grain_defs()}{halftone_defs('ht', RISO_BLUE)}</defs>",
            f'<rect width="{w}" height="{h}" fill="{PAPER}"/>',
            f'<text x="-78" y="392" font-family="{SERIF}" font-size="540" fill="url(#ht)" '
            f'opacity="0.9">{{</text>',
            wordmark(232, 196, 104),
            f'<text x="238" y="256" font-family="{SANS}" font-size="29" font-weight="600" fill="{INK}">'
            f"{escape(tagline)}</text>",
            f'<text x="239" y="292" font-family="{SANS}" font-size="19.5" '
            f'fill="{INK2}">{escape(subline)}</text>',
            f'<text x="239" y="352" font-family="{MONO}" font-size="20" fill="{INK}">pip install '
            "slimagent-py</text>",
            wavy_underline(239, 364, 288, RISO_GREEN),
            json_specimen(866, 70, SPECIMEN, 16),
            falling_punctuation(870, 150, 1250, 262, 34, seed=11),
            filter_specimen(866, 306, 19),
            wavy_underline(866, 344, 294, RISO_GREEN),
            f'<text x="866" y="374" font-family="{SANS}" font-size="16.5" fill="{INK2}">'
            "all the model has to write</text>",
            grain_layer(w, h, 0.2),
            "</svg>",
        ]
    )


def render_social(tagline: str, subline: str, results: dict[str, float], models: int) -> str:
    head, _, tail = tagline.partition(" with ")
    w, h = 1280, 640
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="SlimAgent. {escape(tagline)}">',
        f"<defs>{grain_defs()}{halftone_defs('ht', RISO_BLUE, 12, 3.9)}</defs>",
        f'<rect width="{w}" height="{h}" fill="{PAPER}"/>',
        f'<text x="-150" y="600" font-family="{SERIF}" font-size="800" fill="url(#ht)" '
        f'opacity="0.85">{{</text>',
        wordmark(112, 206, 122),
        f'<text x="118" y="284" font-family="{SANS}" font-size="42" font-weight="600" fill="{INK}">'
        f"{escape(head)}</text>",
        f'<text x="118" y="334" font-family="{SANS}" font-size="42" font-weight="600" fill="{INK}">'
        f"with {escape(tail)}</text>",
        f'<text x="119" y="382" font-family="{SANS}" font-size="24" fill="{INK2}">{escape(subline)}</text>',
        filter_specimen(120, 440, 23),
        f'<text x="119" y="548" font-family="{MONO}" font-size="26" font-weight="700" fill="{INK}">'
        "github.com/smailsw/slimagent</text>",
        wavy_underline(119, 562, 434, RISO_GREEN),
        f'<text x="1010" y="108" font-family="{SERIF}" font-size="30" font-weight="700" fill="{INK}" '
        'text-anchor="middle">Exactly right answers</text>',
        f'<text x="1010" y="140" font-family="{SANS}" font-size="20" fill="{INK2}" text-anchor="middle">'
        f"same questions, {models} local models</text>",
    ]
    for i, (mode, label, color) in enumerate(
        (("rows", "Reads the rows", RISO_ORANGE), ("filter", "Writes a filter", RISO_GREEN))
    ):
        bh, x, strong = 280 * results[mode], 860 + i * 180, mode == "filter"
        parts += [
            f'<rect x="{x}" y="{490 - bh:.1f}" width="120" height="{bh:.1f}" rx="5" fill="{color}"/>',
            f'<rect x="{x}" y="480" width="120" height="10" fill="{color}"/>',
            f'<text x="{x + 60}" y="{474 - bh:.1f}" font-family="{SANS}" font-size="38" font-weight="700" '
            f'fill="{RISO_GREEN if strong else INK}" text-anchor="middle">{results[mode]:.0%}</text>',
            f'<text x="{x + 60}" y="522" font-family="{SANS}" font-size="21" '
            f'font-weight="{700 if strong else 400}" fill="{INK if strong else INK2}" '
            f'text-anchor="middle">{label}</text>',
        ]
    parts += [
        f'<line x1="836" y1="490" x2="1184" y2="490" stroke="{INK}" stroke-width="1.5"/>',
        grain_layer(w, h, 0.2),
        "</svg>",
    ]
    return "".join(parts)


def main() -> None:
    totals = load()
    data = shares(totals)
    calls = int(sum(t["n"] for by in totals.values() for t in by.values()))
    by_model = load_filter()
    overall = {mode: mean(exact(modes[mode]) for modes in by_model.values()) for mode in ("filter", "rows")}
    large = mean(tokens(modes["10k"]) for modes in by_model.values())
    tagline = f"Search 10,000 records with ~{round(large / 50) * 50} tokens."
    subline = "The model writes a filter. Python runs it on every record."

    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        f"benchmark-{name}.svg": render_chart(data, theme, len(totals), calls)
        for name, theme in THEMES.items()
    }
    files |= {f"filter-{name}.svg": render_filter_chart(by_model, theme) for name, theme in THEMES.items()}
    files["banner.svg"] = render_banner(tagline, subline)
    files["social-preview.svg"] = render_social(tagline, subline, overall, len(by_model))
    for name, svg in files.items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"wrote docs/assets/{name}")
    print(f"tagline: {tagline} (exact: filter {overall['filter']:.0%}, rows {overall['rows']:.0%})")


if __name__ == "__main__":
    main()
