"""Render docs/assets/benchmark-{light,dark}.svg from benchmarks/results/*.jsonl.

python benchmarks/chart.py
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "benchmarks" / "results"
OUT = ROOT / "docs" / "assets"

SERIES = [  # fixed categorical order: slots 1-3 of the reference palette
    ("pretty_json_objects", "Pretty JSON in, objects out"),
    ("minified_json_ids", "Minified JSON in, IDs out"),
    ("slimagent", "SlimAgent"),
]
THEMES = {
    "light": {
        "surface": "#ffffff",
        "ink": "#191919",
        "ink2": "#666666",
        "grid": "#e7e7e7",
        "axis": "#c2c2c2",
        "series": ["#257de0", "#f47230", "#00b894"],
    },
    "dark": {
        "surface": "#0d1117",
        "ink": "#efefef",
        "ink2": "#9c9c9c",
        "grid": "#303030",
        "axis": "#474747",
        "series": ["#338ced", "#e76624", "#00a888"],
    },
}
FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"


def load() -> dict[str, dict[str, float]]:
    billed: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for path in sorted(RESULTS.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            billed[r["model"]][r["pipeline"]] += r["input_tokens"] + r["output_tokens"] + r["thinking_tokens"]
    return {m: {p: v[p] / v["pretty_json_objects"] for p, _ in SERIES} for m, v in billed.items()}


def bar(x: float, y: float, w: float, h: float, fill: str) -> str:
    r = min(4.0, w / 2)  # rounded data end, square baseline end
    return (
        f'<path d="M{x},{y} h{w - r} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r} '
        f'a{r},{r} 0 0 1 -{r},{r} h-{w - r} z" fill="{fill}"/>'
    )


def render(data: dict[str, dict[str, float]], t: dict[str, object]) -> str:
    width, left, right, top = 880, 190, 64, 96
    bar_h, bar_gap, group_gap = 16, 2, 26
    plot_w = width - left - right
    group_h = len(SERIES) * bar_h + (len(SERIES) - 1) * bar_gap
    height = top + len(data) * (group_h + group_gap) - group_gap + 70
    series_colors = t["series"]  # type: ignore[index]

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="{FONT}" role="img" '
        'aria-label="Billed tokens as a share of the pretty-JSON pipeline, per model">',
        f'<rect width="{width}" height="{height}" rx="12" fill="{t["surface"]}"/>',
        f'<text x="24" y="36" font-size="18" font-weight="600" fill="{t["ink"]}">'
        "Billed tokens per task round, relative to pretty JSON</text>",
        f'<text x="24" y="58" font-size="13" fill="{t["ink2"]}">'
        "Input + output + thinking tokens · lower is better · same tasks, same answers checked</text>",
    ]
    lx = 24
    for (_, label), color in zip(SERIES, series_colors):  # type: ignore[call-overload]
        out.append(f'<rect x="{lx}" y="72" width="12" height="12" rx="3" fill="{color}"/>')
        out.append(f'<text x="{lx + 18}" y="82" font-size="12.5" fill="{t["ink2"]}">{escape(label)}</text>')
        lx += 30 + len(label) * 7

    plot_top = top
    plot_bottom = height - 54
    for pct in (0, 25, 50, 75, 100):
        x = left + plot_w * pct / 100
        out.append(
            f'<line x1="{x}" y1="{plot_top - 6}" x2="{x}" y2="{plot_bottom}" '
            f'stroke="{t["axis"] if pct == 0 else t["grid"]}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{x}" y="{plot_bottom + 18}" font-size="11.5" fill="{t["ink2"]}" '
            f'text-anchor="middle">{pct}%</text>'
        )

    y = plot_top
    for model, shares in data.items():
        out.append(
            f'<text x="{left - 14}" y="{y + group_h / 2 + 5}" font-size="13.5" font-weight="600" '
            f'fill="{t["ink"]}" text-anchor="end">{escape(model)}</text>'
        )
        for (key, _), color in zip(SERIES, series_colors):  # type: ignore[call-overload]
            w = plot_w * shares[key]
            out.append(bar(left + 1, y, w - 1, bar_h, color))
            weight = "700" if key == "slimagent" else "400"
            out.append(
                f'<text x="{left + w + 8}" y="{y + bar_h - 3.5}" font-size="12" font-weight="{weight}" '
                f'fill="{t["ink"] if key == "slimagent" else t["ink2"]}">{shares[key]:.0%}</text>'
            )
            y += bar_h + bar_gap
        y += group_gap - bar_gap

    out.append(
        f'<text x="24" y="{height - 14}" font-size="11.5" fill="{t["ink2"]}">'
        "5 filtering tasks × 3 trials per model, real API usage counts, 2026-12-19 · "
        "data: benchmarks/results/</text>"
    )
    out.append("</svg>")
    return "\n".join(out)


def main() -> None:
    data = load()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        path = OUT / f"benchmark-{name}.svg"
        path.write_text(render(data, theme), encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
