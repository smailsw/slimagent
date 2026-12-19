# SlimAgent

**Asymmetric, zero-dependency token compression for multi-agent LLM workflows.**

When an orchestrator agent delegates heavy filtering, log triage, or data extraction to a cheaper sub-agent, raw JSON burns tokens on repeated keys, quotes, and 36-character UUIDs.

SlimAgent routes your payload into compact formats LLMs already know from pre-training (constructor calls, logfmt, `A -> B` edges, unquoted JS objects, diffs), asks the sub-agent to reply only with tiny pointer IDs, and rehydrates those IDs back into your full original objects.

## Measured results

Five filtering tasks (users, sparse logs, a service graph, nested orders, products without UUIDs), each sent through four pipelines, 3 trials per model, real token counts from each provider's API (2026-12-19, low thinking effort):

| Model | Billed tokens vs minified JSON | vs pretty JSON | Exact match: SlimAgent | Exact match: minified JSON |
| :--- | ---: | ---: | ---: | ---: |
| `gemini-3.5-flash-lite` | **-39.3%** | **-62.3%** | 12/15 | 12/15 |
| `gemini-3.8-flash` | **-40.0%** | **-60.8%** | 15/15 | 15/15 |
| `gpt-6-luna` | **-40.4%** | **-62.0%** | 15/15 | 14/15 |
| `gpt-6.1-terra` | **-40.8%** | **-62.1%** | 15/15 | 15/15 |

- **Billed tokens** = input + visible output + thinking tokens.
- **Minified JSON** = compact JSON in, a JSON array of record keys out. That's the strong baseline.
- **Pretty JSON** = indented JSON in, the matching objects returned as JSON. That's the common naive pipeline.
- Every call, raw reply and per-task table is in [`benchmarks/results/`](benchmarks/results/). See [METHODOLOGY.md](METHODOLOGY.md#5-end-to-end-validation) for the design and its limits.

**Where accuracy dipped:** `gemini-3.5-flash-lite` got no exact match on the log-triage task in *any* pipeline. SlimAgent (logfmt) missed the same 3 of 18 rows in every trial (F1 0.909). That beats minified JSON (0.758) but trails pretty JSON (0.932–0.971). For the smallest models on sparse logs, check accuracy on your own data first.

**About the earlier claim:** the design notes cited 77% savings on a 25-user filter with `gemini-3.5-flash-lite`. Our 100-user version of that task measures **-68%** against the same naive baseline (pretty JSON returning objects), with 3/3 exact matches. The 77% figure was not reproduced exactly.

Reproduce it yourself:

```bash
cp .env.example .env              # add GEMINI_API_KEY / OPENAI_API_KEY
python benchmarks/run.py --provider oracle          # free dry run of the whole harness
python benchmarks/run.py --provider gemini --model gemini-3.5-flash-lite --thinking low
python benchmarks/report.py                         # cross-model table from results/*.jsonl
```

## Install

```bash
pip install -e .            # library only, zero dependencies
pip install -e ".[dev]"     # + pytest and tiktoken for the test suite
```

Python 3.9+ (tested on 3.9, 3.12, 3.13, 3.14; CI runs 3.9–3.14 on Linux, Windows and macOS).

## Quickstart

```python
from slimagent import pack

ctx = pack(raw_users, name="User")

prompt = f"Find all suspended users.\n{ctx.output_instructions(include_reason=True)}\n\n{ctx.prompt}"
# Send `prompt` to any cheap model
llm_reply = call_your_cheap_llm(prompt)

# Reconstruct the full original dicts (including stripped UUIDs)
results = ctx.rehydrate(llm_reply)
```

### Options

| Argument | Default | Purpose |
| :--- | :--- | :--- |
| `name` | `"Item"` | Constructor name in the `constructor` format. |
| `prev_payload` | `None` | Send a Git-style diff against a previous payload instead. |
| `alias_ids` | `True` | Give each row a sequential `_id` and keep originals for `rehydrate`. |
| `drop_keys` | `("uuid", "guid")` | Heavy ID fields stripped from the prompt (case-insensitive). Add `"_id"` for MongoDB documents. |
| `drop_uuid_ids` | `True` | Also strip a key named `id` when every row holds a unique UUID there. Reference fields such as `user_id` are always kept. |
| `measure` | `len` | Sizer for the guardrail. Pass `lambda s: len(enc.encode(s))` to compare in tokens. |

If your rows already have a key named `_id` that you keep, the synthetic key becomes `__id` (then `___id`, ...). `ctx.id_key` and `ctx.output_instructions()` always name the key in use.

### When not to use it

- **Small tables with no heavy IDs, when you don't need pointer replies.** The `_id` column adds about 3 tokens per row (offline: 30 one-field rows cost 219 tokens vs 122 as minified JSON). Pass `alias_ids=False`, or send JSON.
- **Tasks that must quote a stripped identifier back.** The prompt no longer contains the UUIDs; only `rehydrate` restores them.
- **Diffs:** `prev_payload` output is not size-guarded and can exceed the full payload when most of it changed.

## How it works

1. **Synthetic ID aliasing:** strips heavy identifiers and assigns sequential integer IDs (`1, 2, 3...`) in a request-scoped lookup map.
2. **Shape auto-router:** picks a format from the payload's shape: `constructor` (uniform rows), `logfmt` (sparse rows), `arrow_graph` (edges), `min_js` (nested data) or `unified_diff`.
3. **Zero-regression guardrail:** falls back to minified JSON if the encoded text isn't strictly smaller.
4. **Asymmetric rehydration:** parses `7`, `7: reason`, bullets, code fences, `_id: 7`, `**7**` or `7, 14, 21` back into full Python dicts, ignoring filler and hallucinated IDs.

## Development

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"   # macOS/Linux: .venv/bin/python
.venv/Scripts/python -m pytest
ruff check . && ruff format --check .
```

## License

MIT
