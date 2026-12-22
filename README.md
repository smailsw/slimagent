<p align="center">
  <img src="https://raw.githubusercontent.com/smailsw/slimagent/main/docs/assets/banner.svg" alt="SlimAgent: search 10,000 records with about 550 tokens" width="100%">
</p>

<p align="center">
  <a href="https://github.com/smailsw/slimagent/actions/workflows/ci.yml"><img src="https://github.com/smailsw/slimagent/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://pypi.org/project/slimagent-py/"><img src="https://img.shields.io/pypi/v/slimagent-py?color=2ee6b6" alt="PyPI"></a>
  <img src="https://img.shields.io/badge/python-3.9%E2%80%933.14-3776AB?logo=python&logoColor=white" alt="Python 3.9–3.14">
  <img src="https://img.shields.io/badge/dependencies-0-2ee6b6" alt="Zero dependencies">
  <a href="https://github.com/smailsw/slimagent/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

<p align="center">
  <b>Ask an LLM a question about thousands of records without sending it the records.</b><br>
  The model sees your field names and writes one filter. Python runs it on every record.<br>
  You get the full records back, and a filter you can read.
</p>

## Quickstart

```bash
pip install slimagent-py      # then: import slimagent
```

```python
import slimagent

found = slimagent.find(users, "Which paying customers in Morocco are suspended?", llm=ask_model)

found.records  # the matching records, complete
found.filter  # 'r["status"] == "suspended" and r["plan"] != "free" and r["country"] == "MA"'
```

