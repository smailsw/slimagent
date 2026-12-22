# Contributing to SlimAgent

Thanks for helping make LLM pipelines cheaper. Bug reports, benchmark results on new models and focused pull requests are all welcome.

## Ground rules

- **Zero runtime dependencies.** The library must keep running on the Python 3.9+ standard library. Dev tools (`pytest`, `tiktoken`, `ruff`, `mypy`) are fine.
- **Evidence over claims.** A change that affects what the model sees (encoders, quoting, routing, output instructions) needs tests, and ideally a benchmark run (see below). Don't edit numbers in the README by hand: regenerate them.
- **Never regress tokens silently.** `tests/test_token_regression.py` must stay green.
- **Small, focused PRs** with a clear "why". Conventional Commit titles (`feat:`, `fix:`, `docs:`, `chore:`) are appreciated.

## Setup

```bash
git clone https://github.com/smailsw/slimagent.git
cd slimagent
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"   # macOS/Linux: .venv/bin/python
```

## Checks (the same ones CI runs)

```bash
python -m pytest
ruff check . && ruff format --check .
mypy --strict slimagent
```

## Running the benchmark

```bash
cp .env.example .env                       # add GEMINI_API_KEY and/or OPENAI_API_KEY (never commit it)
pip install "toon-format==1.2.0"           # official encoder for the TOON baseline (Python 3.10+)
python benchmarks/run.py --provider oracle # free: checks prompts, parsing and scoring
python benchmarks/run.py --provider gemini --list-models
python benchmarks/run.py --provider gemini --model <model> --thinking low --trials 3
python benchmarks/filterbench.py out.jsonl --models <ollama model>   # filter mode, local
python benchmarks/report.py                # headline table
python benchmarks/chart.py                 # regenerates the charts, banner and social-preview SVGs
```

Each run writes `benchmarks/results/<date>_<provider>_<model>.jsonl` (every call, with its raw reply) and a Markdown summary next to it. **Results from new models are a great first contribution**: open a PR with the `.jsonl` and `.md` files, plus the exact command you ran.

## Adding a new format

1. Add an `encode_<name>` function next to the others in `slimagent/__init__.py`, using `_format_key` / `_format_val` for quoting.
2. Route to it in `detect_dialect` and `pack`, keeping the zero-regression guardrail in the path.
3. Add encoder tests, a routing test, payloads to the token-regression suite, and a dataset in `benchmarks/bench_data.py` that exercises it.

## Reporting bugs

Use the bug-report template. The most useful report includes the payload shape (anonymised), `ctx.dialect`, `ctx.prompt` and the model's raw reply.

By participating you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
