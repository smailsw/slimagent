"""
End-to-end SlimAgent benchmark against real model APIs (standard library only, plus the
official `toon-format` encoder for the two TOON pipelines: pip install "toon-format==1.2.0").

    python benchmarks/run.py --provider oracle                       # free dry run of the harness
    python benchmarks/run.py --provider gemini --list-models
    python benchmarks/run.py --provider gemini --model <id> --trials 3
    python benchmarks/run.py --provider openai --model <id> --trials 3

Keys come from GEMINI_API_KEY / OPENAI_API_KEY, or a git-ignored `.env` in the repo root.
Every call is written to benchmarks/results/<date>_<provider>_<model>.jsonl with the raw reply,
and an aggregated Markdown table next to it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "benchmarks"))

from bench_data import Dataset, build_all  # noqa: E402

from slimagent import DEFAULT_DROP_KEYS, RehydrationContext, _alias_rows, pack  # noqa: E402

PIPELINES = (
    "pretty_json_objects",
    "pretty_json_ids",
    "minified_json_ids",
    "toon_ids",
    "toon_pointer",
    "slimagent",
)
# Pipelines whose replies are pointer IDs mapped back through RehydrationContext.rehydrate.
POINTER_PIPELINES = ("toon_pointer", "slimagent")
# Wording and fencing from TOON's own guide to prompting with TOON (toonformat.dev/guide/llm-prompts).
TOON_PREAMBLE = "Data is in TOON format (2-space indent, arrays show length and fields)."
RESULTS = ROOT / "benchmarks" / "results"


# ---------------------------------------------------------
# Keys & HTTP
# ---------------------------------------------------------


def _load_key(name: str) -> str:
    if os.environ.get(name):
        return os.environ[name]
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            k, sep, v = line.partition("=")
            if sep and k.strip() == name:
                return v.strip().strip('"').strip("'")
    sys.exit(f"{name} is not set (environment or {env_file}).")


def _http(url: str, headers: dict[str, str], body: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None if body is None else json.dumps(body).encode()
    for attempt in range(6):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < 5:
                time.sleep(2**attempt * 2)
                continue
            raise RuntimeError(f"HTTP {exc.code} from {url.split('?')[0]}: {exc.read()[:500]!r}") from exc
    raise AssertionError("unreachable")


# ---------------------------------------------------------
# Providers: each returns (text, input_tokens, visible_output_tokens, thinking_tokens)
# ---------------------------------------------------------


class Gemini:
    base = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, model: str, thinking: str | None):
        self.model, self.thinking = model, thinking
        self.headers = {"x-goog-api-key": _load_key("GEMINI_API_KEY")}

    def list_models(self) -> list[str]:
        data = _http(f"{self.base}/models?pageSize=1000", self.headers)
        return sorted(
            m["name"].removeprefix("models/")
            for m in data.get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])
        )

    def __call__(self, prompt: str) -> tuple[str, int, int, int]:
        body: dict[str, Any] = {"contents": [{"parts": [{"text": prompt}]}]}
        if self.thinking:
            body["generationConfig"] = {"thinkingConfig": {"thinkingLevel": self.thinking}}
        data = _http(f"{self.base}/models/{self.model}:generateContent", self.headers, body)
        parts = data["candidates"][0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        usage = data.get("usageMetadata", {})
        return (
            text,
            usage.get("promptTokenCount", 0),
            usage.get("candidatesTokenCount", 0),
            usage.get("thoughtsTokenCount", 0),
        )


class OpenAI:
    base = "https://api.openai.com/v1"

    def __init__(self, model: str, effort: str | None):
        self.model, self.effort = model, effort
        self.headers = {"Authorization": f"Bearer {_load_key('OPENAI_API_KEY')}"}

    def list_models(self) -> list[str]:
        return sorted(m["id"] for m in _http(f"{self.base}/models", self.headers)["data"])

    def __call__(self, prompt: str) -> tuple[str, int, int, int]:
        body: dict[str, Any] = {"model": self.model, "input": prompt, "store": False}
        if self.effort:
            body["reasoning"] = {"effort": self.effort}
        data = _http(f"{self.base}/responses", self.headers, body)
        text = "".join(
            c.get("text", "")
            for item in data.get("output", [])
            if item.get("type") == "message"
            for c in item.get("content", [])
            if c.get("type") == "output_text"
        )
        usage = data.get("usage", {})
        reasoning = (usage.get("output_tokens_details") or {}).get("reasoning_tokens", 0)
        return text, usage.get("input_tokens", 0), usage.get("output_tokens", 0) - reasoning, reasoning


class Oracle:
    """Answers perfectly in each pipeline's format: validates prompts, parsing and scoring for free."""

    model = "oracle"

    def __init__(self, datasets: list[Dataset]):
        self.by_task = {d.task: d for d in datasets}

    def __call__(self, prompt: str) -> tuple[str, int, int, int]:
        ds = next(d for task, d in self.by_task.items() if prompt.startswith(task))
        if "JSON array of the matching records." in prompt:
            text = json.dumps(ds.truth, indent=2)
        elif "JSON array of the matching records'" in prompt:
            text = json.dumps([ds.key(r) for r in ds.truth])
        else:
            positions = {id(r): i for i, r in enumerate(ds.records, start=1)}
            text = "\n".join(str(positions[id(r)]) for r in ds.truth)
        return text, len(prompt) // 4, len(text) // 4, 0


