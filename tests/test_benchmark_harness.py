"""The benchmark harness itself must be trustworthy: datasets, prompts, parsing and scoring."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmarks"))

from bench_data import build_all  # noqa: E402
from run import PIPELINES, Oracle, build_prompt, predicted_keys, run_one, score  # noqa: E402

from slimagent import pack  # noqa: E402

DATASETS = build_all(seed=7)


def test_datasets_are_deterministic():
    again = build_all(seed=7)
    assert [d.records for d in again] == [d.records for d in DATASETS]
    assert [d.records for d in build_all(seed=8)] != [d.records for d in DATASETS]


@pytest.mark.parametrize("ds", DATASETS, ids=lambda d: d.name)
def test_each_dataset_exercises_its_dialect_with_a_nontrivial_answer(ds):
    assert pack(ds.records).dialect == ds.expected_dialect
    assert 2 <= len(ds.truth) <= len(ds.records) // 3


@pytest.mark.parametrize("pipeline", PIPELINES)
@pytest.mark.parametrize("ds", DATASETS, ids=lambda d: d.name)
def test_oracle_scores_perfectly_in_every_pipeline(ds, pipeline):
    row = run_one(Oracle(DATASETS), ds, pipeline, trial=1)
    assert row["parsed"] and row["exact"] == 1.0, row


def test_prompts_share_the_task_and_differ_only_in_format():
    ds = DATASETS[0]
    prompts = {p: build_prompt(ds, p)[0] for p in PIPELINES}
    assert all(p.startswith(ds.task + "\n") for p in prompts.values())
    assert len(prompts["slimagent"]) < len(prompts["minified_json_ids"]) < len(prompts["pretty_json_ids"])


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
