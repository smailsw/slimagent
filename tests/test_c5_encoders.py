"""Experiment C5's sparse-row encoders must emit exactly the layouts the experiment claims to test."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "benchmarks" / "experiments"))

from c5_sparse_layout import (  # noqa: E402
    build_datasets,
    build_variant_prompt,
    encode_field_per_line,
    encode_logfmt_dense,
)

ROWS = [
    {"_id": 1, "level": "info", "msg": "ok", "latency_ms": 2566},
    {"_id": 2, "level": "error", "msg": "db retry", "user_id": 4021},
    {"_id": 3, "level": "warn", "msg": "cache miss"},
]


def test_logfmt_dense_keeps_every_key_in_the_same_position():
    assert encode_logfmt_dense(ROWS) == (
        "_id=1 level=info msg=ok latency_ms=2566 user_id=\n"
        '_id=2 level=error msg="db retry" latency_ms= user_id=4021\n'
        '_id=3 level=warn msg="cache miss" latency_ms= user_id='
    )


def test_field_per_line_omits_missing_keys_and_separates_records_with_a_blank_line():
    assert encode_field_per_line(ROWS) == (
        "_id=1\nlevel=info\nmsg=ok\nlatency_ms=2566\n\n"
        '_id=2\nlevel=error\nmsg="db retry"\nuser_id=4021\n\n'
        '_id=3\nlevel=warn\nmsg="cache miss"'
    )


def test_variants_share_task_and_pointer_instructions_and_ground_truth_is_nontrivial():
    datasets = build_datasets()
    assert [d.name for d in datasets] == ["log_triage_s7", "log_triage_s11", "log_triage_s23"]
    ds = datasets[0]
    prompts = {v: build_variant_prompt(ds, v)[0] for v in ("logfmt", "logfmt_dense", "field_per_line", "csv")}
    instructions = build_variant_prompt(ds, "logfmt")[1].output_instructions()
    assert all(p.startswith(f"{ds.task}\n{instructions}\n\n") for p in prompts.values())
    assert len(set(prompts.values())) == len(prompts)