# ---------------------------------------------------------
# Pipelines & scoring
# ---------------------------------------------------------


def toon_block(value: Any) -> str:
    try:
        from toon_format import encode
    except ImportError:
        sys.exit('TOON pipelines need the official encoder: pip install "toon-format==1.2.0" (Python 3.10+)')
    return f"{TOON_PREAMBLE}\n\n```toon\n{encode(value)}\n```"


def build_prompt(ds: Dataset, pipeline: str) -> tuple[str, Any]:
    if pipeline == "slimagent":
        ctx = pack(ds.records)
        return f"{ds.task}\n{ctx.output_instructions()}\n\n{ctx.prompt}", ctx
    if pipeline == "toon_pointer":
        # Same identifier handling as SlimAgent, TOON as the format: isolates what the format contributes.
        working, id_map, id_key = _alias_rows(ds.records, DEFAULT_DROP_KEYS, drop_uuid_ids=True)
        ctx = RehydrationContext("toon", toon_block(working), id_map, id_key)
        return f"{ds.task}\n{ctx.output_instructions()}\n\n{ctx.prompt}", ctx
    if pipeline == "pretty_json_objects":
        instruction = "Return ONLY a JSON array of the matching records. No extra text."
        data = json.dumps(ds.records, indent=2)
    else:
        instruction = (
            f"Return ONLY a JSON array of the matching records' {ds.key_field} values. No extra text."
        )
        if pipeline == "toon_ids":
            data = toon_block(ds.records)
        else:
            indent = 2 if pipeline == "pretty_json_ids" else None
            separators = None if indent else (",", ":")
            data = json.dumps(ds.records, indent=indent, separators=separators)
    return f"{ds.task}\n{instruction}\n\n{data}", None


def _json_array(text: str) -> list[Any] | None:
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if not match:
        return [] if text.strip() in ("", "[]") else None
    try:
        value = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, list) else None


def _key_of(ds: Dataset, item: Any) -> Any:
    if isinstance(item, dict):
        try:
            return ds.key(item)
        except (KeyError, TypeError):
            return None
    if isinstance(item, list):
        return tuple(item)
    return item


def predicted_keys(ds: Dataset, pipeline: str, text: str, ctx: Any) -> tuple[set[Any], bool]:
    if pipeline in POINTER_PIPELINES:
        return {ds.key(r) for r in ctx.rehydrate(text)}, True
    items = _json_array(text)
    if items is None:
        return set(), False
    return {_key_of(ds, item) for item in items} - {None}, True


def score(truth: set[Any], predicted: set[Any]) -> dict[str, float]:
    tp = len(truth & predicted)
    precision = tp / len(predicted) if predicted else float(not truth)
    recall = tp / len(truth) if truth else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"exact": float(truth == predicted), "precision": precision, "recall": recall, "f1": f1}


def run_one(provider: Any, ds: Dataset, pipeline: str, trial: int) -> dict[str, Any]:
    prompt, ctx = build_prompt(ds, pipeline)
    started = time.perf_counter()
    text, tok_in, tok_out, tok_think = provider(prompt)
    keys, parsed = predicted_keys(ds, pipeline, text, ctx)
    truth = {ds.key(r) for r in ds.truth}
    return {
        "task": ds.name,
        "pipeline": pipeline,
        "trial": trial,
        "dialect": ctx.dialect if ctx else None,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "thinking_tokens": tok_think,
        "seconds": round(time.perf_counter() - started, 2),
        "parsed": parsed,
        "truth_size": len(truth),
        "missed": sorted(map(str, truth - keys)),
        "extra": sorted(map(str, keys - truth)),
        **score(truth, keys),
        "reply": text,
    }


