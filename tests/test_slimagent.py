import copy
import uuid

import pytest

from slimagent import (
    RehydrationContext,
    UnknownIDError,
    detect_dialect,
    encode_arrow_graph,
    encode_csv,
    encode_logfmt,
    encode_min_js,
    pack,
)


def _users(n=5):
    return [
        {
            "uuid": str(uuid.UUID(int=i + 1)),
            "name": f"user{i}",
            "status": "suspended" if i % 2 else "active",
            "age": 20 + i,
        }
        for i in range(n)
    ]


# --- Routing -------------------------------------------------------------


@pytest.mark.parametrize(
    "payload, expected",
    [
        ([{"a": 1, "b": 2}, {"a": 3, "b": 4}], "csv"),
        ([{"from": "A", "to": "B", "w": 1}, {"from": "B", "to": "C", "w": 2}], "csv"),
        ([{"a": 1}, {"b": 2}, {"c": 3}], "logfmt"),
        ([{"source": "A", "target": "B", "meta": {"w": 1}}], "arrow_graph"),
        (
            [{"from": "A", "to": "B", "w": 1}, {"from": "B", "to": "C"}, {"from": "C", "to": "A"}],
            "arrow_graph",
        ),
        ([{"a": {"x": 1}}, {"a": {"x": 2}}], "min_js"),
        ({"a": {"b": {"c": 1}}}, "min_js"),
        ({"a": 1}, "minified_json"),
        ([1, 2, 3], "minified_json"),
        ([{}, {}], "minified_json"),
        ([], "minified_json"),
    ],
)
def test_detect_dialect(payload, expected):
    assert detect_dialect(payload) == expected


def test_prev_payload_routes_to_diff():
    ctx = pack({"a": 2}, prev_payload={"a": 1})
    assert ctx.dialect == "unified_diff"
    assert '-  "a": 1' in ctx.prompt and '+  "a": 2' in ctx.prompt
    assert not ctx.prompt.startswith(("---", "+++"))


# --- Aliasing & audit item 1: _id collision -----------------------------


def test_uuid_stripped_and_aliased():
    ctx = pack(_users())
    assert ctx.dialect == "csv"
    assert "00000000-0000" not in ctx.prompt
    assert ctx.prompt.splitlines()[0] == "_id,name,status,age"
    assert ctx.prompt.splitlines()[1] == "1,user0,active,20"


def test_name_is_deprecated_and_ignored():
    with pytest.warns(DeprecationWarning, match="name"):
        ctx = pack(_users(), name="User")
    assert ctx.prompt == pack(_users()).prompt


def test_drop_keys_case_insensitive():
    ctx = pack([{"UUID": "x" * 36, "GuId": "y" * 36, "n": 1}])
    assert "x" * 36 not in ctx.prompt and "y" * 36 not in ctx.prompt


def test_existing_id_key_not_overwritten():
    docs = [
        {"_id": "65a1f0c2e4b0a1b2c3d4e5f6", "status": "suspended"},
        {"_id": "65a1f0c2e4b0a1b2c3d4e5f7", "status": "active"},
    ]
    ctx = pack(docs)
    assert ctx.id_key == "__id"
    assert "65a1f0c2e4b0a1b2c3d4e5f6" in ctx.prompt
    assert "__id" in ctx.output_instructions()
    [hit] = ctx.rehydrate("1: suspended")
    assert hit["_id"] == "65a1f0c2e4b0a1b2c3d4e5f6"


def test_mongo_id_can_be_dropped():
    docs = [{"_id": "65a1f0c2e4b0a1b2c3d4e5f6", "status": "suspended"}]
    ctx = pack(docs, drop_keys=("uuid", "guid", "_id"))
    assert ctx.id_key == "_id"
    assert "65a1f0c2" not in ctx.prompt
    assert ctx.rehydrate("1")[0]["_id"] == "65a1f0c2e4b0a1b2c3d4e5f6"


def _event(i, **extra):
    return {"id": str(uuid.UUID(int=i + 1)), "msg": f"m{i}", **extra}


def test_uuid_primary_key_named_id_is_stripped():
    events = [_event(i) for i in range(3)]
    ctx = pack(events)
    assert "00000000-0000" not in ctx.prompt
    assert ctx.id_key == "_id"
    assert ctx.rehydrate("2")[0]["id"] == events[1]["id"]


