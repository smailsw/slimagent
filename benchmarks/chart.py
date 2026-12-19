"""Render the README visuals from benchmarks/results/*.jsonl.

    python benchmarks/chart.py

Writes docs/assets/benchmark-{light,dark}.svg, banner.svg and social-preview.svg. Art direction:
a risograph print (warm paper, a few overprinted inks, grain), so the numbers stay data-driven
while the frame looks made by hand rather than generated.
"""

from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean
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
RISO_BLUE, RISO_PINK, RISO_GREEN = "#3255a4", "#ff48b0", "#00a95c"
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
            t = totals[r["model"]][r["pipeline"]]
            t["billed"] += r["input_tokens"] + r["output_tokens"] + r["thinking_tokens"]
            t["exact"] += r["exact"]
            t["n"] += 1
    return totals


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
    """A rubber-stamp roundel: ring text fitted to the circle, a figure in the middle, slightly rotated."""
    pid = f"stamp{int(cx)}{int(cy)}"
    style = ' style="mix-blend-mode:multiply"' if blend else ""
    return (
        f'<g transform="rotate({angle} {cx} {cy})"{style} opacity="0.9">'
        f'<path id="{pid}" d="M{cx - r},{cy} a{r},{r} 0 1 1 {2 * r},0 a{r},{r} 0 1 1 -{2 * r},0" '
        'fill="none"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r + 10}" fill="none" stroke="{color}" stroke-width="2"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{r - 8}" fill="none" stroke="{color}" stroke-width="1"/>'
        f'<text font-family="{SANS}" font-size="8.6" font-weight="700" fill="{color}" dy="3">'
        f'<textPath href="#{pid}" textLength="{2 * 3.14159 * r - 6:.1f}" lengthAdjust="spacing">'
        f"{escape(ring)}</textPath></text>"
        f'<text x="{cx}" y="{cy + 1}" font-family="{SERIF}" font-size="{r * 0.56:.1f}" font-style="italic" '
        f'font-weight="700" fill="{color}" text-anchor="middle">{escape(big)}</text>'
        f'<text x="{cx}" y="{cy + r * 0.5 + 1:.1f}" font-family="{SANS}" font-size="6.8" font-weight="700" '
        f'letter-spacing="1" fill="{color}" text-anchor="middle">{escape(small)}</text></g>'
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
    width, left, right, top = 880, 190, 64, 118
    bar_h, bar_gap, group_gap = 15, 2, 24
    plot_w = width - left - right
    group_h = len(SERIES) * bar_h + (len(SERIES) - 1) * bar_gap
    height = top + len(data) * (group_h + group_gap) - group_gap + 78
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
        f'<text x="28" y="68" font-size="13" fill="{t["ink2"]}">'
        "Input + output + thinking tokens · lower is better · every answer checked against ground "
        "truth</text>",
    ]
    lx = 28
    for (_, label), color in zip(SERIES, colors):
        out.append(f'<rect x="{lx}" y="86" width="12" height="12" rx="3" fill="{color}"/>')
        out.append(f'<text x="{lx + 18}" y="96" font-size="12.5" fill="{t["ink2"]}">{escape(label)}</text>')
        lx += 34 + len(label) * 6.9

    plot_bottom = height - 58
    for pct in (0, 25, 50, 75, 100):
        x = left + plot_w * pct / 100
        out.append(
            f'<line x1="{x}" y1="{top - 6}" x2="{x}" y2="{plot_bottom}" '
            f'stroke="{t["axis"] if pct == 0 else t["grid"]}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{x}" y="{plot_bottom + 18}" font-size="11.5" fill="{t["ink2"]}" '
            f'text-anchor="middle">{pct}%</text>'
        )

    y = top
    for model, share in data.items():
        out.append(
            f'<text x="{left - 14}" y="{y + group_h / 2 + 5}" font-size="13.5" font-weight="600" '
            f'fill="{t["ink"]}" text-anchor="end">{escape(model)}</text>'
        )
        for (key, _), color in zip(SERIES, colors):
            w = plot_w * share[key]
            out.append(bar(left + 1, y, w - 1, bar_h, color))
            strong = key == "slimagent"
            out.append(
                f'<text x="{left + w + 8}" y="{y + bar_h - 3.5}" font-size="12" '
                f'font-weight="{700 if strong else 400}" fill="{t["ink"] if strong else t["ink2"]}">'
                f"{share[key]:.0%}</text>"
            )
            y += bar_h + bar_gap
        y += group_gap - bar_gap

    out.append(
        f'<text x="28" y="{height - 16}" font-size="11.5" fill="{t["ink2"]}">'
        f"5 filtering tasks × 3 trials × {models} models · real API usage · TOON: official toon-format "
        "1.2.0, "
        "prompted per its guide · data: benchmarks/results/</text>"
    )
    # Editorial note beside the last SlimAgent bar; the toon_pointer pipeline backs it.
    last = data[list(data)[-1]]["slimagent"]
    ny, nx = y - group_gap - bar_h / 2 + 4, left + plot_w * last + 84
    out.append(
        f'<path d="M{nx - 6},{ny - 4} c-14,-6 -24,-4 -30,2" fill="none" stroke="{t["ink2"]}" '
        f'stroke-width="1.3" stroke-linecap="round"/>'
        f'<path d="M{nx - 40},{ny - 6} l6,5 l-1,-7" fill="none" stroke="{t["ink2"]}" stroke-width="1.3" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        f'<text x="{nx}" y="{ny}" font-family="{SERIF}" font-size="13" font-style="italic" fill="{t["ink"]}">'
        "most of the gap: no UUIDs sent, replies are row numbers</text>"
    )
    light = t["surface"] == THEMES["light"]["surface"]
    out.append(
        stamp(width - 72, 62, 30, "MEASURED · NOT CLAIMED · ", str(calls), "API CALLS", colors[3], -8, light)
    )
    out.append(grain_layer(width, height, t["grain"]))  # type: ignore[arg-type]
    out.append("</svg>")
    return "\n".join(out)


