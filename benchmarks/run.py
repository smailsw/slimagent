"""
End-to-end SlimAgent benchmark against real model APIs (standard library only, plus the
official `toon-format` encoder for the two TOON pipelines: pip install "toon-format==1.2.0").

    python benchmarks/run.py --provider oracle                       # free dry run of the harness
    python benchmarks/run.py --provider gemini --list-models
    python benchmarks/run.py --provider gemini --model <id> --trials 3
    python benchmarks/run.py --provider openai --model <id> --trials 3
    python benchmarks/run.py --provider ollama --model gemma4:12b --trials 3   # local, no key

Keys come from GEMINI_API_KEY / OPENAI_API_KEY, or a git-ignored `.env` in the repo root.
Every call is written to benchmarks/results/<date>_<provider>_<model>.jsonl with the raw reply,
and an aggregated Markdown table next to it.
"""

from __future__ import annotations

import argparse
import json
import os
import random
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


def _http(
    url: str, headers: dict[str, str], body: dict[str, Any] | None = None, timeout: int = 180
) -> dict[str, Any]:
    data = None if body is None else json.dumps(body).encode()
    for attempt in range(6):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < 5:
                time.sleep(2**attempt * 2)
                continue
            raise RuntimeError(f"HTTP {exc.code} from {url.split('?')[0]}: {exc.read()[:500]!r}") from exc
    raise AssertionError("unreachable")


# ---------------------------------------------------------
# Providers: each returns (text, input_tokens, visible_output_tokens, thinking_tokens), optionally
# followed by a dict of extra fields recorded in the result row (local timings and the like).
# ---------------------------------------------------------


class CallError(RuntimeError):
    """A call that is invalid as a measurement (e.g. a truncated prompt): recorded, never scored."""

    def __init__(self, message: str, extra: dict[str, Any] | None = None):
        super().__init__(message)
        self.extra = extra or {}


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


class Ollama:
    """Local models through Ollama's /api/chat (non-streaming), with the controls a fair run needs."""

    NS = 1e9
    HEADROOM = 256  # a prompt this close to num_ctx is treated as (possibly) truncated
    THINK_LEVELS = ("low", "medium", "high")
    THINK_OFF = ("off", "none", "false", "0")

    def __init__(self, model: str, thinking: str | None, num_ctx: int, seed: int, max_output: int, host: str):
        self.model, self.thinking, self.num_ctx = model, thinking, num_ctx
        self.seed, self.max_output, self.base = seed, max_output, host.rstrip("/")
        if thinking and thinking.lower() not in self.THINK_LEVELS + self.THINK_OFF:
            sys.exit(f"--thinking for ollama must be one of {', '.join(self.THINK_LEVELS + self.THINK_OFF)}")

    def list_models(self) -> list[str]:
        return sorted(m["name"] for m in _http(f"{self.base}/api/tags", {}, timeout=30)["models"])

    def think_param(self) -> bool | str | None:
        """Ollama's `think`: gpt-oss only takes a level, other thinking models take a boolean."""
        if not self.thinking:
            return None
        level = self.thinking.lower()
        if level in self.THINK_OFF:
            return False
        return level if self.model.startswith("gpt-oss") else True

    def _chat(self, messages: list[dict[str, str]], think: bool | str | None) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0,
                "seed": self.seed,
                "num_ctx": self.num_ctx,
                "num_predict": self.max_output,
            },
        }
        if think is not None:
            body["think"] = think
        return _http(f"{self.base}/api/chat", {}, body, timeout=3600)

    def warm_up(self) -> None:
        """One discarded call so model load time never lands on the first measured prompt."""
        self._chat([{"role": "user", "content": "Reply with OK."}], think=False)

    def __call__(self, prompt: str) -> tuple[str, int, int, int, dict[str, Any]]:
        think, notes = self.think_param(), {}
        try:
            data = self._chat([{"role": "user", "content": prompt}], think)
        except RuntimeError as exc:
            if think is None or "think" not in str(exc):
                raise
            notes["think_dropped"] = True  # this model rejects `think`: retried once without it
            data = self._chat([{"role": "user", "content": prompt}], None)
        return parse_chat_response(data, self.num_ctx, self.HEADROOM, notes)