@pytest.mark.parametrize(
    "rows",
    [
        [{"id": 1, "msg": "a"}, {"id": 2, "msg": "b"}],
        [_event(0), _event(0)],
        [_event(0), {"msg": "no id"}],
        [{"id": "not-a-uuid", "msg": "a"}, _event(1)],
    ],
    ids=["int_ids", "duplicate_uuids", "missing_in_a_row", "mixed_values"],
)
def test_id_is_kept_unless_every_row_has_a_unique_uuid(rows):
    ctx = pack(rows)
    for row in rows:
        if "id" in row:
            assert str(row["id"]) in ctx.prompt


def test_uuid_reference_fields_are_kept():
    rows = [{**_event(i), "user_id": str(uuid.UUID(int=100 + i))} for i in range(3)]
    ctx = pack(rows)
    assert str(uuid.UUID(int=100)) in ctx.prompt
    assert str(uuid.UUID(int=1)) not in ctx.prompt


def test_uuid_id_stripping_can_be_disabled():
    ctx = pack([_event(0), _event(1)], drop_uuid_ids=False)
    assert str(uuid.UUID(int=1)) in ctx.prompt


def test_alias_ids_disabled():
    ctx = pack(_users(2), alias_ids=False)
    assert ctx.rehydrate("1") == []
    assert "00000000-0000" in ctx.prompt


def test_non_string_keys_do_not_crash():
    ctx = pack([{1: "a", "b": 2}, {1: "c", "b": 3}])
    assert ctx.rehydrate("2") == [{1: "c", "b": 3}]


# --- Audit item 2: nested values in list of dicts ------------------------


def test_nested_list_of_dicts_uses_min_js_and_keeps_aliasing():
    items = [{"uuid": str(uuid.UUID(int=i)), "user": {"name": f"u{i}", "tags": ["a", "b"]}} for i in range(3)]
    ctx = pack(items)
    assert ctx.dialect == "min_js"
    assert ctx.prompt.startswith("[{_id:1,user:{name:u0,tags:[a,b]}}")
    assert ctx.rehydrate("3")[0] == items[2]


# --- Audit item 3: key sanitization -------------------------------------


def test_min_js_quotes_unsafe_keys():
    out = encode_min_js({"content-type": "json", "user name": "x", "a:b": 1, "ok_key": 2})
    assert out == '{"content-type":json,"user name":x,"a:b":1,ok_key:2}'


def test_logfmt_quotes_unsafe_keys_instead_of_renaming():
    out = encode_logfmt([{"user name": "x", "user_name": "y", "k=v": 1}])
    assert out == '"user name"=x user_name=y "k=v"=1'


def test_csv_header_quotes_unsafe_keys():
    out = encode_csv([{"a, b": 1, 'say "x"': 2, "c)": 3}])
    assert out.splitlines()[0] == '"a, b","say ""x""",c)'


# --- Audit item 4: value escaping ---------------------------------------


@pytest.mark.parametrize(
    "value, expected",
    [
        ("Smith, Jr.", '"Smith, Jr."'),
        ("foo)", "foo)"),
        ("a\tb", "a\tb"),
        ("line1\nline2", '"line1\nline2"'),
        ('say "hi"', '"say ""hi"""'),
        (" padded ", '" padded "'),
        ("", '""'),
        ("true", '"true"'),
        ("None", '"None"'),
        ("123", '"123"'),
        ("-1.5e3", '"-1.5e3"'),
        ("plain", "plain"),
        ("مرحبا", "مرحبا"),
        ("🚀", "🚀"),
    ],
)
def test_csv_value_quoting(value, expected):
    out = encode_csv([{"v": value}])
    assert out.split("\n", 1)[1] == expected


def test_csv_none_vs_empty_string():
    out = encode_csv([{"a": None, "b": ""}])
    assert out.splitlines()[1] == ',""'


def test_csv_missing_keys_are_empty_fields_in_header_order():
    out = encode_csv([{"a": 1, "b": 2}, {"b": 3, "c": 4}])
    assert out.splitlines() == ["a,b,c", "1,2,", ",3,4"]


def test_scalar_types_render_unquoted():
    out = encode_csv([{"b": True, "i": 7, "f": 0.5}])
    assert out.splitlines()[1] == "true,7,0.5"


def test_arrow_graph_formats_endpoints_and_nested_extras():
    out = encode_arrow_graph([{"source": "A B", "target": None, "meta": {"w": 1}}])
    assert out == '"A B" ->  [meta={w:1}]'


