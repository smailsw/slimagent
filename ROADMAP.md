# Roadmap

One rule since v0.1: **a change ships only with a benchmark result behind it.** Results that did not work out are kept too.

## Next: filter mode

1. **Catch more guesses.** When a question needs judgement, some models write a keyword filter instead of asking for the rows. The guess check stops part of them. To test: clearer wording, and a cheap yes/no question first.
2. **Fewer dropped conditions on small models.** 3B to 9B models lose words like "paying" or "error". To test: asking for the list of conditions before the filter.
3. **Cloud models.** Filter mode has only been measured on local models so far.
4. **Counting, sorting and grouping**, with the same locked-down interpreter.
5. **Large questions that do need reading:** filter first to shrink the rows, then read what is left.

## Later: packing

- **Send only the columns a question needs** (`pack(rows, keep=[...])`).
- **Thinking tokens by input format.** On `gemini-3.8-flash`, thinking averaged 376 tokens per call with SlimAgent and 1,030 with minified JSON. That is 15 calls per format: a hint, not a result.
- **Cache-friendly prompts** for several questions about the same rows.
- **An MCP proxy** that packs or filters tool results before they reach the model.
- **A TypeScript port** with the same test cases.

## Tried, not shipped

**Other layouts for sparse rows** (2026-12-19). Small models skip rows that match only through a field most rows do not have. Five layouts, three datasets, three trials each:

| Layout | gemma4:12b tokens | exact/9 · F1 | gpt-oss:20b tokens | exact/9 · F1 |
| :--- | ---: | ---: | ---: | ---: |
| `logfmt` (current) | 5,834 | 3 · 0.842 | 4,409 | 0 · 0.711 |
| `logfmt`, fixed keys and empty slots | 6,774 | 3 · 0.972 | 5,058 | 0 · 0.684 |
| one field per line | 6,439 | 0 · 0.938 | 4,863 | 0 · 0.442 |
| `csv` | 4,490 | 0 · 0.791 | 3,315 | 0 · 0.559 |
| TOON + pointer IDs | 7,543 | 3 · 0.961 | 6,122 | 4 · 0.762 |

None fixed it on both models. Filter mode avoids the problem, because Python never skips a row. Script: `benchmarks/experiments/c5_sparse_layout.py`.

**A second look at the filter** (2026-12-22). Showing the model a few matches and asking it to correct its filter fixed 1 answer in 240 and cost about 2.5 times the tokens.

## Out of scope

- Summarising data. Answers must stay checkable against the source records.
- Redaction. Leaving out IDs saves tokens and is not a privacy guarantee.
