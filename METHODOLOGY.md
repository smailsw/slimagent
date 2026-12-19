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
     2. Flat list of dicts with average key coverage ≥ 0.80 → `csv` (a header row, then one RFC 4180 row per record). This includes uniform graph edges with `from`/`to`.
     3. List of dicts containing `(source, target)` or `(from, to)` that are sparse or have nested attributes → `arrow_graph` (`A -> B [k=v]`).
     4. Flat list of dicts with average key coverage < 0.80 → `logfmt` (`k1=v1 k2="v 2"`).
     5. List of dicts with nested values → `min_js`.
     6. Dict with nesting depth ≥ 2 → `min_js` (unquoted minified JS object literal, zero newlines).
     7. Fallback → `minified_json`.

3. **Value & key quoting**
   - `logfmt`, `min_js` and `arrow_graph` share one rule set. A bare value is emitted only if it contains no whitespace or `= " , : { } [ ] ( )` and cannot be misread as another type (`true`, `null`, `None`, `NaN`, `inf`, numerics). Everything else is JSON-quoted with `ensure_ascii=False`.
   - A key is bare only if it is an identifier (`[A-Za-z_$][A-Za-z0-9_$]*`); otherwise JSON-quoted. Keys are never renamed, so `user name` and `user_name` cannot collide.
   - `None` is omitted in `logfmt`/`min_js`/`arrow_graph` extras and an empty field in `csv` (an empty string is `""`).
   - `csv` follows RFC 4180 with its own triggers: a field is quoted only when it contains a comma, a double quote, a newline or CR, or leading/trailing whitespace, when it is an empty string, or when it is a string that looks like a number, bool or null (`"123"`, `"true"`). Header keys use the shared key rule.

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
| 4 | Escaping in `constructor` (format since replaced by `csv`) | Confirmed: `(`/`)` and tabs not quoted; type look-alikes (`"true"`, `"123"`) rendered bare. | Quote triggers extended; look-alikes quoted; escaping delegated to `json.dumps`. Synthetic IDs are emitted as integers so they stay bare. | `test_constructor_value_quoting` |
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