def test_arrow_graph_keeps_unused_endpoint_keys():
    out = encode_arrow_graph([{"source": "A", "target": "B", "from": "X"}])
    assert out == "A -> B [from=X]"


# --- Guardrail ----------------------------------------------------------


def test_guardrail_falls_back_when_not_shorter():
    # min_js must quote this key, so it ties minified JSON instead of beating it.
    ctx = pack([{"a b": [1]}], alias_ids=False)
    assert ctx.dialect == "minified_json"
    assert ctx.prompt == '[{"a b":[1]}]'


def test_guardrail_uses_custom_measure():
    ctx = pack(_users(), measure=lambda s: 0 if s.startswith("[") else 1)
    assert ctx.dialect == "minified_json"


def test_minified_json_keeps_unicode_unescaped():
    ctx = pack({"msg": "مرحبا"})
    assert ctx.prompt == '{"msg":"مرحبا"}'


# --- Invariants ---------------------------------------------------------


def test_pack_and_rehydrate_do_not_mutate_input():
    users = _users()
    snapshot = copy.deepcopy(users)
    ctx = pack(users)
    for obj in ctx.rehydrate("1: a\n2: b"):
        obj["extra"] = True
    assert users == snapshot


def test_contexts_are_isolated():
    a, b = pack(_users(3)), pack([{"x": 1}, {"x": 2}])
    assert a.rehydrate("3")[0]["name"] == "user2"
    assert b.rehydrate("3") == []


# --- Audit item 5: rehydration robustness -------------------------------


@pytest.fixture
def ctx():
    return pack(_users(20))


@pytest.mark.parametrize(
    "reply, ids, notes",
    [
        ("7\n14", ["user6", "user13"], [None, None]),
        ("- 7: suspended\n* 14: suspended", ["user6", "user13"], ["suspended", "suspended"]),
        ("```\n7\n14\n```", ["user6", "user13"], [None, None]),
        ("999: not real\n7", ["user6"], [None]),
        ("7: a\n7: b", ["user6"], ["a"]),
        ("Here are the IDs:\n7: suspended", ["user6"], ["suspended"]),
        ("_id:7:suspended account", ["user6"], ["suspended account"]),
        ("_id: 7", ["user6"], [None]),
        ("**7**: suspended", ["user6"], ["suspended"]),
        ("`7`", ["user6"], [None]),
        ("#7 - suspended", ["user6"], ["suspended"]),
        ("7, 14, 3", ["user6", "user13", "user2"], [None, None, None]),
        ("", [], []),
        ("No matches found.", [], []),
    ],
)
def test_rehydrate_messy_outputs(ctx, reply, ids, notes):
    results = ctx.rehydrate(reply)
    assert [r["name"] for r in results] == ids
    assert [r.get("_agent_note") for r in results] == notes


def test_rehydrate_restores_stripped_uuid(ctx):
    [hit] = ctx.rehydrate("1")
    assert hit["uuid"] == str(uuid.UUID(int=1))


def test_rehydrate_reports_rejected_ids(ctx):
    assert ctx.rejected == []
    results = ctx.rehydrate("999: not real\n7\n0\n999\n7")
    assert [r["name"] for r in results] == ["user6"]
    assert ctx.rejected == ["999", "0"]


def test_rejected_resets_on_each_call(ctx):
    ctx.rehydrate("999")
    ctx.rehydrate("7")
    assert ctx.rejected == []


def test_strict_rehydrate_raises_on_unknown_ids(ctx):
    with pytest.raises(UnknownIDError) as exc:
        ctx.rehydrate("7\n999\n21", strict=True)
    assert exc.value.ids == ["999", "21"]
    assert isinstance(exc.value, ValueError)
    assert ctx.rejected == ["999", "21"]


def test_strict_rehydrate_accepts_valid_and_repeated_ids(ctx):
    results = ctx.rehydrate("7\n14\n7", strict=True)
    assert [r["name"] for r in results] == ["user6", "user13"]
    assert ctx.rejected == []


def test_output_instructions_reference_id_key():
    ctx = RehydrationContext("csv", "", {}, id_key="_id")
    assert ctx.output_instructions() == "Return ONLY the matching _id values, one per line. No extra text."
    assert "<_id>: <brief reason>" in ctx.output_instructions(include_reason=True)