`ask_model` is any function that takes a prompt and returns the reply. With a local model in [Ollama](https://ollama.com):

```python
import json, urllib.request


def ask_model(prompt):
    body = {
        "model": "gemma4:12b",
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
    }
    request = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode())
    return json.load(urllib.request.urlopen(request))["message"]["content"]
```

This is all the model sees, for 100 users or 10,000:

```text
Which paying customers in Morocco are suspended?

You cannot see the 10000 records, only their fields:
r["name"]: text, e.g. "Ana Silva", "Omar Haddad", "Li Chen"
r["status"]: text, one of "active", "suspended", "pending"
r["plan"]: text, one of "free", "pro", "team"
r["country"]: text, one of "US", "DE", "FR", "MA", "BR", "JP"
...
```

## Does it work?

The same questions, asked both ways, with every answer checked against the correct one:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/smailsw/slimagent/main/docs/assets/filter-dark.svg">
  <img alt="Exact answers. gemma4:12b: 39 of 40 with a filter, 24 of 40 reading rows. gpt-oss:20b: 37 of 40 with a filter, 21 of 40 reading rows." src="https://raw.githubusercontent.com/smailsw/slimagent/main/docs/assets/filter-light.svg" width="100%">
</picture>

- **The cost stays flat.** A question over 10,000 records took about 550 tokens, the same as over 100, and all 6 answers at that size were exact. The rows themselves would not fit in the 32,768-token context even at 1,000 records.
- **Real data too.** 10 of the 40 questions use public movie, car and earthquake data, with missing values and nested fields.
- **Smaller models are weaker.** In an earlier run, 8B and 9B models got 27 to 35 of the 40 filters right, and a 3B model got 26. They tend to drop a condition, such as "paying" in "paying customers".

Every question and raw reply is in [`benchmarks/results/filter/`](https://github.com/smailsw/slimagent/tree/main/benchmarks/results/filter). The [methodology](https://github.com/smailsw/slimagent/blob/main/METHODOLOGY.md#6-filter-mode) covers the setup and its limits.

## When a filter is not enough

"Which titles sound like a love story?" depends on what the text means, so no filter can answer it. SlimAgent then lets the model read the rows, packed small:

```text
_id,name,status,plan
1,Ana Silva,active,pro
2,Omar Haddad,suspended,pro
```

The model replies with IDs (`2`) and SlimAgent returns the full records. It switches to this when the model asks to read, when its filter fails twice, or when the filter contains a word that is neither in your question nor in the fields it was shown, which means it is guessing. `found.mode` and `found.reason` tell you what happened.

Packing also works on its own, with `pack()` and `rehydrate()`:

```python
ctx = slimagent.pack(users)
reply = ask_model(f"Find the suspended users.\n{ctx.output_instructions()}\n\n{ctx.prompt}")
records = ctx.rehydrate(reply)
```

Across four Gemini and OpenAI models it billed 44–48% fewer tokens than minified JSON and 42–47% fewer than [TOON](https://github.com/toon-format/toon), with as many exact answers or more. If TOON gets the same ID trick, the gap is 13–18%, and on local models that version of TOON was more accurate. [Details](https://github.com/smailsw/slimagent/blob/main/METHODOLOGY.md#5-end-to-end-validation).

## Know the limits

- **Some guesses get through.** In our run, all 20 questions that needed judgement went to the rows as they should, but three only because the guess check or a broken filter stopped them. Smaller models guess far more often. When a question needs judgement, pass `mode="rows"`.
- **A filter can be wrong.** It runs perfectly and still misses a condition. Read `found.filter` before you act on the result.
- **It finds records.** It does not sort, count, group or join them.
- **A few values are sent.** The prompt includes number ranges and up to 15 text values per field. `show_values=False` keeps all text values out, and then SlimAgent never sends the rows either.
- **It is not a redaction tool.** Packed rows drop UUIDs to save tokens, not to protect anyone.

**Is running a model's code safe?** SlimAgent never passes the reply to `eval`. A small interpreter allows comparisons, arithmetic, field lookups, simple loops and a few text functions. Everything else is refused, and the work per record is capped.

## API

```python
find(records, question, llm, *, mode="auto", show_values=True, max_rows_chars=200_000) -> Found
```

| Argument | Meaning |
| :--- | :--- |
| `mode` | `"auto"` reads the rows only when it has to. `"filter"` never does, and raises `NeedsRowsError` instead. `"rows"` always does. |
| `show_values` | `False` keeps text values out of the prompt. |
| `max_rows_chars` | Raises `NeedsRowsError` instead of sending a longer prompt. |

`Found` has `.records`, `.filter`, `.mode`, `.reason`, `.guessed` (values the model never saw) and `.rejected` (IDs it made up).

**Making the model call yourself** (async, batching, your own retries):

```python
query = slimagent.ask(records, question)
found = query.run(await my_client(query.prompt))  # FilterError: send query.retry_prompt(reply, error)
```

<details>
<summary><b><code>pack()</code> and <code>rehydrate()</code></b></summary>

```python
pack(payload, *, prev_payload=None, alias_ids=True, drop_keys=("uuid", "guid"),
     drop_uuid_ids=True, measure=len) -> RehydrationContext
```

| Argument | Meaning |
| :--- | :--- |
| `prev_payload` | Send a Git-style diff against an earlier payload instead. |
| `alias_ids` | Add short IDs and keep the originals for `rehydrate`. |
| `drop_keys` | ID fields to leave out of the prompt. Add `"_id"` for MongoDB. |
| `drop_uuid_ids` | Also leave out `id` when every row has a unique UUID there. |
| `measure` | How to size the text, e.g. `lambda s: len(enc.encode(s))`. |

It picks the format from the shape of the data, and uses minified JSON whenever that is smaller:

| Your data | Format | Example |
| :--- | :--- | :--- |
| Uniform rows | CSV | `2,Omar Haddad,suspended,pro` |
| Sparse rows, logs | logfmt | `_id=65 level=error service=payments error_code=E504` |
| Uneven links between things | arrows | `auth -> payments [_id=1 protocol=grpc]` |
| Nested objects | JS literal | `{_id:1,status:shipped,customer:{name:"Ana Silva"}}` |
| Before and after | diff | `-  "plan": "free",` / `+  "plan": "pro",` |

`ctx.rehydrate(reply)` accepts `7`, `7: reason`, `- 7`, `7, 14, 21` and similar. IDs that were never sent are listed in `ctx.rejected`; with `strict=True` they raise `UnknownIDError`. Use `strict=True` when the next step changes or deletes data.
</details>

<details>
<summary><b>Run the benchmarks</b></summary>

```bash
git clone https://github.com/smailsw/slimagent.git && cd slimagent
python benchmarks/filterbench.py out.jsonl --models gemma4:12b      # filter mode, local, no API key
python benchmarks/run.py --provider oracle                          # packing: free check of the harness
python benchmarks/chart.py                                          # redraw the images
```

No GPU? Open [`filter_vs_rows.ipynb`](https://colab.research.google.com/github/smailsw/slimagent/blob/main/benchmarks/filter_vs_rows.ipynb) in Colab.
</details>

## Contributing

Results from a model that is not listed yet are the most useful contribution. See [CONTRIBUTING.md](https://github.com/smailsw/slimagent/blob/main/CONTRIBUTING.md) and the [roadmap](https://github.com/smailsw/slimagent/blob/main/ROADMAP.md).

[MIT license](https://github.com/smailsw/slimagent/blob/main/LICENSE)