def parse_chat_response(
    data: dict[str, Any], num_ctx: int, headroom: int = 256, notes: dict[str, Any] | None = None
) -> tuple[str, int, int, int, dict[str, Any]]:
    """Ollama /api/chat reply -> provider tuple. Raises CallError when the call cannot be trusted."""
    tok_in, tok_out = data.get("prompt_eval_count", 0), data.get("eval_count", 0)
    message = data.get("message", {})
    ns = Ollama.NS
    extra = {
        **(notes or {}),
        "num_ctx": num_ctx,
        "prefill_seconds": round(data.get("prompt_eval_duration", 0) / ns, 3),
        "decode_seconds": round(data.get("eval_duration", 0) / ns, 3),
        "load_seconds": round(data.get("load_duration", 0) / ns, 3),
        "thinking_chars": len(message.get("thinking") or ""),
        # Ollama reports one eval_count: reasoning tokens are inside output_tokens, thinking_tokens stays 0.
        "eval_count_includes_reasoning": True,
        "done_reason": data.get("done_reason"),
    }
    if tok_in >= num_ctx - headroom:
        raise CallError(
            f"prompt used {tok_in} of num_ctx={num_ctx}: Ollama may have truncated it; raise --num-ctx", extra
        )
    if tok_in + tok_out >= num_ctx:
        raise CallError(
            f"prompt+reply reached num_ctx={num_ctx}: context was shifted; raise --num-ctx", extra
        )
    if data.get("done_reason") == "length":
        raise CallError(f"reply stopped at the --max-output limit ({tok_out} tokens)", extra)
    return message.get("content", ""), tok_in, tok_out, 0, extra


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
    base = {"task": ds.name, "pipeline": pipeline, "trial": trial, "dialect": ctx.dialect if ctx else None}
    try:
        text, tok_in, tok_out, tok_think, *rest = provider(prompt)
    except CallError as exc:
        return {**base, "error": str(exc), "seconds": round(time.perf_counter() - started, 2), **exc.extra}
    keys, parsed = predicted_keys(ds, pipeline, text, ctx)
    truth = {ds.key(r) for r in ds.truth}
    return {
        **base,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "thinking_tokens": tok_think,
        "seconds": round(time.perf_counter() - started, 2),
        "parsed": parsed,
        "truth_size": len(truth),
        "missed": sorted(map(str, truth - keys)),
        "extra": sorted(map(str, keys - truth)),
        **score(truth, keys),
        **(rest[0] if rest else {}),
        "reply": text,
    }


def interleaved_jobs(
    datasets: list[Dataset], pipelines: list[str], trials: int, seed: int
) -> list[tuple[Dataset, str, int]]:
    """Trial-major, (task, pipeline) order shuffled per trial from the seed.

    Ollama reuses its KV cache for a repeated prompt prefix, so running the same prompt back to back
    would make later trials look faster. No (task, pipeline) pair runs twice in a row.
    """
    jobs: list[tuple[Dataset, str, int]] = []
    for trial in range(1, trials + 1):
        batch = [(ds, p, trial) for ds in datasets for p in pipelines]
        random.Random(seed * 1000 + trial).shuffle(batch)
        if jobs and len(batch) > 1 and (jobs[-1][0].name, jobs[-1][1]) == (batch[0][0].name, batch[0][1]):
            batch.append(batch.pop(0))
        jobs += batch
    return jobs


# ---------------------------------------------------------
# Report
# ---------------------------------------------------------


