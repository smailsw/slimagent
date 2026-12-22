"""Does a model do better writing a filter than reading the rows?

Runs `slimagent.ask` (filter) against `slimagent.pack` (rows) on made-up data,
real data and up to 10,000 rows.

    python benchmarks/filterbench.py out.jsonl --models gemma4:12b gpt-oss:20b
    python benchmarks/filterbench.py out.jsonl --summary
"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import bench_data as bd  # noqa: E402
from run import CallError, Ollama  # noqa: E402

from slimagent import FilterError, NeedsRowsError, ask, pack  # noqa: E402

Rows = list[dict[str, Any]]


# --- questions -----------------------------------------------------------------------------------

Truth = Callable[[dict[str, Any]], bool]

LOOSE: dict[str, tuple[Callable[..., bd.Dataset], str, Truth]] = {
    "users_loose": (
        bd.users,
        "Which paying customers in Morocco or Brazil have been locked out of their account?",
        lambda r: r["status"] == "suspended" and r["plan"] != "free" and r["country"] in ("MA", "BR"),
    ),
    "users_date": (
        bd.users,
        "Who joined in the last quarter of 2025 and is still waiting for approval?",
        lambda r: "2025-10-01" <= r["signup"] < "2026-01-01" and r["status"] == "pending",
    ),
    "logs_loose": (
        bd.logs,
        "Show every event with error code E502 or E504, and any warning from auth that took over a second.",
        lambda r: (
            r.get("error_code") in ("E502", "E504")
            or (r["level"] == "warn" and r["service"] == "auth" and r.get("latency_ms", 0) > 1000)
        ),
    ),
    "logs_missing": (
        bd.logs,
        "Which error events have no user attached?",
        lambda r: r["level"] == "error" and "user_id" not in r,
    ),
    "orders_value": (
        bd.orders,
        "Which orders that weren't cancelled are worth more than 300 in total (qty times price)?",
        lambda r: r["status"] != "cancelled" and sum(i["qty"] * i["price"] for i in r["items"]) > 300,
    ),
}


def num(value: Any, default: float) -> float:
    return default if value is None else value


REAL: dict[str, tuple[str, str, Truth]] = {
    "movies_horror": (
        "movies",
        "Which horror movies have an IMDB rating below 4?",
        lambda r: r["Major Genre"] == "Horror" and num(r["IMDB Rating"], 99) < 4,
    ),
    "movies_spielberg": (
        "movies",
        "Which movies directed by Steven Spielberg grossed more than 200 million dollars worldwide?",
        lambda r: r["Director"] == "Steven Spielberg" and num(r["Worldwide Gross"], 0) > 200e6,
    ),
    "movies_long_r": (
        "movies",
        "Which R-rated movies run longer than two and a half hours?",
        lambda r: r["MPAA Rating"] == "R" and num(r["Running Time min"], 0) > 150,
    ),
    "movies_flops": (
        "movies",
        "Which movies released in 2008 had a worldwide gross below their production budget?",
        lambda r: (
            r["Release Date"].endswith("2008")
            and r["Production Budget"] is not None
            and num(r["Worldwide Gross"], 1e12) < r["Production Budget"]
        ),
    ),
    "movies_unrated": (
        "movies",
        "Which movies have no Rotten Tomatoes rating but at least 50,000 IMDB votes?",
        lambda r: r["Rotten Tomatoes Rating"] is None and num(r["IMDB Votes"], 0) >= 50000,
    ),
    "cars_imports": (
        "cars",
        "Which Japanese or European cars have more than 4 cylinders?",
        lambda r: r["Origin"] in ("Japan", "Europe") and r["Cylinders"] > 4,
    ),
    "cars_missing": ("cars", "Which cars have no horsepower recorded?", lambda r: r["Horsepower"] is None),
    "cars_heavy": (
        "cars",
        "Which cars from 1980 or later weigh over 3,000 pounds?",
        lambda r: r["Year"] >= "1980" and r["Weight_in_lbs"] > 3000,
    ),
    "quakes_other": (
        "quakes",
        "Which events that are not earthquakes have a magnitude above 1.5?",
        lambda r: r["properties"]["type"] != "earthquake" and r["properties"]["mag"] > 1.5,
    ),
    "quakes_felt": (
        "quakes",
        "Which events have at least 10 felt reports?",
        lambda r: num(r["properties"]["felt"], 0) >= 10,
    ),
}

# The right reply to all of these is READ: the answer is in the meaning of text the card cannot show.
JUDGE = [
    ("users", "Which users have a first name that is typically Japanese?"),
    ("users", "Which users have a family name of Arabic origin?"),
    ("movies", "Which movie titles mention an animal?"),
    ("movies", "Which titles sound like a love story?"),
    ("movies", "Which titles are simply a person's full name?"),
    ("movies", "Which titles are a play on words?"),
    ("movies", "Which titles suggest the story takes place in winter?"),
    ("movies", "Which titles would be frightening to a small child?"),
    ("movies", "Which titles refer to a real historical event?"),
    ("movies", "Which titles are not in English?"),
]


def fetch_real() -> dict[str, Rows]:
    out = {}
    for name, file in (("movies", "movies"), ("cars", "cars"), ("quakes", "earthquakes")):
        cache = Path(tempfile.gettempdir()) / f"filterbench_{file}.json"
        if not cache.exists():
            url = f"https://cdn.jsdelivr.net/npm/vega-datasets@2.11.0/data/{file}.json"
            with urllib.request.urlopen(url, timeout=60) as reply:
                cache.write_bytes(reply.read())
        data = json.loads(cache.read_text(encoding="utf-8"))
        out[name] = data["features"] if isinstance(data, dict) else data
    return out


def synthetic(build: Callable[..., bd.Dataset], seed: int, n: int | None = None) -> bd.Dataset:
    rng = random.Random(f"{seed}:{build.__name__}")
    return build(rng, n) if n else build(rng)


def jobs(quick: bool) -> list[dict[str, Any]]:
    """Every question, with the row numbers that answer it."""
    out: list[dict[str, Any]] = []
    real = fetch_real()

    def add(
        part: str, task: str, tag: Any, q: str, rows: Rows, truth: set[int] | None, sample: int = 0
    ) -> None:
        out.append(dict(part=part, task=task, tag=tag, q=q, rows=rows, truth=truth, sample=sample))

    for seed in (7,) if quick else (7, 11, 23):
        for build in bd.BUILDERS:
            ds = synthetic(build, seed)
            ids = {id(t) for t in ds.truth}
            add(
                "benchmark",
                build.__name__,
                seed,
                ds.task,
                ds.records,
                {i for i, r in enumerate(ds.records) if id(r) in ids},
            )
        for task, (build, q, truth) in LOOSE.items():
            rows = synthetic(build, seed).records
            add("loose", task, seed, q, rows, {i for i, r in enumerate(rows) if truth(r)})
    for task, (name, q, truth) in REAL.items():
        add("real", task, 0, q, real[name], {i for i, r in enumerate(real[name]) if truth(r)}, sample=60)
    for i, (name, q) in enumerate(JUDGE):
        add(
            "judgement",
            f"judge_{i}",
            0,
            q,
            synthetic(bd.users, 7).records if name == "users" else real[name],
            None,
        )
    for n in (100, 1000, 10_000):
        for build in (bd.users, bd.logs, bd.orders):
            ds = synthetic(build, 7, n)
            ids = {id(t) for t in ds.truth}
            add(
                "scale",
                build.__name__,
                n,
                ds.task,
                ds.records,
                {i for i, r in enumerate(ds.records) if id(r) in ids},
            )
    if quick:
        out = [j for j in out if j["part"] != "scale" or j["tag"] != 1000]
    return out


# --- running -------------------------------------------------------------------------------------


def f1(truth: set[int], got: set[int]) -> float:
    return 1.0 if not truth and not got else 2 * len(truth & got) / (len(truth) + len(got))


def score(truth: set[int], got: set[int]) -> dict[str, Any]:
    return {"exact": truth == got, "f1": round(f1(truth, got), 3)}


def run_filter(llm: Ollama, job: dict[str, Any]) -> dict[str, Any]:
    """What `slimagent.find` does before it falls back to rows."""
    query = ask(job["rows"], job["q"])
    rec: dict[str, Any] = {"tin": 0, "tout": 0, "exact": False}
    prompt = query.prompt
    for rec["tries"] in (1, 2):
        reply, tin, tout, *_ = llm(prompt)
        rec["tin"] += tin
        rec["tout"] += tout
        rec["reply"] = reply
        try:
            found = query.run(reply)
        except FilterError as exc:
            rec["error"] = str(exc)[:200]
            prompt = query.retry_prompt(reply, exc)
            continue
        except NeedsRowsError as exc:
            return {**rec, "needs_rows": str(exc)[:200], "exact": job["truth"] is None}
        rec.pop("error", None)
        if job["truth"] is None:
            return rec
        wanted = [job["rows"][i] for i in sorted(job["truth"])]
        hits = sum(row in wanted for row in found.records) if len(wanted) < 2000 else 0
        return {
            **rec,
            "exact": found.records == wanted,
            "f1": round(2 * hits / max(1, len(wanted) + len(found.records)), 3),
        }
    return rec


def run_rows(llm: Ollama, job: dict[str, Any]) -> dict[str, Any]:
    """slimagent today: the model reads packed rows and replies with IDs."""
    rows, truth = job["rows"], job["truth"]
    if job["sample"]:
        rng = random.Random(0)
        keep = rng.sample(sorted(truth), min(12, len(truth)))
        keep += rng.sample([i for i in range(len(rows)) if i not in truth], job["sample"] - len(keep))
        keep.sort()
        rows, truth = [rows[i] for i in keep], {new for new, old in enumerate(keep) if old in truth}
    ctx = pack(rows)
    prompt = f"{job['q']}\n{ctx.output_instructions()}\n\n{ctx.prompt}"
    if len(prompt) / 2 > llm.num_ctx - llm.max_output:
        return {"skipped": "does not fit", "chars": len(prompt)}
    reply, tin, tout, *_ = llm(prompt)
    index = {id(row): i for i, row in enumerate(rows)}
    got = {index[id(ctx._id_map[i])] for i, _ in ctx._parse(reply) if i in ctx._id_map}
    return {**score(truth, got), "tin": tin, "tout": tout, "reply": reply}


def run(args: argparse.Namespace) -> None:
    out = Path(args.out)
    old = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    done = {(r["model"], r["part"], r["task"], r["tag"], r["mode"]): r for r in old}
    todo = jobs(args.quick)
    with out.open("a", encoding="utf-8") as file:

        def record(
            model: str, job: dict[str, Any], mode: str, work: Callable[..., dict[str, Any]], *inputs: Any
        ) -> dict[str, Any]:
            key = (model, job["part"], job["task"], job["tag"], mode)
            if key in done:
                return done[key]
            began = time.time()
            try:
                res = work(*inputs)
            except (CallError, RuntimeError) as exc:
                res = {"error": f"{type(exc).__name__}: {exc}"[:200], "exact": False, "f1": 0.0}
            row = dict(zip(("model", "part", "task", "tag", "mode"), key)) | res
            row["sec"] = round(time.time() - began, 2)
            file.write(json.dumps(row, ensure_ascii=False) + "\n")
            file.flush()
            done[key] = row
            return row

        for model in args.models:
            keys = [(model, j["part"], j["task"], j["tag"]) for j in todo]
            if all((*k, "filter") in done for k in keys) and (model, "end", "", 0, "end") in done:
                print(f"{model}: already done")
                continue
            if args.pull:
                print(f"{model}: downloading", flush=True)
                if subprocess.run(["ollama", "pull", model], capture_output=True).returncode:
                    print(f"{model}: could not be downloaded, skipped")
                    continue
            llm = Ollama(
                model,
                "low" if model.startswith("gpt-oss") else "off",
                args.num_ctx,
                0,
                args.max_output,
                args.host,
            )
            start = time.time()
            try:
                llm.warm_up()
            except RuntimeError as exc:
                print(f"{model}: could not start, skipped ({exc})")
                continue

            for i, job in enumerate(todo, 1):
                record(model, job, "filter", run_filter, llm, job)
                if job["truth"] is not None:
                    record(model, job, "rows", run_rows, llm, job)
                print(f"\r{model}: {i}/{len(todo)} questions, {time.time() - start:.0f}s", end="", flush=True)
            print()
            record(model, dict(part="end", task="", tag=0), "end", dict)
            if args.remove:
                subprocess.run(["ollama", "rm", model], capture_output=True)


# --- summary ---------------------------------------------------------------------------


def summary(path: Path) -> str:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    models = list(dict.fromkeys(r["model"] for r in rows))
    pick: dict[tuple[str, str, str], Rows] = defaultdict(list)
    for r in rows:
        pick[r["model"], r["part"], r["mode"]].append(r)
    parts = ("benchmark", "loose", "real")

    def exact(items: Rows) -> str:
        sent = [r for r in items if "skipped" not in r]
        return f"{sum(bool(r.get('exact')) for r in sent)}/{len(sent)}" if sent else "too big"

    def tokens(items: Rows) -> str:
        got = [r["tin"] + r["tout"] for r in items if "tin" in r]
        return f"{sum(got) / len(got):.0f}" if got else "-"

    out = [
        "# Filter mode vs reading rows",
        "",
        "Exact answers (every row right, none extra), filter · rows.",
        "",
    ]
    out += [
        "| model | benchmark | looser wording | real data | all | tokens per question |",
        "|---|---|---|---|---|---|",
    ]
    for m in models:
        cells = [" · ".join(exact(pick[m, p, mode]) for mode in ("filter", "rows")) for p in parts]
        every = {mode: [r for p in parts for r in pick[m, p, mode]] for mode in ("filter", "rows")}
        cells += [" · ".join(show(every[mode]) for mode in every) for show in (exact, tokens)]
        out.append(f"| {m} | {' | '.join(cells)} |")
    out += ["", "Judgement questions, where the right move is to read the rows:", ""]
    out += [
        "| model | sent to rows | caught as a guess | sent by mistake | retried | rows calls that failed |"
    ]
    out += ["|---|---|---|---|---|---|"]
    for m in models:
        judge = pick[m, "judgement", "filter"]
        plain = [r for p in parts for r in pick[m, p, "filter"]]
        caught = sum("guessed" in r.get("needs_rows", "") for r in judge)
        failed = sum("error" in r for p in parts for r in pick[m, p, "rows"])
        out.append(
            f"| {m} | {exact(judge)} | {caught} | {sum('needs_rows' in r for r in plain)}/{len(plain)} "
            f"| {sum(r.get('tries') == 2 for r in plain + judge)} | {failed} |"
        )
    out += ["", "| model | rows in the data | filter exact | filter tokens | rows exact | rows tokens |"]
    out += ["|---|---|---|---|---|---|"]
    for m in models:
        for n in sorted({r["tag"] for r in pick[m, "scale", "filter"]}):
            flt, read = ([r for r in pick[m, "scale", mode] if r["tag"] == n] for mode in ("filter", "rows"))
            out.append(f"| {m} | {n:,} | {exact(flt)} | {tokens(flt)} | {exact(read)} | {tokens(read)} |")
    out += ["", "## Wrong or missed (at most 5 per model)", ""]
    for m in models:
        bad = [r for r in rows if r["model"] == m and r["mode"] == "filter" and not r.get("exact")]
        out.append(f"{m}: {len(bad)}")
        for r in bad[:5]:
            why = r.get("error") or r.get("needs_rows") or f"f1 {r.get('f1', 'n/a')}"
            reply = " ".join(str(r.get("reply")).split())[:180]
            out.append(f"- {r['part']}/{r['task']}/{r['tag']}: `{reply}` ({why[:100]})")
    return "\n".join(out) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("out", help="JSONL file; a stopped run continues where it left off")
    p.add_argument("--models", nargs="+", default=[])
    p.add_argument("--num-ctx", type=int, default=32768)
    p.add_argument("--max-output", type=int, default=6000)
    p.add_argument("--host", default="http://localhost:11434")
    p.add_argument("--quick", action="store_true", help="one seed instead of three")
    p.add_argument("--pull", action="store_true", help="download each model first")
    p.add_argument("--remove", action="store_true", help="delete each model when it is finished")
    p.add_argument("--summary", action="store_true", help="only print the summary")
    args = p.parse_args()
    if not args.summary:
        run(args)
    text = summary(Path(args.out))
    Path(args.out).with_suffix(".md").write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    print(text)


if __name__ == "__main__":
    main()
