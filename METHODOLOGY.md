# SlimAgent architecture & audit specification

This document describes the methodology, invariants, and edge-case audit for `slimagent`, and records how each audit item was resolved. Tests referenced below live in `tests/`.

---

## 1. Core thesis: asymmetric pre-training-native protocols

Most token-compression formats fail in production for two reasons:
1. **Prompt overhead trap:** inventing a novel syntax requires 100–300 tokens of system-prompt explanation, wiping out savings on short-to-medium payloads.
2. **Output fragility:** small/cheap models (8B–20B or Flash-Lite tiers) frequently break syntax when asked to *generate* unfamiliar compressed formats, even if they can *read* them accurately.

SlimAgent splits the protocol asymmetrically:
- **Input (deterministic code → LLM):** compressed into high-density dialects that appear constantly in pre-training corpora (GitHub, Linux logs, JS configs, Git diffs), requiring **zero** format explanation.
- **Output (LLM → deterministic code):** restricted to minimal pointer IDs (`7` or `7: suspended account`), eliminating JSON syntax overhead and output hallucinations.

---

## 2. Pipeline & data flow

1. **Synthetic ID aliasing (`pack`)**
   - Triggered when `payload` is a non-empty `list[dict]`, `alias_ids=True`, and `prev_payload is None`.
   - Builds a request-scoped `id_map: dict[str, dict]` mapping `"1"`, `"2"`, ... to the original dict references.
   - Drops keys in `drop_keys` (default `uuid`, `guid`; case-insensitive) from the working copy and prepends the synthetic ID as an integer.
   - With `drop_uuid_ids` (default on), also drops a key named `id` when **every** row holds a **unique** canonical UUID there: the row's primary key. Integer IDs, duplicates, missing values and reference fields (`user_id`, `parent_id`) are kept, because a task may need them.
   - The synthetic key is `_id`, unless a kept key already uses that name; then `__id`, `___id`, ... (`ctx.id_key`).
   - *Why:* a 36-char UUID costs 10–15 BPE tokens; a small integer costs 1.

2. **O(1) shape auto-router (`detect_dialect`)**
   - Samples at most the first 20 items.
   - Routing priority:
     1. `prev_payload is not None` → `unified_diff` (Git diff syntax via `difflib`).
     2. List of dicts containing `(source, target)` or `(from, to)` → `arrow_graph` (`A -> B [k=v]`).
     3. Flat list of dicts with average key coverage ≥ 0.80 → `constructor` (`# Schema: Item(k1, k2)\nItem(v1, v2)`).
     4. Flat list of dicts with average key coverage < 0.80 → `logfmt` (`k1=v1 k2="v 2"`).
     5. List of dicts with nested values → `min_js`.
     6. Dict with nesting depth ≥ 2 → `min_js` (unquoted minified JS object literal, zero newlines).
     7. Fallback → `minified_json`.

3. **Value & key quoting (all dialects)**
   - A bare value is emitted only if it contains no whitespace or `= " , : { } [ ] ( )` and cannot be misread as another type (`true`, `null`, `None`, `NaN`, `inf`, numerics). Everything else is JSON-quoted with `ensure_ascii=False`.
   - A key is bare only if it is an identifier (`[A-Za-z_$][A-Za-z0-9_$]*`); otherwise JSON-quoted. Keys are never renamed, so `user name` and `user_name` cannot collide.
   - `None` is omitted in `logfmt`/`min_js`/`arrow_graph` extras and rendered as an empty slot in `constructor` (an empty string is `""`).

4. **Zero-regression guardrail**
   - Compares `measure(encoded)` against `measure(minified JSON of the working data)`; falls back if not strictly smaller. `measure` defaults to `len`.
   - Not applied to `unified_diff`: a diff carries *what changed*, which the full state does not, so they are not interchangeable.

5. **Asymmetric rehydration (`RehydrationContext.rehydrate`)**
   - Parses LLM output line by line. Accepts an optional bullet (`-`, `*`, `+`), an optional `_id`/`id`/`<id_key>` label, `#`, `**bold**` or `` `code` `` wrapping, then the ID, then an optional `:`/`-`/dash note. Comma-only lines (`7, 14, 21`) are split.
   - Deduplicates repeated IDs (first note wins), ignores IDs not in `id_map`, ignores filler lines.
   - Returns a shallow copy of each original with `_agent_note` set when a note was given.

---

## 3. Invariants

