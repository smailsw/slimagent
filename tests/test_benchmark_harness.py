"""The benchmark harness itself must be trustworthy: datasets, prompts, parsing and scoring."""

import importlib.util
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmarks"))

from bench_data import build_all  # noqa: E402
from run import (  # noqa: E402
    PIPELINES,
    CallError,
    Ollama,
    Oracle,
    build_prompt,
    interleaved_jobs,
    parse_chat_response,
    predicted_keys,
    run_one,
    score,
    summarize,
)

from slimagent import pack  # noqa: E402

DATASETS = build_all(seed=7)
HAS_TOON = importlib.util.find_spec("toon_format") is not None
needs_toon = pytest.mark.skipif(not HAS_TOON, reason="toon-format needs Python 3.10+")
PIPELINE_PARAMS = [pytest.param(p, marks=needs_toon) if p.startswith("toon") else p for p in PIPELINES]


def test_datasets_are_deterministic():
    again = build_all(seed=7)
    assert [d.records for d in again] == [d.records for d in DATASETS]
    assert [d.records for d in build_all(seed=8)] != [d.records for d in DATASETS]


@pytest.mark.parametrize("ds", DATASETS, ids=lambda d: d.name)
def test_each_dataset_exercises_its_dialect_with_a_nontrivial_answer(ds):
    assert pack(ds.records).dialect == ds.expected_dialect
    assert 2 <= len(ds.truth) <= len(ds.records) // 3


@pytest.mark.parametrize("pipeline", PIPELINE_PARAMS)
@pytest.mark.parametrize("ds", DATASETS, ids=lambda d: d.name)
def test_oracle_scores_perfectly_in_every_pipeline(ds, pipeline):
    row = run_one(Oracle(DATASETS), ds, pipeline, trial=1)
    assert row["parsed"] and row["exact"] == 1.0, row


def test_prompts_share_the_task_and_differ_only_in_format():
    ds = DATASETS[0]
    prompts = {p: build_prompt(ds, p)[0] for p in PIPELINES if HAS_TOON or not p.startswith("toon")}
    assert all(p.startswith(ds.task + "\n") for p in prompts.values())
    assert len(prompts["slimagent"]) < len(prompts["minified_json_ids"]) < len(prompts["pretty_json_ids"])


@needs_toon
@pytest.mark.parametrize("ds", DATASETS, ids=lambda d: d.name)
def test_toon_pipelines_use_the_official_encoder_as_documented(ds):
    from toon_format import decode

    plain, _ = build_prompt(ds, "toon_ids")
    pointer, ctx = build_prompt(ds, "toon_pointer")
    for prompt in (plain, pointer):
        assert "Data is in TOON format" in prompt and "```toon\n" in prompt
    body = plain.split("```toon\n", 1)[1].rsplit("\n```", 1)[0]
    assert decode(body) == ds.records  # lossless: the model sees exactly the dataset
    # The pointer variant carries SlimAgent's identifier handling: same id_map, same pointer key.
    reference = pack(ds.records)
    assert ctx.id_key == reference.id_key and ctx.rehydrate("1") == reference.rehydrate("1")


def test_json_replies_with_fences_and_prose_parse():
    ds = DATASETS[0]
    ids = [ds.key(r) for r in ds.truth]
    reply = 'Here you go:\n```json\n["' + '", "'.join(ids) + '"]\n```'
    keys, parsed = predicted_keys(ds, "minified_json_ids", reply, None)
    assert parsed and keys == set(ids)


def test_unparseable_json_reply_is_a_parse_failure():
    keys, parsed = predicted_keys(DATASETS[0], "pretty_json_ids", '["abc", ', None)
    assert not parsed and keys == set()


def test_graph_replies_accept_pairs_and_objects():
    ds = next(d for d in DATASETS if d.name == "service_graph")
    edge = ds.truth[0]
    pair_reply = f'[["{edge["from"]}", "{edge["to"]}"]]'
    obj_reply = f'[{{"from": "{edge["from"]}", "to": "{edge["to"]}"}}]'
    for reply in (pair_reply, obj_reply):
        keys, _ = predicted_keys(ds, "pretty_json_ids", reply, None)
        assert keys == {(edge["from"], edge["to"])}


@pytest.mark.parametrize(
    "truth, predicted, expected",
    [
        ({1, 2}, {1, 2}, {"exact": 1.0, "precision": 1.0, "recall": 1.0, "f1": 1.0}),
        ({1, 2}, {1}, {"exact": 0.0, "precision": 1.0, "recall": 0.5, "f1": 2 / 3}),
        ({1, 2}, set(), {"exact": 0.0, "precision": 0.0, "recall": 0.0, "f1": 0.0}),
        ({1}, {1, 3}, {"exact": 0.0, "precision": 0.5, "recall": 1.0, "f1": 2 / 3}),
    ],
)
def test_score(truth, predicted, expected):
    assert score(truth, predicted) == pytest.approx(expected)


