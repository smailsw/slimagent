# Roadmap

SlimAgent's rule since v0.1: **an optimization ships only with a benchmark result behind it.** Every run commits its raw model replies and scores them against ground truth. Negative results are published too: v0.2.0 kept sparse rows in `logfmt` because a real-API probe showed CSV costing the smallest model 20 points of F1 ([methodology](METHODOLOGY.md)).

This page lists what comes next. Each item has a hypothesis, the measurement that decides it, and its API cost.

## Where things stand (v0.2.0)

| | |
| :--- | :--- |
| Formats | CSV, logfmt, arrow graph, JS literal, unified diff, minified-JSON fallback |
| Benchmark | 4 cloud models (2 Gemini, 2 OpenAI) and 3 local models through Ollama (`gemma4:12b`, `gpt-oss:20b`, `qwen3.8:27b`) × 5 tasks × 6 pipelines × 3 trials |
| Result | 44–48% fewer billed input tokens than minified JSON, 42–47% fewer than TOON, 13–18% fewer than TOON with the same pointer IDs. Answers unchanged. |
| Local models | About 44% fewer input tokens and about half the prompt-processing time vs minified JSON. TOON with pointer IDs had more exact matches on all three, mostly on sparse logs. |
| Cost of one full run | 360 calls (cloud): 1.64M input, 74K output and 78K thinking tokens |

Costs below are given in **run-units**, where one run-unit is that 360-call suite. Token counts are given instead of dollars because prices change and differ by provider.

## Track A: smaller input

**A1. Query-aware column projection.**
A sub-agent asked "which users are suspended?" doesn't need `email` or `signup`.
- *Change:* `pack(rows, keep=[...])` drops the columns a task can't use, before encoding. An optional heuristic matches column names against the task text.
- *Hypothesis:* on wide tables this saves more than any change of format. An explicit `keep` list is safe, while the heuristic needs evidence before it becomes a default.
- *Measure:* tokens and F1 three ways: explicit `keep`, the heuristic, and no projection.
- *Cost:* ~1 run-unit.

**A2. Tokenizer-aware delimiters.**
`,`, `\t` and `|` tokenize differently across tokenizer families, and so do quoting choices.
- *Change:* pick separators per tokenizer, measured offline with `tiktoken` and the free token-count endpoints providers offer.
- *Measure:* offline sweep, then one accuracy check.
- *Cost:* ~1 run-unit.

**A3. Dictionaries for long repeated values.**
URLs, file paths and error messages repeat across rows.
- *Change:* emit a short legend (`p1=/api/v2/orders`) and refer to it.
- *Hypothesis:* this saves tokens on long repeated strings and costs accuracy on short ones. The threshold is the result.
- *Measure:* two new tasks heavy in repeated strings.
- *Cost:* ~1 run-unit.

**A4. Time and number compaction.**
- *Change:* send ISO timestamps as one base time plus offsets, and sorted integers as deltas.
- *Hypothesis:* large savings on log-like data, with a real accuracy risk on time-window questions. This is exactly what the benchmark should decide.
- *Cost:* ~1 run-unit.

## Track B: smaller bill, not only fewer tokens

**B1. Reasoning-token spend vs input format.** *(early signal in hand)*
On `gemini-3.8-flash` in the v0.2.0 run, thinking tokens averaged 376 per call with SlimAgent, 1,030 with minified JSON and 1,097 with TOON. On `log_triage` alone the range was 544 to 4,318 depending on format. Reasoning tokens are usually billed at the output rate, so input format may change the most expensive part of the bill.
- *Caveats:* 15 calls per format, and much of the effect may come from pointer-ID replies rather than the encoding itself (TOON with pointers: 460).
- *Plan:* 10 trials instead of 3, three thinking levels, all reasoning models in the suite, and the format and reply style varied separately.
- *Cost:* ~4 run-units.

**B2. Cache-friendly layout.**
Sub-agents often ask several questions about the same table.
- *Change:* put the instructions and the table in a stable prefix and the question last, so provider prompt caching applies.
- *Measure:* billed cost from the cached-token counts providers report in usage, over 10 questions per table, against the current layout.
- *Cost:* ~2 run-units.

**B3. Cheaper replies.**
Pointer IDs already cut replies to ~20 tokens.
- *Next:* ranges (`3-7`) for contiguous answers, and a comparison of plain lists vs structured-output schemas on accuracy and billed output.
- *Cost:* ~1 run-unit.

## Track C: knowing when it's safe

