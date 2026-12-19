"""
Experiment C5: does a fixed field position fix sparse-row misses?

On the sparse log task (error events from payments OR latency_ms > 2000), SlimAgent's logfmt
makes some models skip rows matched only by a `latency_ms` that sits at a different position on
every line. Hypothesis: a field whose position varies per line gets skipped. Variants, all with
SlimAgent's pointer IDs (`_id`), the same task text and the same pointer reply instructions:

    logfmt          current slimagent.pack output (control)
    logfmt_dense    every line has every key in one fixed order, missing values empty (`user_id=`)
    field_per_line  one record per block, one `key=value` per line, blank line between records
    csv             slimagent's encode_csv on the same rows (dense header, empty fields)
    toon_pointer    run.py's toon_pointer pipeline (control)

    uv run --isolated --no-project --python 3.12 --with tiktoken --with toon-format==1.2.0 \\
        --with-editable . python benchmarks/experiments/c5_sparse_layout.py \\
        --model gemma4:12b --thinking off

Prompt building, reply parsing, scoring, interleaving and the truncation guard come from run.py.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import random
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "benchmarks"))

from bench_data import Dataset, logs  # noqa: E402
from run import (  # noqa: E402
    CallError,
    Ollama,
    build_prompt,
    interleaved_jobs,
    predicted_keys,
    score,
)

from slimagent import (  # noqa: E402
    DEFAULT_DROP_KEYS,
    RehydrationContext,
    _alias_rows,
    _format_key,
    _format_val,
    encode_csv,
)

VARIANTS = ("logfmt", "logfmt_dense", "field_per_line", "csv", "toon_pointer")
SEEDS = (7, 11, 23)
RESULTS = ROOT / "benchmarks" / "results" / "experiments" / "c5"


# ---------------------------------------------------------
# Encoders under test (experiment-only)
# ---------------------------------------------------------


def _all_keys(rows: list[dict[str, Any]]) -> list[Any]:
    return list(dict.fromkeys(k for row in rows for k in row))


def encode_logfmt_dense(rows: list[dict[str, Any]]) -> str:
    """logfmt with every key on every line in one fixed order; a missing value is empty (`key=`)."""
    keys = _all_keys(rows)
    return "\n".join(
        " ".join(f"{_format_key(k)}=" + ("" if row.get(k) is None else _format_val(row[k])) for k in keys)
        for row in rows
    )


def encode_field_per_line(rows: list[dict[str, Any]]) -> str:
    """One record per block, one `key=value` per line, blank line between blocks, missing keys omitted."""
    blocks = [
        "\n".join(f"{_format_key(k)}={_format_val(v)}" for k, v in row.items() if v is not None)
        for row in rows
    ]
    return "\n\n".join(blocks)


ENCODERS = {
    "logfmt_dense": ("logfmt", encode_logfmt_dense),
    "field_per_line": ("field_per_line", encode_field_per_line),
    "csv": ("csv", encode_csv),
}


def build_variant_prompt(ds: Dataset, variant: str) -> tuple[str, RehydrationContext]:
    if variant == "logfmt":
        prompt, ctx = build_prompt(ds, "slimagent")
        assert ctx.dialect == "logfmt", ctx.dialect
        return prompt, ctx
    if variant == "toon_pointer":
        return build_prompt(ds, "toon_pointer")
    dialect, encode = ENCODERS[variant]
    working, id_map, id_key = _alias_rows(ds.records, DEFAULT_DROP_KEYS, drop_uuid_ids=True)
    ctx = RehydrationContext(dialect, encode(working), id_map, id_key)
    return f"{ds.task}\n{ctx.output_instructions()}\n\n{ctx.prompt}", ctx


# ---------------------------------------------------------
# Datasets
# ---------------------------------------------------------


def category(row: dict[str, Any]) -> str:
    payments_error = row["level"] == "error" and row["service"] == "payments"
    slow = row.get("latency_ms", 0) > 2000
    return "both" if payments_error and slow else "payments_error" if payments_error else "latency_only"


def build_datasets() -> list[Dataset]:
    """The log task on each seed, named `log_triage_s<seed>`; ground truth must exercise both branches."""
    datasets = []
    for seed in SEEDS:
        ds = logs(random.Random(f"{seed}:logs"))
        cats = Counter(category(r) for r in ds.truth)
        if not (
            2 <= len(ds.truth) <= len(ds.records) // 3 and cats["latency_only"] and cats["payments_error"]
        ):
            sys.exit(f"seed {seed}: ground truth is trivial ({len(ds.truth)} rows, {dict(cats)})")
        datasets.append(dataclasses.replace(ds, name=f"log_triage_s{seed}"))
    return datasets


# ---------------------------------------------------------
# Run and report
# ---------------------------------------------------------


def run_variant(provider: Ollama, ds: Dataset, variant: str, trial: int) -> dict[str, Any]:
    prompt, ctx = build_variant_prompt(ds, variant)
    data_seed = int(ds.name.rsplit("_s", 1)[1])
    provider.seed = data_seed * 100 + trial
    base = {
        "task": ds.name,
        "data_seed": data_seed,
        "variant": variant,
        "trial": trial,
        "run_seed": provider.seed,
    }
    started = time.perf_counter()
    try:
        text, tok_in, tok_out, tok_think, *rest = provider(prompt)
    except CallError as exc:
        return {**base, "error": str(exc), "seconds": round(time.perf_counter() - started, 2), **exc.extra}
    keys, parsed = predicted_keys(ds, "slimagent", text, ctx)
    truth = {ds.key(r) for r in ds.truth}
    by_id = {ds.key(r): r for r in ds.records}
    pos = {ds.key(r): i for i, r in enumerate(ds.records, start=1)}
    return {
        **base,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "seconds": round(time.perf_counter() - started, 2),
        "parsed": parsed,
        "truth_size": len(truth),
        "missed": sorted(map(str, truth - keys)),
        "missed_pointers": sorted(pos[k] for k in truth - keys),
        "missed_categories": sorted(category(by_id[k]) for k in truth - keys),
        "extra": sorted(map(str, keys - truth)),
        **score(truth, keys),
        **(rest[0] if rest else {}),
        "reply": text,
    }


def summarize(rows: list[dict[str, Any]], title: str, datasets: list[Dataset]) -> str:
    errors = [r for r in rows if "error" in r]
    ok = [r for r in rows if "error" not in r]
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in ok:
        groups[r["variant"]].append(r)
    seeds = " / ".join(map(str, SEEDS))
    lines = [
        f"## {title}",
        "",
        "| Variant | Input tok | Exact | Mean F1 | Prefill s | "
        + " | ".join(f"exact s{s}" for s in SEEDS)
        + " |",
        "| :--- | ---: | ---: | ---: | ---: | " + " | ".join("---:" for _ in SEEDS) + " |",
    ]
    for v in VARIANTS:
        rs = groups.get(v, [])
        if not rs:
            continue
        per_seed = [
            f"{sum(r['exact'] for r in rs if r['data_seed'] == s):.0f}/{sum(r['data_seed'] == s for r in rs)}"
            for s in SEEDS
        ]
        lines.append(
            f"| {v} | {mean(r['input_tokens'] for r in rs):,.0f} | "
            f"{sum(r['exact'] for r in rs):.0f}/{len(rs)} | {mean(r['f1'] for r in rs):.3f} | "
            f"{mean(r.get('prefill_seconds', 0) for r in rs):.2f} | " + " | ".join(per_seed) + " |"
        )
    lines += ["", f"Per-seed columns are data seeds {seeds}, 3 trials each.", "", "### Missed rows", ""]
    lines += [
        "| Variant | Misses by category | Most-missed pointers (`seed:_id` x trials missed) |",
        "| :--- | :--- | :--- |",
    ]
    for v in VARIANTS:
        rs = groups.get(v, [])
        if not rs:
            continue
        cats = Counter(c for r in rs for c in r["missed_categories"])
        ptrs = Counter(f"s{r['data_seed']}:{p}" for r in rs for p in r["missed_pointers"])
        top = ", ".join(f"{k} x{n}" for k, n in ptrs.most_common(8)) or "none"
        lines.append(f"| {v} | {dict(cats) or 'none'} | {top} |")
    for ds in datasets:
        truth = {ds.key(r) for r in ds.truth}
        cats = Counter(category(r) for r in ds.truth)
        lines.append(f"\n{ds.name}: {len(truth)} true rows {dict(cats)}")
    if errors:
        lines.append(f"\n{len(errors)} call(s) were invalid measurements, excluded from the tables:")
        lines += [f"- {r['task']} / {r['variant']} / trial {r['trial']}: {r['error']}" for r in errors]
    else:
        lines.append("\n0 error rows.")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--model", required=True)
    parser.add_argument("--thinking", help="ollama think: low/medium/high, or off")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--num-ctx", type=int, default=16384)
    parser.add_argument("--max-output", type=int, default=8192)
    parser.add_argument("--host", default="http://localhost:11434")
    parser.add_argument("--out-dir", type=Path, default=RESULTS)
    parser.add_argument("--no-save", action="store_true")
    args = parser.parse_args()

    datasets = build_datasets()
    provider = Ollama(args.model, args.thinking, args.num_ctx, SEEDS[0], args.max_output, args.host)
    jobs = interleaved_jobs(datasets, list(VARIANTS), args.trials, SEEDS[0])
    provider.warm_up()
    rows = []
    for i, job in enumerate(jobs, start=1):
        rows.append(run_variant(provider, *job))
        print(f"[{i}/{len(jobs)}] {job[0].name} {job[1]} t{job[2]}", flush=True)

    title = f"ollama / {args.model}" + (f" (thinking: {args.thinking})" if args.thinking else "")
    report = summarize(rows, title, datasets)
    print(report)
    if not args.no_save:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        safe_model = re.sub(r"[/:\\]", "-", args.model)
        stem = f"{datetime.now(timezone.utc):%Y-%m-%d}_{safe_model}"
        meta = {
            "experiment": "c5_sparse_layout",
            "model": args.model,
            "thinking": args.thinking,
            "trials": args.trials,
            "num_ctx": args.num_ctx,
            "temperature": 0,
            "utc": datetime.now(timezone.utc).isoformat(),
        }
        with open(args.out_dir / f"{stem}.jsonl", "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps({**meta, **row}, ensure_ascii=False) + "\n")
        (args.out_dir / f"{stem}.md").write_text(report, encoding="utf-8")
        print(f"saved {args.out_dir / stem}.jsonl")


if __name__ == "__main__":
    main()