def summarize(rows: list[dict[str, Any]], title: str) -> str:
    errors = [r for r in rows if "error" in r]
    rows = [r for r in rows if "error" not in r]
    local = any("prefill_seconds" in r for r in rows)
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[(r["task"], r["pipeline"])].append(r)

    extra_head, extra_rule = (" Prefill s |", " ---: |") if local else ("", "")
    lines = [
        f"## {title}",
        "",
        "| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |"
        + extra_head,
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |" + extra_rule,
    ]
    totals: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for (task, pipeline), rs in sorted(groups.items(), key=lambda kv: (kv[0][0], PIPELINES.index(kv[0][1]))):
        t_in, t_out, t_think = (
            mean(r[k] for r in rs) for k in ("input_tokens", "output_tokens", "thinking_tokens")
        )
        exact = sum(r["exact"] for r in rs)
        prefill = mean(r.get("prefill_seconds", 0) for r in rs)
        lines.append(
            f"| {task} | {pipeline} | {t_in:,.0f} | {t_out:,.0f} | {t_think:,.0f} | "
            f"{exact:.0f}/{len(rs)} | {mean(r['f1'] for r in rs):.3f} | {sum(not r['parsed'] for r in rs)} |"
            + (f" {prefill:.2f} |" if local else "")
        )
        for k, v in (
            ("in", t_in),
            ("out", t_out),
            ("think", t_think),
            ("exact", exact),
            ("n", len(rs)),
            ("prefill", prefill),
        ):
            totals[pipeline][k] += v

    head = " Prefill s (sum of task means) |" if local else ""
    lines += [
        "",
        f"| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |{head}",
        f"| :--- | ---: | ---: | ---: | ---: |{extra_rule}",
    ]
    for p in PIPELINES:
        if p in totals:
            t = totals[p]
            lines.append(
                f"| {p} | {t['in']:,.0f} | {t['out']:,.0f} | {t['think']:,.0f} "
                f"| {t['exact']:.0f}/{t['n']:.0f} |" + (f" {t['prefill']:.2f} |" if local else "")
            )
    if errors:
        lines.append(f"\n{len(errors)} call(s) were invalid measurements and are excluded from the tables:")
        lines += [f"- {r['task']} / {r['pipeline']} / trial {r['trial']}: {r['error']}" for r in errors]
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
    parser.add_argument("--provider", choices=["gemini", "openai", "ollama", "oracle"], required=True)
    parser.add_argument("--model")
    parser.add_argument("--list-models", action="store_true")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--pipelines", nargs="+", choices=PIPELINES, default=list(PIPELINES))
    parser.add_argument(
        "--thinking",
        help="Gemini thinkingLevel, OpenAI reasoning effort, or Ollama think (low/medium/high, or off)",
    )
    parser.add_argument("--tasks", nargs="+", help="only these tasks (dataset names, e.g. users_filter)")
    parser.add_argument("--num-ctx", type=int, default=16384, help="ollama: context window, set explicitly")
    parser.add_argument("--max-output", type=int, default=8192, help="ollama: num_predict cap per call")
    parser.add_argument("--host", default=os.environ.get("OLLAMA_HOST", "http://localhost:11434"))
    parser.add_argument("--out-dir", type=Path, default=RESULTS, help="where results are written")
    parser.add_argument("--no-save", action="store_true")
    args = parser.parse_args()

    datasets = build_all(args.seed)
    if args.tasks:
        unknown = set(args.tasks) - {d.name for d in datasets}
        if unknown:
            parser.error(f"unknown tasks {sorted(unknown)}; choose from {[d.name for d in datasets]}")
        datasets = [d for d in datasets if d.name in args.tasks]
    if args.provider == "oracle":
        provider: Any = Oracle(datasets)
    elif args.provider == "ollama":
        host = args.host if "://" in args.host else f"http://{args.host}"
        host = host.replace("//0.0.0.0", "//localhost")  # OLLAMA_HOST is often a bind address
        if not re.search(r":\d+$", host):
            host += ":11434"
        provider = Ollama(args.model or "", args.thinking, args.num_ctx, args.seed, args.max_output, host)
        if args.list_models:
            print("\n".join(provider.list_models()))
            return
        if not args.model:
            parser.error("--model is required (see --list-models)")
    else:
        cls = Gemini if args.provider == "gemini" else OpenAI
        provider = cls(args.model or "", args.thinking)
        if args.list_models:
            print("\n".join(provider.list_models()))
            return
        if not args.model:
            parser.error("--model is required (see --list-models)")

    if args.provider == "ollama":
        # One call at a time in a shuffled order, after a discarded warm-up: see METHODOLOGY.md.
        jobs = interleaved_jobs(datasets, args.pipelines, args.trials, args.seed)
        provider.warm_up()
        rows = [run_one(provider, *job) for job in jobs]
    else:
        jobs = [(ds, p, t) for t in range(1, args.trials + 1) for ds in datasets for p in args.pipelines]
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            rows = list(pool.map(lambda job: run_one(provider, *job), jobs))

    title = f"{args.provider} / {provider.model}" + (f" (thinking: {args.thinking})" if args.thinking else "")
    report = summarize(rows, title)
    print(report)
    if not args.no_save:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        safe_model = re.sub(r"[/:\\]", "-", provider.model)
        stem = f"{datetime.now(timezone.utc):%Y-%m-%d}_{args.provider}_{safe_model}"
        meta = {
            "provider": args.provider,
            "model": provider.model,
            "thinking": args.thinking,
            "seed": args.seed,
            "trials": args.trials,
            **({"num_ctx": args.num_ctx, "temperature": 0} if args.provider == "ollama" else {}),
            "utc": datetime.now(timezone.utc).isoformat(),
        }
        with open(args.out_dir / f"{stem}.jsonl", "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps({**meta, **row}, ensure_ascii=False) + "\n")
        (args.out_dir / f"{stem}.md").write_text(report, encoding="utf-8")
        print(f"saved {args.out_dir / stem}.jsonl")


if __name__ == "__main__":
    main()
