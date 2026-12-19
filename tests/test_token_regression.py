"""Audit item 6: does the character-length guardrail ever let a payload cost more BPE tokens?"""

import json
import random
import uuid

import pytest

from slimagent import DEFAULT_DROP_KEYS, _alias_rows, pack

tiktoken = pytest.importorskip("tiktoken")


@pytest.fixture(scope="module")
def count_tokens():
    try:
        enc = tiktoken.get_encoding("o200k_base")
    except (OSError, ValueError) as exc:  # encoding files are fetched on first use
        pytest.skip(f"o200k_base unavailable: {exc}")
    return lambda s: len(enc.encode(s))


def _working_json(payload):
    """Minified JSON of exactly what pack() routes: aliased, with heavy IDs dropped."""
    if isinstance(payload, list) and payload and all(isinstance(x, dict) for x in payload):
        payload = _alias_rows(payload, DEFAULT_DROP_KEYS, drop_uuid_ids=True)[0]
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)


def _tree(depth):
    return {"leaf": depth} if depth == 0 else {"left": _tree(depth - 1), "right": _tree(depth - 1)}


rng = random.Random(1234)

PAYLOADS = {
    "empty_list": [],
    "one_item": [{"id": 1, "name": "solo"}],
    "events_with_uuid_id": [
        {"id": str(uuid.UUID(int=rng.getrandbits(128))), "level": "info", "msg": f"event {i}"}
        for i in range(20)
    ],
    "users_with_uuids": [
        {
            "uuid": str(uuid.UUID(int=rng.getrandbits(128))),
            "name": f"user{i}",
            "status": rng.choice(["active", "suspended"]),
            "plan": rng.choice(["free", "pro"]),
        }
        for i in range(25)
    ],
    "arabic": [{"name": "محمد", "city": "الدار البيضاء", "note": "مرحبا بكم"} for _ in range(10)],
    "emoji": [{"label": "🚀 launch", "mood": "😀😀", "flag": "🇲🇦"} for _ in range(10)],
    "cjk": [{"title": "東京タワー", "desc": "日本の電波塔"} for _ in range(10)],
    "huge_numbers": [{"n": 10**30 + i, "f": 1.7976931348623157e308, "neg": -(2**63)} for i in range(10)],
    "deep_tree": _tree(6),
    "mixed_types": [{"a": 1, "b": "x", "c": True, "d": None, "e": 2.5} for _ in range(10)],
    "sparse_keys": [{f"k{i}": i, f"k{i + 1}": "v"} for i in range(15)],
    "graph_edges": [{"source": f"n{i}", "target": f"n{i + 1}"} for i in range(20)],
    "graph_with_extras": [
        {"from": f"svc-{i}", "to": f"svc-{i + 2}", "latency_ms": i * 3, "ok": i % 3 != 0} for i in range(20)
    ],
    "scalar_list": list(range(50)),
    "flat_dict": {"host": "db.local", "port": 5432, "ssl": True},
    "nested_dict": {"server": {"http": {"port": 80, "routes": ["/a", "/b"]}, "tls": {"cert": "x.pem"}}},
    "punctuation": [{"name": "Smith, Jr.", "role": "admin (temp)", "q": 'said "ok"'} for _ in range(10)],
    "numeric_strings": [{"zip": f"0{1000 + i}", "code": "true", "ver": "1.0"} for i in range(10)],
    "long_text": [{"body": "lorem ipsum dolor sit amet " * 20} for _ in range(5)],
    "null_heavy": [{"a": None, "b": None, "c": False, "d": None} for _ in range(10)],
    "nested_rows": [{"user": {"name": f"u{i}", "roles": ["r1", "r2"]}, "meta": {"v": i}} for i in range(10)],
    "special_keys": [{"content-type": "json", "user name": "x", "a:b": 1} for _ in range(10)],
    "single_key_rows": [{"v": i} for i in range(30)],
}


@pytest.mark.parametrize("name", sorted(PAYLOADS))
def test_default_guardrail_never_costs_more_tokens(name, count_tokens):
    payload = PAYLOADS[name]
    ctx = pack(payload)
    baseline = count_tokens(_working_json(payload))
    assert count_tokens(ctx.prompt) <= baseline, (ctx.dialect, ctx.prompt[:200])


@pytest.mark.parametrize("name", sorted(PAYLOADS))
def test_token_measure_guardrail_never_costs_more_tokens(name, count_tokens):
    payload = PAYLOADS[name]
    ctx = pack(payload, measure=count_tokens)
    assert count_tokens(ctx.prompt) <= count_tokens(_working_json(payload))


def test_uuid_payload_beats_raw_input(count_tokens):
    payload = PAYLOADS["users_with_uuids"]
    raw = count_tokens(json.dumps(payload, indent=2))
    assert count_tokens(pack(payload).prompt) < raw * 0.5
