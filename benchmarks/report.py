"""Cross-model headline table from benchmarks/results/*.jsonl: `python benchmarks/report.py`."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"
PIPELINES = (
    "pretty_json_objects",
    "pretty_json_ids",
    "minified_json_ids",
    "toon_ids",
    "toon_pointer",
    "slimagent",
)


def main() -> None:
    totals: dict[str, dict[str, dict[str, float]]] = defaultdict(
        lambda: defaultdict(lambda: defaultdict(float))
    )
    prefill: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for path in sorted(RESULTS.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if "error" in r:  # invalid measurement (e.g. truncated prompt), not a model miss
                continue
            label = f"{r['model']} (local)" if r.get("provider") == "ollama" else r["model"]
            t = totals[label][r["pipeline"]]
            if "prefill_seconds" in r:
                prefill[label][r["pipeline"]].append(r["prefill_seconds"])
            billed = r["input_tokens"] + r["output_tokens"] + r["thinking_tokens"]
            for k, v in (("billed", billed), ("out", r["output_tokens"]), ("exact", r["exact"]), ("n", 1)):
                t[k] += v

    bases = ("toon_ids", "minified_json_ids", "pretty_json_objects")
    print(
        "| Model | Pipeline | Billed tokens | Visible output | Exact match "
        "| vs TOON | vs minified | vs pretty |"
    )
    print("| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for model, by_pipe in totals.items():
        for p in PIPELINES:
            if p not in by_pipe:
                continue
            t = by_pipe[p]
            deltas = [
                f"{t['billed'] / by_pipe[b]['billed'] - 1:+.1%}" if b in by_pipe else "n/a" for b in bases
            ]
            print(
                f"| {model} | {p} | {t['billed']:,.0f} | {t['out']:,.0f} | "
                f"{t['exact']:.0f}/{t['n']:.0f} | {' | '.join(deltas)} |"
            )
    if prefill:
        print("\nLocal models: mean prefill seconds per call (time spent reading the prompt)\n")
        print("| Model | Pipeline | Prefill s |")
        print("| :--- | :--- | ---: |")
        for model, by_pipe in prefill.items():
            for p in PIPELINES:
                if p in by_pipe:
                    print(f"| {model} | {p} | {sum(by_pipe[p]) / len(by_pipe[p]):.2f} |")


if __name__ == "__main__":
    main()
