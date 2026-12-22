# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.3.0] - 2026-12-22

### Added
- Filter mode. `find(records, question, llm)` shows the model only field names, types, ranges and a few values. The model writes one filter, a small interpreter runs it on every record (never `eval`), and the full records come back. It falls back to packed rows when the model asks to read them, when the filter fails twice, or when the filter contains a word the model was never shown.
- `ask()` for callers who make the model call themselves, plus `field_card()`, `Filter`, `FilterError` and `NeedsRowsError`.
- `benchmarks/filterbench.py` and a Colab notebook that compare filters with reading rows, on made-up and real data and up to 10,000 rows.

### Changed
- The README, images and roadmap now lead with filter mode. `pack()` and `rehydrate()` are unchanged.

## [0.2.1] - 2026-12-20

### Added
- `rehydrate()` now reports IDs in the reply that were never sent: they are listed in `ctx.rejected` after each call, and `rehydrate(reply, strict=True)` raises `UnknownIDError` (a `ValueError`) instead of skipping them. Default behaviour is unchanged.
- Ollama provider for the benchmark (`--provider ollama`), for local models with no API key. It sets `num_ctx` explicitly and marks a call invalid, instead of silently truncating, when the prompt or the reply reaches the context limit. Trials run in an interleaved, seeded order after a discarded warm-up call, so Ollama's prompt cache can't flatter repeated prompts. It records prefill, decode and load time per call.
- Local results for `gemma4:12b`, `gpt-oss:20b` and `qwen3.8:27b`: about 44% fewer input tokens and about half the prefill time vs minified JSON, with some accuracy weak spots (see the methodology).
- Experiment C5 (`benchmarks/experiments/c5_sparse_layout.py`): five layouts for sparse rows, tested on local models. The result was mixed: no layout reliably fixed the rows small models miss, so the encoding is unchanged. Details are in the roadmap.

## [0.2.0] - 2026-12-19

### Added
- TOON baselines in the benchmark, using the official `toon-format` 1.2.0 encoder and the prompt its guide recommends: `toon_ids` (TOON in, keys out) and `toon_pointer` (TOON with SlimAgent's ID stripping and pointer output). With the CSV change below, SlimAgent bills 42-47% fewer tokens than TOON and 13-18% fewer than TOON with pointer IDs (see the methodology).
- Risograph-style README visuals, generated from the results by `benchmarks/chart.py`.

### Changed
- Dense flat rows (and uniform graph edges) are now sent as RFC 4180 CSV, dialect `csv`, replacing the `constructor` format. On the benchmark this cut billed tokens from 39-42% to 44-48% below minified JSON, and SlimAgent is now cheaper than TOON with pointer IDs on every task. Sparse rows stay `logfmt`: a probe sending them as CSV lowered the smallest model's F1 from 0.91 to about 0.71.

### Deprecated
- `pack(name=...)` is ignored and emits a `DeprecationWarning`. It named rows in the removed `constructor` format.

## [0.1.0] - 2026-12-19

First public release. Distribution name `slimagent-py`, import name `slimagent`.

### Added
- `pack()` with five LLM-native formats (`constructor`, `logfmt`, `arrow_graph`, `min_js`, `unified_diff`), shape-based routing and a zero-regression guardrail against minified JSON (`measure=` accepts a tokenizer).
- Synthetic pointer IDs and `RehydrationContext.rehydrate()`, tolerant of bullets, code fences, `_id:` labels, bold or backtick wrapping, comma lists, filler text and hallucinated IDs.
- Heavy-identifier stripping: `drop_keys` (default `uuid`, `guid`) plus `drop_uuid_ids` for a UUID primary key named `id`.
- A collision-free synthetic key (`_id`, `__id`, ...) exposed as `ctx.id_key`.
- A reproducible benchmark (`benchmarks/`, standard library only) with results for `gemini-3.5-flash-lite`, `gemini-3.8-flash`, `gpt-6-luna` and `gpt-6.1-terra`.
- 148 tests on Python 3.9-3.14, including an offline `tiktoken` token-regression suite and tests of the benchmark harness itself.

[0.3.0]: https://github.com/smailsw/slimagent/releases/tag/v0.3.0
[0.2.1]: https://github.com/smailsw/slimagent/releases/tag/v0.2.1
[0.2.0]: https://github.com/smailsw/slimagent/releases/tag/v0.2.0
[0.1.0]: https://github.com/smailsw/slimagent/releases/tag/v0.1.0