- **Tasks** (`benchmarks/bench_data.py`): five seeded synthetic datasets with exact ground truth, covering four formats (`csv` three times): `users_filter` (100 rows, UUIDs, `csv`), `log_triage` (120 sparse events with UUID `id`, `logfmt`), `service_graph` (60 uniform edges, `csv`), `orders_nested` (40 nested orders with an arithmetic condition, `min_js`) and `products_no_uuid` (50 rows, no heavy IDs, `csv`). A test asserts each dataset hits its intended format and has a non-trivial answer (2 rows to a third of the table).
- **Pipelines**, with the same task sentence first in every prompt:
  - `pretty_json_objects`: indented JSON in, matching objects out (the naive pipeline).
  - `pretty_json_ids` / `minified_json_ids`: JSON in, a JSON array of each record's natural key out (the strong baselines).
  - `toon_ids`: [TOON](https://github.com/toon-format/toon) in (official `toon-format` 1.2.0 encoder, default options, introduced with the line its guide recommends inside a ```` ```toon ```` fence), a JSON array of keys out.
  - `toon_pointer`: the same TOON encoding of SlimAgent's working rows (UUIDs stripped, `_id` column added), pointer IDs out, `rehydrate()` back. It isolates the format: it differs from `slimagent` only in how rows are written.
  - `slimagent`: `pack()` in, pointer IDs out, `rehydrate()` back to records.
- **Metrics:** input, visible output and thinking tokens as reported by each API's usage fields; exact match, precision, recall and F1 against the truth set; JSON parse failures.
- **Harness integrity:** an `oracle` provider answers perfectly in each pipeline's format. `tests/test_benchmark_harness.py` requires it to score 100% everywhere, so prompts, parsing and scoring are tested offline for free.
- **Runs:** 3 trials × 5 tasks × 6 pipelines per model, provider-default sampling, `--thinking low` (Gemini `thinkingLevel`, OpenAI `reasoning.effort`).

### Results (2026-12-19)

Billed tokens (input + output + thinking) for SlimAgent relative to each baseline, and exact matches out of 15 (run 4):

| Model | vs TOON + pointers | vs TOON | vs minified JSON | vs pretty JSON objects | Exact: SlimAgent / TOON + pointers / TOON / minified / pretty |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `gemini-3.5-flash-lite` | -12.9% | -42.5% | -44.3% | -65.3% | 12 · 12 · 12 · 12 · 12 |
| `gemini-3.8-flash` | -13.6% | -46.6% | -47.8% | -63.0% | 15 · 15 · 15 · 15 · 15 |
| `gpt-6-luna` | -17.1% | -42.4% | -46.2% | -65.5% | 15 · 15 · 14 · 14 · 15 |
| `gpt-6.1-terra` | -17.7% | -42.6% | -46.7% | -65.9% | 15 · 15 · 15 · 15 · 15 |

Per task, SlimAgent's billed tokens relative to each baseline (range over the four models):

| Task | SlimAgent format | vs minified JSON | vs TOON | vs TOON + pointers |
| :--- | :--- | ---: | ---: | ---: |
| `users_filter` | `csv` | -59% to -63% | -51% to -53% | -1% to -9% |
| `log_triage` | `logfmt` | -42% to -52% | -50% to -56% | -23% to -28% |
| `service_graph` | `csv` | -38% to -45% | 0% to -15% | -7% to -15% |
| `orders_nested` | `min_js` | -29% to -31% | -29% to -37% | -5% to -9% |
| `products_no_uuid` | `csv` | -25% to -37% | +3.5% to -1.4% (about even) | -2% to -12% |

Generated by `python benchmarks/report.py` (headline) and from the same `*.jsonl` files (per task). Per-task tables are in `benchmarks/results/*.md` and every call, with its raw reply, is in `*.jsonl`.

Observations:
- **Against TOON, the tabular-layout gap was closed by moving dense rows to CSV.** In run 3, with the old `constructor` and `arrow_graph` encoders, SlimAgent cost more than TOON + pointers on users (+6% to +13%), products (+10% to +14%) and the service graph (+15% to +38%), and was only 5-10% cheaper overall. With CSV on those three tasks (run 4), SlimAgent is cheaper than TOON + pointers on every task for every model, 13-18% overall (run 3: 5-10%). Against stock TOON it is 42-47% cheaper (run 3: 36-45%), but most of that gap is the dropped UUIDs and the ID-only replies, not the format. Two caveats: on `products_no_uuid` SlimAgent is about even with stock TOON (+3.5% to -1.4%), and on `users_filter` the margin over TOON + pointers is only 1-9%, so for one flat table with pointer IDs the two are close.
- **Output** shrinks the most: visible output fell 84-88% vs minified JSON keys (flash-lite 2,394 → 324 tokens, `gemini-3.8-flash` 2,900 → 350, `gpt-6-luna` 2,043 → 321, `gpt-6.1-terra` 2,043 → 291, across all runs). TOON pipelines that return keys pay the same output cost as JSON.
- **Thinking tokens fell too** where the model thinks: on `gemini-3.8-flash`, 5,645 thinking tokens across all SlimAgent calls vs 6,898 for TOON + pointers, 15,455 for minified JSON and 16,453 for TOON.
- **Accuracy matched every baseline on every model** apart from one weak spot, `log_triage` on `gemini-3.5-flash-lite`, where no pipeline was exact. All other non-exact results are single misses (`gpt-6-luna`: minified JSON 14/15, TOON 14/15). On that task SlimAgent's `logfmt` is a bit behind this run: F1 0.909 (the same 3 rows missed in every trial, as in runs 2 and 3), vs 0.941 TOON + pointers, 0.941 pretty IDs, 0.951 pretty objects, 0.889 TOON and 0.771 minified. The encoded lines were checked and are correct, and a CSV probe of the same task was worse (see the run history), so this looks like a model-reading limit on that data, partly format-dependent; test it on your own data.
- **Run 3 history:** TOON + pointers once answered with names from the `name` column (`user47`) instead of row IDs on `users_filter` (F1 0 for that trial). It did not recur in run 4: no non-exact result outside `log_triage`.
- **No-UUID data still saved:** `products_no_uuid` is now 25-37% below minified JSON on every model: CSV drops repeated keys and the reply shrinks, which more than pays for the extra `_id` column.

### Run history

- **Run 1** (archived in `benchmarks/results/archive/run1-before-uuid-id-fix/`) exposed the `id: <uuid>` bug above. The library was fixed, tests were added, and all four models were rerun on unchanged datasets and prompts.
- **Run 2**, with four pipelines, is archived in `benchmarks/results/archive/run2-before-toon-baseline/`.
- **Run 3** added the two TOON pipelines; the SlimAgent and JSON numbers moved by at most 1.7 points between runs 2 and 3. Archived in `benchmarks/results/archive/run3-before-csv/`. It showed SlimAgent behind TOON + pointers on flat uniform tables.
- **Run 4** (current results) replaced the `constructor` format with CSV for dense flat rows and sent uniform graph edges to CSV too; sparse rows stay `logfmt` and nested data stays `min_js`. All four models were rerun in full on unchanged datasets and prompts for the baselines; only the SlimAgent pipeline routing changed (`users_filter`, `service_graph`, `products_no_uuid` now go to `csv`). The JSON and TOON baseline numbers moved by at most a few points between runs 3 and 4, which is run-to-run noise (e.g. `gemini-3.8-flash` minified JSON billed 88,557 → 93,076).
- **Sparse-CSV probe:** CSV was also tried on the sparse log task (4 models × 3 trials), archived in `benchmarks/results/archive/probe-sparse-csv/`. `gemini-3.5-flash-lite` dropped to F1 ~0.71 (vs 0.909 with `logfmt`) and `gpt-6-luna` missed once, which is why sparse rows stay `logfmt`.

All runs are kept so every change is auditable.

### Limits of this evidence

- Synthetic data, one seed, five tasks, three trials per model: enough to catch format-reading failures, not a statistical guarantee.
- Filtering tasks only. Extraction, summarisation and tasks that need stripped IDs in the answer are untested.
- Two providers, two model tiers each, low thinking effort. Other models and settings may behave differently.

---

## 6. Known costs and open questions

- **Aliasing overhead:** the `_id` column costs ~3 tokens per row. With no heavy IDs *and* no need for pointer output, raw minified JSON is cheaper (offline: 30 single-key rows, 122 vs 219 tokens). Use `alias_ids=False` there.
- **Flat dicts** (depth 1) still route to `minified_json`, although `min_js` would be strictly shorter (no key quotes). Kept to match the agreed routing table.
- **Quoting is shared across `logfmt`, `min_js` and `arrow_graph`:** `:` triggers quotes there, so ISO timestamps are quoted in `logfmt`, where they don't need to be. Per-format quoting would save a few more tokens. `csv` already has its own RFC 4180 rules.
- **CSV only for dense rows.** Offline o200k token counts of the encoded data put CSV below both the old encoder and TOON (official encoder, same rows): users 2,263 vs 2,815 (old `constructor`) vs 2,468 (TOON); service graph 822 vs 1,225 (old `arrow_graph`) vs 947; products 860 vs 1,118 (old `constructor`) vs 965. Sparse rows still go to `logfmt`: a real-API probe sent the sparse log task (75% filled cells) as CSV to 4 models × 3 trials. `gemini-3.5-flash-lite` dropped to F1 ~0.71 (vs 0.909 with `logfmt`) and `gpt-6-luna` missed once; the other two were perfect. Counting empty commas is a known weak spot. Evidence: `benchmarks/results/archive/probe-sparse-csv/2026-12-19_log_triage_csv.jsonl`.
- **Unified diff** is exempt from the guardrail and can exceed the full payload when most of it changed.