- **Thread / async safety:** no module-level mutable state; every `pack()` call returns an isolated `RehydrationContext`. (`test_contexts_are_isolated`)
- **Non-destructive:** `pack()` and `rehydrate()` never mutate the caller's payload. Rehydrated objects are *shallow* copies: nested objects are shared with the originals. (`test_pack_and_rehydrate_do_not_mutate_input`)
- **Zero external dependencies:** pure Python 3.9+ standard library (tested on 3.9, 3.12, 3.13, 3.14; CI matrix 3.9–3.14). `pytest` and `tiktoken` are dev-only extras; the benchmark uses only `urllib`.

---

## 4. Audit results

| # | Item | Finding | Resolution | Tests |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `_id` key collision | Confirmed: a MongoDB `_id` overwrote the synthetic ID. | Synthetic key picks a free name (`__id`, ...); prompt instructions use `ctx.id_key`. `drop_keys` lets callers strip `_id` instead. | `test_existing_id_key_not_overwritten`, `test_mongo_id_can_be_dropped` |
| 2 | Nested values in list of dicts | Confirmed: fell through to `minified_json`. | Routes to `min_js`; aliasing still applies; guardrail still protects. | `test_nested_list_of_dicts_uses_min_js_and_keeps_aliasing` |
| 3 | Unsafe keys in `min_js` | Confirmed: `{user name:val}` emitted. Same issue in `logfmt` (lossy space→`_` rename), constructor headers and arrow extras. | Shared `_format_key` quotes non-identifier keys everywhere. | `test_min_js_quotes_unsafe_keys`, `test_logfmt_quotes_unsafe_keys_instead_of_renaming`, `test_constructor_header_quotes_unsafe_keys` |
| 4 | Escaping in `constructor` | Confirmed: `(`/`)` and tabs not quoted; type look-alikes (`"true"`, `"123"`) rendered bare. | Quote triggers extended; look-alikes quoted; escaping delegated to `json.dumps`. Synthetic IDs are emitted as integers so they stay bare. | `test_constructor_value_quoting` |
| 5 | Rehydration robustness | Original regex handled bullets, fences, hallucinations, duplicates, preamble. It missed `_id:7:reason`, which the original `_id:<brief explanation>` instruction invites. | Instruction now reads `<_id>: <brief reason>`; parser also accepts labels, bold/code wrapping, `#7 - note`, comma lists. | `test_rehydrate_messy_outputs` |
| 6 | Char-length vs token regression | On 23 payloads (Unicode, emoji, CJK, huge numbers, deep trees, graphs, special keys, ...) the default `len` guardrail never produced more `o200k_base` tokens than the minified JSON of the same working data. | Added `measure=` so callers can guarantee it with their tokenizer. | `tests/test_token_regression.py` |

Additional fixes found during the audit and the end-to-end benchmark:
- **UUID primary keys under `id` were not stripped** (found by the benchmark, §5). Only keys literally named `uuid`/`guid` were dropped, so log events with `id: <uuid>` kept every UUID *and* gained an `_id` column: on Gemini the SlimAgent prompt was 3% *larger* than minified JSON. Fixed by `drop_uuid_ids`; the same prompt fell from 9,929 to 5,760 tokens. (`test_uuid_primary_key_named_id_is_stripped`, `test_id_is_kept_unless_every_row_has_a_unique_uuid`, `test_uuid_reference_fields_are_kept`)
- `arrow_graph` silently dropped `from` when an edge also had `source` (and the same for `to`/`target`); endpoints were unescaped and nested extras printed as Python reprs. Now only the keys actually used as endpoints are excluded, endpoints are quoted, extras use `min_js`. (`test_arrow_graph_*`)
- Non-string dict keys crashed `drop_keys` matching (`int.lower`). (`test_non_string_keys_do_not_crash`)
- Minified JSON escaped non-ASCII as `\uXXXX`, inflating both the fallback and the guardrail baseline; now `ensure_ascii=False`.

---

## 5. End-to-end validation

Token counts alone don't prove the idea: a cheaper prompt the model misreads is worse than useless. `benchmarks/` measures both cost and accuracy against real APIs, using only the standard library.

### Design