# ---------------------------------------------------------
# Banner and social preview
# ---------------------------------------------------------

SPECIMEN = [
    '{"uuid":"3f2b9c1e-8a4d-4b6e-9f1a-',
    '2c7d5e8b0a13","name":"Omar Haddad",',
    '"status":"suspended","plan":"pro"}',
]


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
            f'<text x="239" y="292" font-family="{SANS}" font-size="16" '
            f'fill="{INK2}">{escape(subline)}</text>',
            f'<text x="239" y="350" font-family="{MONO}" font-size="16" fill="{INK}">pip install '
            "slimagent-py</text>",
            wavy_underline(239, 360, 224, RISO_GREEN),
            json_specimen(866, 70, SPECIMEN, 13),
            falling_punctuation(870, 140, 1250, 300, 34, seed=11),
            f'<text x="866" y="346" font-family="{MONO}" font-size="15" font-weight="700" fill="{INK}">'
            'User(2, "Omar Haddad", suspended, pro)</text>',
            wavy_underline(866, 356, 336, RISO_GREEN),
            f'<text x="866" y="384" font-family="{SANS}" font-size="12.5" fill="{INK2}">'
            'what the model reads · it answers <tspan font-family="' + MONO + '" fill="' + INK + '">2</tspan>'
            " · you get the full record back</text>",
            grain_layer(w, h, 0.2),
            "</svg>",
        ]
    )