# --- Ollama (local models): fake responses, no network ---------------------------------------


def _chat_reply(prompt_tokens=1000, reply_tokens=50, **extra):
    return {
        "message": {"content": "1\n2", "thinking": "hmm"},
        "done_reason": "stop",
        "prompt_eval_count": prompt_tokens,
        "eval_count": reply_tokens,
        "prompt_eval_duration": 2_500_000_000,
        "eval_duration": 4_000_000_000,
        "load_duration": 150_000_000,
        **extra,
    }


def test_ollama_response_is_parsed_with_durations_in_seconds():
    text, tok_in, tok_out, tok_think, extra = parse_chat_response(_chat_reply(), num_ctx=16384)
    assert (text, tok_in, tok_out, tok_think) == ("1\n2", 1000, 50, 0)
    assert extra["prefill_seconds"] == 2.5 and extra["decode_seconds"] == 4.0
    assert extra["load_seconds"] == 0.15
    assert extra["thinking_chars"] == 3 and extra["eval_count_includes_reasoning"]


@pytest.mark.parametrize(
    "reply",
    [
        _chat_reply(prompt_tokens=16384 - 256),  # prompt fills the window: Ollama may have cut it
        _chat_reply(prompt_tokens=16000, reply_tokens=400),  # prompt + reply overflow: context shifted
        _chat_reply(done_reason="length"),  # reply cut by the output cap
    ],
)
def test_ollama_calls_that_may_be_truncated_fail_loudly(reply):
    with pytest.raises(CallError):
        parse_chat_response(reply, num_ctx=16384)


def test_ollama_prompt_just_under_the_guard_is_accepted():
    parse_chat_response(_chat_reply(prompt_tokens=16384 - 257), num_ctx=16384)


def test_truncated_call_is_recorded_as_an_error_not_a_miss():
    def provider(prompt):
        return parse_chat_response(_chat_reply(prompt_tokens=20000), num_ctx=16384)

    row = run_one(provider, DATASETS[0], "minified_json_ids", trial=1)
    assert "error" in row and "exact" not in row and row["prefill_seconds"] == 2.5
    report = summarize([row], "t")
    assert "excluded" in report and "minified_json_ids |" not in report.split("excluded")[0]


def test_ollama_request_is_deterministic_and_think_rejection_is_retried(monkeypatch):
    import run

    sent = []

    def fake_http(url, headers, body=None, timeout=180):
        sent.append(body)
        if "think" in body:
            raise RuntimeError("HTTP 400 from /api/chat: b'\"does not support thinking\"'")
        return _chat_reply()

    monkeypatch.setattr(run, "_http", fake_http)
    row = run_one(
        Ollama("llama3:8b", "low", 8192, seed=7, max_output=512, host="http://x"), DATASETS[0], "slimagent", 1
    )
    assert [("think" in b) for b in sent] == [True, False]
    assert sent[1]["options"] == {"temperature": 0, "seed": 7, "num_ctx": 8192, "num_predict": 512}
    assert sent[1]["stream"] is False and row["think_dropped"] and row["num_ctx"] == 8192


@pytest.mark.parametrize(
    "model, thinking, expected",
    [
        ("gpt-oss:20b", "low", "low"),
        ("gemma4:12b", "low", True),
        ("gemma4:12b", "off", False),
        ("m", None, None),
    ],
)
def test_thinking_flag_maps_to_ollama_think(model, thinking, expected):
    assert Ollama(model, thinking, 8192, 7, 512, "http://x").think_param() == expected


@pytest.mark.parametrize("seed", [1, 7, 99])
def test_interleaved_order_never_repeats_a_prompt_back_to_back(seed):
    jobs = interleaved_jobs(DATASETS, list(PIPELINES), trials=4, seed=seed)
    assert len(jobs) == 4 * len(DATASETS) * len(PIPELINES)
    pairs = [(ds.name, p) for ds, p, _ in jobs]
    assert all(a != b for a, b in zip(pairs, pairs[1:]))
    assert [t for _, _, t in jobs] == sorted(t for _, _, t in jobs)  # trial-major
    assert jobs == interleaved_jobs(DATASETS, list(PIPELINES), trials=4, seed=seed)  # reproducible
    assert pairs[: len(pairs) // 4] != pairs[len(pairs) // 4 : len(pairs) // 2]  # reshuffled per trial


def test_interleaving_a_single_pair_across_trials_is_not_possible_to_avoid():
    jobs = interleaved_jobs(DATASETS[:1], ["slimagent"], trials=2, seed=7)
    assert len(jobs) == 2  # nothing to interleave with: documented limit, harness must not crash
