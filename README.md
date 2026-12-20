<p align="center">
  <img src="https://raw.githubusercontent.com/smailsw/slimagent/main/docs/assets/banner.svg" alt="SlimAgent: same answers, about 45% fewer tokens" width="100%">
</p>

<p align="center">
  <a href="https://github.com/smailsw/slimagent/actions/workflows/ci.yml"><img src="https://github.com/smailsw/slimagent/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://pypi.org/project/slimagent-py/"><img src="https://img.shields.io/pypi/v/slimagent-py?color=2ee6b6" alt="PyPI"></a>
  <img src="https://img.shields.io/badge/python-3.9%E2%80%933.14-3776AB?logo=python&logoColor=white" alt="Python 3.9–3.14">
  <img src="https://img.shields.io/badge/dependencies-0-2ee6b6" alt="Zero dependencies">
  <img src="https://img.shields.io/badge/types-mypy%20strict-2a6db2" alt="mypy strict">
  <a href="https://github.com/smailsw/slimagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

<p align="center">
  <b>Cut your sub-agent token bill by ~45% without changing models.</b><br>
  SlimAgent rewrites structured data into compact formats LLMs already read fluently,<br>
  lets the model answer with tiny pointer IDs, and hands you back your full original records.
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="https://github.com/smailsw/slimagent/blob/main/METHODOLOGY.md">Methodology</a> ·
  <a href="https://github.com/smailsw/slimagent/blob/main/CONTRIBUTING.md">Contributing</a>
</p>

---

## Why

When an orchestrator agent hands a filtering, triage or extraction job to a cheaper model, most of the bill is wasted on JSON syntax:

- **Repeated keys and quotes** on every row: `{"status": "active", "plan": "pro"}` × 1,000.
- **36-character UUIDs** that cost 10–15 tokens each and mean nothing to the model.
- **Verbose answers:** the model re-types whole records (or long IDs) just to say "these ones".

SlimAgent fixes all three, deterministically, in pure Python with **zero dependencies**.

## Quickstart

```bash
pip install slimagent-py      # then: import slimagent
```

```python
from slimagent import pack

ctx = pack(users)  # 1. compress
prompt = (
    "Find all suspended users on the pro plan.\n"
    f"{ctx.output_instructions(include_reason=True)}\n\n{ctx.prompt}"
)
reply = call_any_llm(prompt)  # 2. ask a cheap model
matches = ctx.rehydrate(reply)  # 3. get full records back
```

What the model actually sees, and what comes back:

```text
Find all suspended users on the pro plan.
Return ONLY the matching _id values, one per line, formatted as <_id>: <brief reason>. No extra text.

_id,name,status,plan
1,Ana Silva,active,pro
2,Omar Haddad,suspended,pro
3,Li Chen,suspended,free
4,Sara Muller,suspended,pro
```

```python
>>> ctx.rehydrate("- 2: suspended, pro plan\n- 4: suspended, pro plan")
[{'uuid': 'c89e044d-…', 'name': 'Omar Haddad', 'status': 'suspended', 'plan': 'pro', '_agent_note': 'suspended, pro plan'},
 {'uuid': '8a86d6ba-…', 'name': 'Sara Muller', 'status': 'suspended', 'plan': 'pro', '_agent_note': 'suspended, pro plan'}]
```

The UUIDs never reached the model, yet they're back in your results. Run it yourself with [`examples/quickstart.py`](https://github.com/smailsw/slimagent/blob/main/examples/quickstart.py) (offline) or [`examples/live_gemini.py`](https://github.com/smailsw/slimagent/blob/main/examples/live_gemini.py) (real API call).

## Benchmarks