- **Tasks** (`benchmarks/bench_data.py`): five seeded synthetic datasets with exact ground truth, one per format: `users_filter` (100 rows, UUIDs, `constructor`), `log_triage` (120 sparse events with UUID `id`, `logfmt`), `service_graph` (60 edges, `arrow_graph`), `orders_nested` (40 nested orders with an arithmetic condition, `min_js`) and `products_no_uuid` (50 rows, no heavy IDs, `constructor`). A test asserts each dataset hits its intended format and has a non-trivial answer (2 rows to a third of the table).
- **Pipelines**, with the same task sentence first in every prompt:
  - `pretty_json_objects`: indented JSON in, matching objects out (the naive pipeline).
  - `pretty_json_ids` / `minified_json_ids`: JSON in, a JSON array of each record's natural key out (the strong baselines).
  - `slimagent`: `pack()` in, pointer IDs out, `rehydrate()` back to records.
- **Metrics:** input, visible output and thinking tokens as reported by each API's usage fields; exact match, precision, recall and F1 against the truth set; JSON parse failures.
- **Harness integrity:** an `oracle` provider answers perfectly in each pipeline's format. `tests/test_benchmark_harness.py` requires it to score 100% everywhere, so prompts, parsing and scoring are tested offline for free.
- **Runs:** 3 trials × 5 tasks × 4 pipelines per model, provider-default sampling, `--thinking low` (Gemini `thinkingLevel`, OpenAI `reasoning.effort`).

### Results (2026-12-19)

| Model | Billed tokens vs minified JSON | vs pretty JSON objects | Exact match: SlimAgent / minified / pretty objects |
| :--- | ---: | ---: | ---: |
| `gemini-3.5-flash-lite` | -39.3% | -62.3% | 12/15 · 12/15 · 12/15 |
| `gemini-3.8-flash` | -40.0% | -60.8% | 15/15 · 15/15 · 15/15 |
| `gpt-6-luna` | -40.4% | -62.0% | 15/15 · 14/15 · 14/15 |
| `gpt-6.1-terra` | -40.8% | -62.1% | 15/15 · 15/15 · 15/15 |

Generated by `python benchmarks/report.py`. Per-task tables are in `benchmarks/results/*.md` and every call, with its raw reply, is in `*.jsonl`.

Observations:
- **Output** shrinks the most: visible output fell 84–88% vs minified JSON keys (e.g. 2,349 → 324 tokens on flash-lite across all runs).
- **Thinking tokens fell too** where the model thinks: on `gemini-3.8-flash`, SlimAgent prompts used 1,925 thinking tokens per round of five tasks vs 3,361 for minified JSON.
- **Accuracy matched or beat minified JSON on every model**. The one weak spot is `log_triage` on `gemini-3.5-flash-lite`: every pipeline missed the borderline `latency_ms=2079` row, and with SlimAgent the model also skipped two `level=error service=payments` rows in every trial (F1 0.909, vs 0.758 minified, 0.932 pretty IDs, 0.971 pretty objects). The encoded lines were checked and are correct; this is a model-reading limit worth testing on your own data.
- **No-UUID data still saved:** `products_no_uuid` cost less than minified JSON on every model despite the extra `_id` column: the constructor format drops repeated keys (input 1,678 → 1,435 tokens on Gemini) and the reply shrinks.

### Run history

The first run (archived in `benchmarks/results/archive/run1-before-uuid-id-fix/`) exposed the `id: <uuid>` bug above. The library was fixed, tests were added, and all four models were rerun on unchanged datasets and prompts. Both runs are kept so the change is auditable.

### Limits of this evidence

- Synthetic data, one seed, five tasks, three trials per model: enough to catch format-reading failures, not a statistical guarantee.
- Filtering tasks only. Extraction, summarisation and tasks that need stripped IDs in the answer are untested.
- Two providers, two model tiers each, low thinking effort. Other models and settings may behave differently.

---

## 6. Known costs and open questions

- **Aliasing overhead:** the `_id` column costs ~3 tokens per row. With no heavy IDs *and* no need for pointer output, raw minified JSON is cheaper (offline: 30 single-key rows, 122 vs 219 tokens). Use `alias_ids=False` there.
- **Flat dicts** (depth 1) still route to `minified_json`, although `min_js` would be strictly shorter (no key quotes). Kept to match the agreed routing table.
- **Quoting is shared across formats:** `:` triggers quotes everywhere, so ISO timestamps are quoted in `logfmt`, where they don't need to be. Per-format quoting would save a few more tokens.
- **Unified diff** is exempt from the guardrail and can exceed the full payload when most of it changed.