**C1. Model-aware routing profiles.**
v0.2.0 found a format that the larger models read perfectly and the smallest did not (CSV on sparse rows).
- *Change:* ship profiles such as `pack(rows, profile="small")`, learned from a sweep of key coverage (0.5 to 1.0) × format × model.
- *Cost:* ~2 run-units.

**C2. Scale study.**
At what table size do pointer-ID answers start to break, and when should a caller split the table instead?
- *Measure:* 100, 1,000 and 10,000 rows on three pipelines.
- *Cost:* ~12 run-units, since input grows with rows. This is the most expensive item and the one users ask about most.

**C3. Harder tasks.**
Aggregations, joins across two tables, multi-hop graph questions and field extraction.
- *Cost:* ~1 run-unit.

**C4. More models.**
Anthropic models and open-weight models through hosted providers, about 0.25 run-units per model.
- *Cost:* ~2 run-units for 8 models.
- *Update:* three local models (`gemma4:12b`, `gpt-oss:20b`, `qwen3.8:27b`) are now in the suite through Ollama, at no API cost. They found the weak spots listed in the [methodology](METHODOLOGY.md#local-results-ollama).

**C5. Sparse-row layout.**
On sparse logs, small models skip rows that match only through a trailing sparse field: `gemini-3.5-flash-lite`, `gemma4:12b` and `gpt-oss:20b` missed the same rows (`info`-level lines matched only by "`latency_ms` above 2000"). TOON's one-field-per-line layout got them on `gemma4:12b`.
- *Hypothesis:* in `logfmt`, a field present on few rows is easy to overlook. One field per line, or a fixed key order with empty slots, may recover those rows. The extra tokens may or may not be worth it.
- *Test:* both layouts vs `logfmt` on the sparse task, across the local models.
- *Cost:* local runs, no API cost.
- *Result (2026-12-19), mixed, no library change.* Five layouts on three sparse log datasets (seeds 7, 11, 23), 3 trials each, on `gemma4:12b` and `gpt-oss:20b`. Script: `benchmarks/experiments/c5_sparse_layout.py`; raw data in `benchmarks/results/experiments/c5/`.

  | Layout | gemma tokens | gemma exact/9 · F1 | gpt-oss tokens | gpt-oss exact/9 · F1 |
  | :--- | ---: | ---: | ---: | ---: |
  | `logfmt` (current) | 5,834 | 3 · 0.842 | 4,409 | 0 · 0.711 |
  | `logfmt`, fixed keys + empty slots | 6,774 | 3 · 0.972 | 5,058 | 0 · 0.684 |
  | one field per line | 6,439 | 0 · 0.938 | 4,863 | 0 · 0.442 |
  | `csv` | 4,490 | 0 · 0.791 | 3,315 | 0 · 0.559 |
  | TOON + pointers | 7,543 | 3 · 0.961 | 6,122 | 4 · 0.762 |

  Fixed-key `logfmt` raised gemma's F1 but not its exact score. It fixed seed 7 and broke seed 11, and it did slightly worse on gpt-oss. That is not a reliable fix for 16% more tokens, so `pack()` keeps plain `logfmt`. TOON was the most accurate layout on both models, at 29–39% more tokens. Next step: test whether restating the filter rule as a per-row hint does better than changing the layout.

## Track D: where agents actually spend tokens

- **D1. MCP tool-result middleware.** A small proxy that packs JSON tool results before they enter the model's context, with `rehydrate` on the way back. Tool output is one of the largest token sinks in agent loops.
- **D2. Real-trace replay.** Measure savings on tool outputs from public agent datasets, not only synthetic tables (~2 run-units).
- **D3. Thin adapters** for common agent frameworks, kept outside the zero-dependency core.
- **D4. TypeScript port** with the same test vectors.

## Budget

| Track | Run-units | ≈ Input tokens |
| :--- | ---: | ---: |
| A. Smaller input | 4 | 6.5M |
| B. Smaller bill | 7 | 11.5M |
| C. When it's safe | 17 | 28M |
| D. Real traces | 2 | 3.3M |
| Regression suite, one run per release (×6) | 6 | 10M |
| **Total** | **36** | **≈ 60M** |

Output and thinking tokens add about 10% on top, based on the v0.2.0 run.

## How results will be reported

- The same harness: raw replies committed, ground-truth scoring and per-run archives in `benchmarks/results/`.
- A finding that doesn't hold up is written up and kept, like the sparse-CSV probe.
- A feature becomes a default only when it saves tokens without lowering accuracy on any model in the suite. Otherwise it stays opt-in.

## Out of scope

- Lossy summarization of data. That is a different tool, and SlimAgent's answers must stay checkable against the source records.
- Redaction. Stripping IDs saves tokens and is not a privacy guarantee.