# ---------------------------------------------------------
# Report
# ---------------------------------------------------------


def summarize(rows: list[dict[str, Any]], title: str) -> str:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[(r["task"], r["pipeline"])].append(r)

    lines = [
        f"## {title}",
        "",
        "| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    totals: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for (task, pipeline), rs in sorted(groups.items(), key=lambda kv: (kv[0][0], PIPELINES.index(kv[0][1]))):
        t_in, t_out, t_think = (
            mean(r[k] for r in rs) for k in ("input_tokens", "output_tokens", "thinking_tokens")
        )
        exact = sum(r["exact"] for r in rs)
        lines.append(
            f"| {task} | {pipeline} | {t_in:,.0f} | {t_out:,.0f} | {t_think:,.0f} | "
            f"{exact:.0f}/{len(rs)} | {mean(r['f1'] for r in rs):.3f} | {sum(not r['parsed'] for r in rs)} |"
        )
        for k, v in (("in", t_in), ("out", t_out), ("think", t_think), ("exact", exact), ("n", len(rs))):
            totals[pipeline][k] += v

    lines += [
        "",
        "| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for p in PIPELINES:
        if p in totals:
            t = totals[p]
            lines.append(
                f"| {p} | {t['in']:,.0f} | {t['out']:,.0f} | {t['think']:,.0f} "
                f"| {t['exact']:.0f}/{t['n']:.0f} |"
            )
    if "slimagent" in totals:
        s = totals["slimagent"]
        for base in (
            "toon_pointer",
            "toon_ids",
            "minified_json_ids",
            "pretty_json_ids",
            "pretty_json_objects",
        ):
            if base in totals:
                b = totals[base]
                change = (s["in"] + s["out"]) / (b["in"] + b["out"]) - 1
                billed = (s["in"] + s["out"] + s["think"]) / (b["in"] + b["out"] + b["think"]) - 1
                lines.append(
                    f"\nSlimAgent vs `{base}`: {change:+.1%} input+output tokens, "
                    f"{billed:+.1%} including thinking tokens."
                )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--provider", choices=["gemini", "openai", "oracle"], required=True)
    parser.add_argument("--model")
    parser.add_argument("--list-models", action="store_true")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--pipelines", nargs="+", choices=PIPELINES, default=list(PIPELINES))
    parser.add_argument("--thinking", help="Gemini thinkingLevel, or OpenAI reasoning effort")
    parser.add_argument("--no-save", action="store_true")
    args = parser.parse_args()

    datasets = build_all(args.seed)
    if args.provider == "oracle":
        provider: Any = Oracle(datasets)
    else:
        cls = Gemini if args.provider == "gemini" else OpenAI
        provider = cls(args.model or "", args.thinking)
        if args.list_models:
            print("\n".join(provider.list_models()))
            return
        if not args.model:
            parser.error("--model is required (see --list-models)")

    jobs = [(ds, p, t) for t in range(1, args.trials + 1) for ds in datasets for p in args.pipelines]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(lambda job: run_one(provider, *job), jobs))

    title = f"{args.provider} / {provider.model}" + (f" (thinking: {args.thinking})" if args.thinking else "")
    report = summarize(rows, title)
    print(report)
    if not args.no_save:
        RESULTS.mkdir(parents=True, exist_ok=True)
        stem = f"{datetime.now(timezone.utc):%Y-%m-%d}_{args.provider}_{provider.model.replace('/', '-')}"
        meta = {
            "provider": args.provider,
            "model": provider.model,
            "thinking": args.thinking,
            "seed": args.seed,
            "trials": args.trials,
            "utc": datetime.now(timezone.utc).isoformat(),
        }
        with open(RESULTS / f"{stem}.jsonl", "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps({**meta, **row}, ensure_ascii=False) + "\n")
        (RESULTS / f"{stem}.md").write_text(report, encoding="utf-8")
        print(f"saved {RESULTS / stem}.jsonl")


if __name__ == "__main__":
    main()
