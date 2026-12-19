# Changelog

All notable changes are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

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

[0.2.0]: https://github.com/smailsw/slimagent/releases/tag/v0.2.0
[0.1.0]: https://github.com/smailsw/slimagent/releases/tag/v0.1.0
