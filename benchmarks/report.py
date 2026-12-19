"""Cross-model headline table from benchmarks/results/*.jsonl: `python benchmarks/report.py`."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"
PIPELINES = ("pretty_json_objects", "pretty_json_ids", "minified_json_ids", "slimagent")


def main() -> None:
    totals: dict[str, dict[str, dict[str, float]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(float))
    )
    for path in sorted(RESULTS.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            t = totals[r["model"]][r["pipeline"]]
            billed = r["input_tokens"] + r["output_tokens"] + r["thinking_tokens"]
            for k, v in (("billed", billed), ("out", r["output_tokens"]), ("exact", r["exact"]), ("n", 1)):
                t[k] += v

    print("| Model | Pipeline | Billed tokens | Visible output | Exact match | vs minified | vs pretty |")
    print("| :--- | :--- | ---: | ---: | ---: | ---: | ---: |")
    for model, by_pipe in totals.items():
        minified = by_pipe.get("minified_json_ids", {}).get("billed")
        pretty = by_pipe.get("pretty_json_objects", {}).get("billed")
        for p in PIPELINES:
            if p not in by_pipe:
                continue
            t = by_pipe[p]
            deltas = [f"{t['billed'] / b - 1:+.1%}" if b else "n/a" for b in (minified, pretty)]
            print(
                f"| {model} | {p} | {t['billed']:,.0f} | {t['out']:,.0f} | "
                f"{t['exact']:.0f}/{t['n']:.0f} | {deltas[0]} | {deltas[1]} |"
            )


if __name__ == "__main__":
    main()