def render_social(tagline: str, subline: str, avg: dict[str, float], models: int) -> str:
    w, h = 1280, 640
    colors = THEMES["light"]["series"]
    labels = {"pretty_json_objects": "Pretty JSON", "minified_json_ids": "Minified", "toon_ids": "TOON"}
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
        f'aria-label="SlimAgent. {escape(tagline)}">',
        f"<defs>{grain_defs()}{halftone_defs('ht', RISO_BLUE, 12, 3.9)}</defs>",
        f'<rect width="{w}" height="{h}" fill="{PAPER}"/>',
        f'<text x="-150" y="600" font-family="{SERIF}" font-size="800" fill="url(#ht)" '
        f'opacity="0.85">{{</text>',
        wordmark(112, 262, 122),
        f'<text x="118" y="334" font-family="{SANS}" font-size="37" font-weight="600" fill="{INK}">'
        f"{escape(tagline)}</text>",
        f'<text x="119" y="376" font-family="{SANS}" font-size="20" fill="{INK2}">{escape(subline)}</text>',
        json_specimen(120, 432, ['{"uuid":"3f2b9c1e-8a4d…","name":"Omar Haddad","status":"suspended"}'], 14),
        f'<text x="120" y="470" font-family="{MONO}" font-size="16" font-weight="700" fill="{INK}">'
        'User(2, "Omar Haddad", suspended)<tspan font-family="'
        + SANS
        + '" font-weight="400" fill="'
        + INK2
        + '" font-size="14">   what the model reads</tspan></text>',
        f'<text x="119" y="540" font-family="{MONO}" font-size="22" font-weight="700" fill="{INK}">'
        "github.com/smailsw/slimagent</text>",
        wavy_underline(119, 554, 364, RISO_GREEN),
        f'<text x="119" y="590" font-family="{MONO}" font-size="18" fill="{INK2}">pip install '
        "slimagent-py</text>",
        f'<text x="1030" y="118" font-family="{SERIF}" font-size="24" font-weight="700" fill="{INK}" '
        'text-anchor="middle">Billed tokens per task</text>',
        f'<text x="1030" y="144" font-family="{SANS}" font-size="15" fill="{INK2}" text-anchor="middle">'
        f"relative to pretty JSON · average of {models} models</text>",
        f'<line x1="836" y1="470" x2="1224" y2="470" stroke="{INK}" stroke-width="1.5"/>',
    ]
    max_h = 270
    for i, ((key, _), color) in enumerate(zip(SERIES, colors)):
        bh, x = max_h * avg[key], 852 + i * 94
        strong = key == "slimagent"
        parts += [
            f'<rect x="{x}" y="{470 - bh:.1f}" width="72" height="{bh:.1f}" rx="5" fill="{color}"/>',
            f'<rect x="{x}" y="462" width="72" height="8" fill="{color}"/>',
            f'<text x="{x + 36}" y="{458 - bh:.1f}" font-family="{SANS}" font-size="{25 if strong else 22}" '
            f'font-weight="{800 if strong else 600}" fill="{RISO_GREEN if strong else INK}" '
            'text-anchor="middle">'
            f"{avg[key]:.0%}</text>",
            f'<text x="{x + 36}" y="496" font-family="{SANS}" font-size="16" '
            f'font-weight="{700 if strong else 400}" '
            f'fill="{INK if strong else INK2}" text-anchor="middle">{labels.get(key, "SlimAgent")}</text>',
        ]
    parts += [
        stamp(1170, 568, 34, "MEASURED · NOT CLAIMED · ", str(models), "MODELS", RISO_GREEN, -10, True),
        grain_layer(w, h, 0.2),
        "</svg>",
    ]
    return "".join(parts)


def main() -> None:
    totals = load()
    data = shares(totals)
    calls = int(sum(t["n"] for by in totals.values() for t in by.values()))
    avg = {p: mean(d[p] for d in data.values()) for p, _ in SERIES}
    vs_minified = mean(
        by["slimagent"]["billed"] / by["minified_json_ids"]["billed"] - 1 for by in totals.values()
    )
    tagline = f"Same answers. ~{round(-vs_minified * 20) * 5}% fewer tokens."
    subline = f"Than minified JSON, measured on {len(totals)} models. Zero dependencies, MIT."

    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        f"benchmark-{name}.svg": render_chart(data, theme, len(totals), calls)
        for name, theme in THEMES.items()
    }
    files["banner.svg"] = render_banner(tagline, subline)
    files["social-preview.svg"] = render_social(tagline, subline, avg, len(totals))
    for name, svg in files.items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"wrote docs/assets/{name}")
    print(f"tagline: {tagline} (SlimAgent vs minified, mean over models: {vs_minified:+.1%})")


if __name__ == "__main__":
    main()