Real API token counts, with every answer checked against ground truth. Five filtering tasks, six pipelines, three trials per model, including [TOON](https://github.com/toon-format/toon) through its official encoder:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/smailsw/slimagent/main/docs/assets/benchmark-dark.svg">
  <img alt="Billed tokens relative to pretty JSON: SlimAgent 34–37% on every model, TOON 59–69%, minified JSON 62–71%" src="https://raw.githubusercontent.com/smailsw/slimagent/main/docs/assets/benchmark-light.svg" width="100%">
</picture>

| Model | Billed tokens vs TOON | vs minified JSON | vs pretty JSON | Exact matches: SlimAgent · TOON · minified |
| :--- | ---: | ---: | ---: | ---: |
| `gemini-3.5-flash-lite` | **−42.5%** | **−44.3%** | **−65.3%** | 12 · 12 · 12 /15 |
| `gemini-3.8-flash` | **−46.6%** | **−47.8%** | **−63.0%** | 15 · 15 · 15 /15 |
| `gpt-6-luna` | **−42.4%** | **−46.2%** | **−65.5%** | 15 · 14 · 14 /15 |
| `gpt-6.1-terra` | **−42.6%** | **−46.7%** | **−65.9%** | 15 · 15 · 15 /15 |

<sub>Billed = input + visible output + thinking tokens, as reported by each provider's API (2026-12-19, low thinking effort). <b>TOON</b> = `toon-format` 1.2.0 in, prompted the way its guide recommends, a JSON array of keys out. <b>Minified JSON</b> = compact JSON in, a JSON array of keys out. <b>Pretty JSON</b> = indented JSON in, matching objects out (the common naive pipeline).</sub>

**Format or ID trick?** Much of the gap above comes from what SlimAgent does *around* the format: it never sends UUIDs, and the model answers with row numbers. To separate the two, the benchmark also gives TOON that same treatment (`toon_pointer`). SlimAgent still bills 13–18% less, and less on every task: 1–9% on users, 2–12% on products, 7–15% on the service graph, 5–9% on nested orders, 23–28% on sparse logs. That wasn't true in the first version: TOON's header-plus-rows layout beat SlimAgent's old `User(...)` format on uniform tables, so uniform rows are now plain CSV. Against stock TOON, rows without UUIDs come out about even (products: −1% to +4%). Per-task numbers are in the [methodology](https://github.com/smailsw/slimagent/blob/main/METHODOLOGY.md#5-end-to-end-validation).

**Local models.** The same suite also ran on three local models through Ollama (consumer GPU, `num_ctx` 16384, 3 trials). SlimAgent was the cheapest and fastest in every case, and TOON with pointer IDs had more exact matches on all three models (15/15 vs 12/15 on `gemma4:12b` and `qwen3.8:27b`, 11/15 vs 9/15 on `gpt-oss:20b`), through `log_triage` and `orders_nested`. Shorter prompts mean less prompt processing, so the time to first token drops by about half:

| Model | Input tokens vs minified | Prefill time vs minified | Exact: SlimAgent · TOON+ptr · minified |
| :--- | ---: | ---: | ---: |
| `gemma4:12b` | −42.9% | −45% | 12 · 15 · 9 /15 |
| `gpt-oss:20b` | −44.7% | −44% | 9 · 11 · 7 /15 |
| `qwen3.8:27b` | −44.5% | −53% | 12 · 15 · 14 /15 |

<sub>Calls where prompt plus reply overflowed the context were excluded (3 on `gpt-oss:20b`), which favours the baselines on cost. Weak spots, per-model tables and the harness controls are in the [methodology](https://github.com/smailsw/slimagent/blob/main/METHODOLOGY.md#local-results-ollama).</sub>

**Honest caveats.** On sparse log triage, the smallest model (`gemini-3.5-flash-lite`) got no exact match in *any* pipeline. With SlimAgent it missed 3 of 18 rows (F1 0.909): better than TOON (0.889) and minified JSON (0.771), worse than TOON with pointer IDs (0.941) and pretty JSON (0.941–0.951). Sending those sparse rows as CSV made it worse still (F1 about 0.71 in a separate probe), so sparse rows stay `logfmt`. Local runs show the same pattern: `gemma4:12b` and `gpt-oss:20b` sometimes skip rows that match only through a field most rows don't have. TOON with pointer IDs was more accurate there, at 29–39% more tokens, and none of the four other layouts we tested fixed it reliably ([roadmap C5](https://github.com/smailsw/slimagent/blob/main/ROADMAP.md)). Small models on sparse data deserve a quick check on your own data. The data is synthetic and the tasks are filters. Every call and raw reply is in [`benchmarks/results/`](https://github.com/smailsw/slimagent/tree/main/benchmarks/results/), and the [methodology](https://github.com/smailsw/slimagent/blob/main/METHODOLOGY.md#5-end-to-end-validation) covers the design and its limits, including a bug the first run caught.

<details>
<summary><b>Reproduce in two minutes</b></summary>

```bash
git clone https://github.com/smailsw/slimagent.git && cd slimagent
cp .env.example .env                                   # add GEMINI_API_KEY / OPENAI_API_KEY
pip install "toon-format==1.2.0"                       # official TOON encoder, for the TOON baseline
python benchmarks/run.py --provider oracle             # free dry run of the whole harness
python benchmarks/run.py --provider gemini --model gemini-3.5-flash-lite --thinking low
python benchmarks/run.py --provider ollama --model gemma4:12b --thinking low   # local models, no key
python benchmarks/report.py                            # cross-model table
python benchmarks/chart.py                             # regenerate the chart above
```

The benchmark also runs on local models through Ollama (command above); the [methodology](https://github.com/smailsw/slimagent/blob/main/METHODOLOGY.md#local-models-ollama) explains how local runs avoid truncation and cache bias. The harness uses only the standard library, plus the official TOON encoder for the two TOON pipelines (skip them with `--pipelines`). Its prompts, parsing and scoring are covered by tests (`tests/test_benchmark_harness.py`).
</details>

## How it works

```mermaid
flowchart LR
    A["Your records<br/>(list of dicts)"] -->|pack| B["Compact prompt<br/>heavy IDs stripped"]
    B --> C(("Cheap LLM"))
    C -->|"2<br/>4"| D["Pointer IDs"]
    D -->|rehydrate| E["Full original records"]
```

1. **Pointer IDs.** Each row gets a tiny sequential `_id`. Heavy identifiers (`uuid`, `guid`, or a UUID primary key named `id`) are stripped from the prompt and kept in a request-scoped map.
2. **Shape-based routing.** SlimAgent picks the cheapest format that models already know from pre-training, so the prompt needs **no format explanation**:

   | Your data | Format | What the model reads |
   | :--- | :--- | :--- |
   | Uniform rows, uniform edges | `csv` | `2,Omar Haddad,suspended,pro` (under a `_id,name,status,plan` header) |
   | Sparse rows, logs | `logfmt` | `_id=65 level=error service=payments msg="upstream timeout" error_code=E504` |
   | Sparse or nested edges, calls, links | `arrow_graph` | `auth -> payments [_id=1 protocol=grpc error_rate=0.07]` |
   | Nested objects | `min_js` | `{_id:1,status:shipped,customer:{name:"Ana Silva",country:DE}}` |
   | Before/after state | `unified_diff` | `-  "plan": "free",` / `+  "plan": "pro",` |

   CSV is used only when rows are dense (average key coverage of 0.80 or more). Sparse rows stay `logfmt`, because small models lose count of empty commas.

3. **Zero-regression guardrail.** If the encoded text isn't strictly smaller than minified JSON, SlimAgent sends minified JSON instead. Pass `measure=` to compare in real tokens.
4. **Forgiving rehydration.** It parses `7`, `7: reason`, `- 7`, `**7**`, `` `7` ``, `_id: 7`, `#7 - note`, `7, 14, 21` and code fences, and ignores filler text, duplicates and hallucinated IDs.

## Features

- **Zero dependencies.** Standard library only, Python 3.9–3.14, typed (`mypy --strict`).
- **Lossless where it matters.** Values that could be misread (`"true"`, `"123"`, `"Smith, Jr."`) are quoted, keys are never renamed, and `None` stays distinct from `""`.
- **Safe by design.** No global state, inputs are never mutated, and every `pack()` returns an isolated context.
- **Collision-proof.** Already have an `_id` field (hello, MongoDB)? The synthetic key becomes `__id`, and the instructions follow.
- **Provider-agnostic.** It's just a string in and a string out. Tested on Gemini and OpenAI, and it works with any chat model.

## API

```python
pack(payload, *, name=None, prev_payload=None, alias_ids=True,
     drop_keys=("uuid", "guid"), drop_uuid_ids=True, measure=len) -> RehydrationContext
```

| Argument | Default | Purpose |
| :--- | :--- | :--- |
| `name` | `None` | Deprecated and ignored (emits `DeprecationWarning`). It named rows in the removed `constructor` format. |
| `prev_payload` | `None` | Send a Git-style diff against a previous payload instead. |
| `alias_ids` | `True` | Add sequential pointer IDs and keep originals for `rehydrate`. |
| `drop_keys` | `("uuid", "guid")` | Heavy ID fields to strip (case-insensitive). Add `"_id"` for MongoDB. |
| `drop_uuid_ids` | `True` | Also strip a key named `id` when every row holds a unique UUID there. References like `user_id` are kept. |
| `measure` | `len` | Sizer for the guardrail, e.g. `lambda s: len(enc.encode(s))`. |

`RehydrationContext` exposes `.prompt`, `.dialect`, `.id_key`, `.output_instructions(include_reason=False)` and `.rehydrate(reply, strict=False)`. IDs in the reply that were never sent are skipped and listed in `.rejected` after each call; with `strict=True` they raise `UnknownIDError` (a `ValueError`) instead.

**In production:** use `strict=True` when the next step writes data or takes an action (updates records, sends messages, deletes anything). For read-only steps such as summaries or triage views, the default is fine, but log `ctx.rejected`. A non-empty list there usually means the prompt or the model has drifted.

## When not to use it

- **Tiny tables with no heavy IDs, when you don't need pointer replies.** The `_id` column costs ~3 tokens per row, so plain JSON can be cheaper. Use `alias_ids=False`.
- **Answers that must quote a stripped identifier.** The model never sees the UUIDs; only `rehydrate` restores them.
- **Privacy.** SlimAgent strips identifiers to save tokens. It is not a redaction tool.

## FAQ

**Will a small model understand these formats?** That's exactly what the benchmark tests: accuracy matched or beat minified JSON on all four models. These formats are everywhere in training data (Python and JS code, Linux logs, Git diffs), so no explanation is needed in the prompt.

**Is it lossy?** The prompt drops heavy identifiers (by design) and `None` fields in some formats. Your records are never modified, and `rehydrate()` returns them complete.

**Does it work with streaming, LangChain, agents...?** Yes: `pack()` produces a string, and `rehydrate()` takes the model's final text. Wire it into any framework.

## Roadmap

Next up: column projection, the effect of input format on reasoning-token spend, cache-friendly layouts, model-aware routing, a 10,000-row scale study and an MCP tool-result middleware. Each item comes with a hypothesis, the benchmark that decides it, and its API cost. See [ROADMAP.md](https://github.com/smailsw/slimagent/blob/main/ROADMAP.md).

## Contributing

Benchmark results on new models are the most valuable first contribution. See [CONTRIBUTING.md](https://github.com/smailsw/slimagent/blob/main/CONTRIBUTING.md). Run the checks with `pytest`, `ruff check .` and `mypy --strict slimagent`.

If SlimAgent saves you tokens, **a star helps others find it.** ⭐

## License

[MIT](https://github.com/smailsw/slimagent/blob/main/LICENSE)
