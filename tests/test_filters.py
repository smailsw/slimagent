"""Filter mode: the expression interpreter, the field card, and the find/ask flow."""

from __future__ import annotations

import pytest

import slimagent
from slimagent import Filter, FilterError, NeedsRowsError, ask, field_card, find

ROW = {
    "a": 1,
    "none": None,
    "s": "Xylo",
    "tags": ["new", "vip"],
    "items": [{"q": 2, "p": 3.0}, {"q": 1, "p": None}],
    "c": {"k": "DE"},
}

USERS = [
    {"uuid": "u1", "name": "Ana Silva", "status": "active", "plan": "pro", "age": 31},
    {"uuid": "u2", "name": "Omar Haddad", "status": "suspended", "plan": "pro", "age": 44},
    {"uuid": "u3", "name": "Li Chen", "status": "suspended", "plan": "free", "age": 27},
    {"uuid": "u4", "name": "Yuki Sato", "status": "active", "plan": "free"},
]


class Script:
    """A fake model: gives its replies in order and remembers the prompts."""

    def __init__(self, *replies: str):
        self.replies = list(replies)
        self.prompts: list[str] = []

    def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.replies.pop(0)


# --- expressions ---


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('r["a"] == 1 and r.get("c", {}).get("k") == "DE"', True),
        ('r["missing"] is None', True),
        ('r["none"] is not None', False),
        ('r["none"] > 3 or r["none"] < 3', False),
        ('r["missing"]["deeper"] == 1', False),
        ('r.get("missing", 0) < 5', True),
        ('not r["none"]', True),
        ('sum(x["q"] * x["p"] for x in r["items"]) > 5', True),
        ('any(x["q"] == 1 for x in r["items"] if x["p"] is None)', True),
        ('all([x["q"] > 0 for x in r["items"]])', True),
        ('len(r["items"]) == 2 and len(r["missing"]) == 0', True),
        ('max(x["p"] for x in r["items"]) == 3.0', True),
        ('"vip" in r["tags"] and "old" not in r["tags"]', True),
        ('r["s"].lower().startswith(("x", "z"))', True),
        ('r["s"][-1:] == "o" and r["s"][0] == "X"', True),
        ('0 < r["a"] <= 1', True),
        ('r["c"]["k"] in {"DE", "FR"}', True),
        ('isinstance(r["s"], str) and not isinstance(r["a"], str)', True),
        ('(r["a"] - 3) * -1 == 2', True),
        ('r["a"] == 1\n  and r["s"] == "Xylo"  # comment', True),
    ],
)
def test_expression(source: str, expected: bool) -> None:
    assert Filter(source).matches(ROW) is expected


@pytest.mark.parametrize(
    "source",
    [
        '__import__("os").system("x")',
        "r.__class__",
        'r["a"].__class__.__mro__',
        "(lambda: 1)()",
        "9 ** 9 ** 9",
        '"a" * 10 ** 9 == 1',
        '"a" * 1000000000 == 1',
        'round(r["a"], -1000000000) == 1',
        'open("x") == 1',
        'eval("1") == 1',
        'r["s"].format(1) == 1',
        'f"{r}" == 1',
        "(y := 1) == 1",
        "import os",
        "sum(1 for r in records) > 0",
        'any(x == y for x in r["items"] for y in r["items"])',
        '[x for x in r["items"]]',
        'r["a"] == 1, r["a"] == 2',
        '"suspended"',
        "",
        "(" * 900,
        'r["a"] == 1 ' + "or 1 == 1 " * 300,
    ],
)
def test_blocked_or_broken_expressions_raise(source: str) -> None:
    with pytest.raises(FilterError):
        Filter(source).matches(ROW)


def test_ordering_text_against_a_number_is_an_error() -> None:
    with pytest.raises(FilterError, match="cannot order"):
        Filter('r["s"] > 3').matches(ROW)


def test_work_per_record_is_limited() -> None:
    with pytest.raises(FilterError, match="too much work"):
        Filter('any(x == -1 for x in r["n"])').matches({"n": list(range(200_000))})


@pytest.mark.parametrize(
    "source", ["not " * 480 + "r", "-" * 1990 + "1 == 1", "[" * 190 + "]" * 190 + " == 1"]
)
def test_deep_nesting_never_crashes(source: str) -> None:
    try:
        Filter(source).matches(ROW)
    except FilterError:
        pass


def test_filter_never_changes_the_record() -> None:
    before = repr(ROW)
    Filter('sum(x["q"] for x in r["items"]) > 0').matches(ROW)
    assert repr(ROW) == before


# --- field card ---


def test_card_shows_paths_types_coverage_and_values() -> None:
    card = field_card([ROW, {"a": 5, "c": {"k": "FR"}}])
    assert 'r["a"]: number, 1 to 5' in card
    assert 'r["none"]: always null' in card
    assert 'r["s"]: text, filled in 1/2, one of "Xylo"' in card
    assert 'r["c"]["k"]: text, one of "DE", "FR"' in card
    assert 'r["items"][*]["q"]: number, 1 to 2' in card
    assert 'r["tags"][*]: text, one of "new", "vip"' in card


def test_card_size_does_not_grow_with_rows() -> None:
    small, large = ([{"id": f"user-{i:06d}", "n": i} for i in range(n)] for n in (100, 10_000))
    assert len(field_card(large)) - len(field_card(small)) < 10


def test_card_can_hide_text_values() -> None:
    card = field_card(USERS, show_values=False)
    assert "Ana" not in card and "suspended" not in card
    assert 'r["age"]: number, filled in 3/4, 27 to 44' in card


# --- find ---


def test_find_runs_the_filter_and_returns_full_records() -> None:
    llm = Script('```python\nr["status"] == "suspended" and r["plan"] == "pro"\n```')
    found = find(USERS, "Which suspended users are on the pro plan?", llm)
    assert found.records == [USERS[1]]
    assert found.records[0] is not USERS[1]
    assert found.filter == 'r["status"] == "suspended" and r["plan"] == "pro"'
    assert (found.mode, found.reason, found.guessed) == ("filter", None, [])


def test_a_broken_filter_gets_one_retry_with_the_error() -> None:
    llm = Script("sum(1 for r in records) > 0", 'r["age"] > 40')
    assert find(USERS, "Who is over 40?", llm).records == [USERS[1]]
    assert "unknown name 'records'" in llm.prompts[1]


def test_an_unknown_field_is_an_error_not_an_empty_answer() -> None:
    llm = Script('r["state"] == "active"', 'r["status"] == "active"')
    assert len(find(USERS, "Who is active?", llm).records) == 2
    assert "no field named 'state'" in llm.prompts[1]


def test_read_falls_back_to_rows() -> None:
    llm = Script("READ", "4")
    found = find(USERS, "Who has a Japanese first name?", llm)
    assert found.records == [USERS[3]]
    assert (found.mode, found.filter) == ("rows", None)
    assert "Yuki Sato" in llm.prompts[1]


def test_two_broken_filters_fall_back_to_rows() -> None:
    found = find(USERS, "Who is over 40?", Script("???", "???", "2"))
    assert (found.mode, found.records) == ("rows", [USERS[1]])


def test_a_guessed_value_falls_back_to_rows() -> None:
    llm = Script('any(w in r["name"] for w in ["Yuki", "Haruto", "Aiko"])', "4")
    found = find(USERS, "Who has a Japanese first name?", llm)
    assert (found.mode, found.records) == ("rows", [USERS[3]])
    assert found.reason is not None and "Haruto" in found.reason


@pytest.mark.parametrize(
    "literal", ['"2025-10-01"', '"2025-10-01T00:00:00Z"', '"Jun"', '"404"', '"SUSPENDED".lower()']
)
def test_dates_numbers_and_known_values_are_not_guesses(literal: str) -> None:
    query = ask(USERS, "Who was suspended last summer?")
    assert query.run(f'r["status"] == {literal}').guessed == []


def test_filter_mode_never_reads_rows() -> None:
    llm = Script("READ")
    with pytest.raises(NeedsRowsError):
        find(USERS, "Who sounds friendly?", llm, mode="filter")
    found = find(USERS, "Who is Japanese?", Script('"Haruto" in r["name"]'), mode="filter")
    assert (found.mode, found.guessed) == ("filter", ["Haruto"])


def test_rows_mode_skips_the_filter() -> None:
    llm = Script("1, 3")
    assert find(USERS, "Anyone?", llm, mode="rows").records == [USERS[0], USERS[2]]
    assert len(llm.prompts) == 1


def test_hidden_values_are_never_sent_by_a_fallback() -> None:
    llm = Script("READ")
    with pytest.raises(NeedsRowsError):
        find(USERS, "Who sounds friendly?", llm, show_values=False)
    assert "Ana" not in llm.prompts[0]
    with pytest.raises(ValueError, match="show_values"):
        find(USERS, "x", llm, mode="rows", show_values=False)


def test_rows_too_large_to_read_raise_before_the_call() -> None:
    llm = Script("READ")
    with pytest.raises(NeedsRowsError, match="max_rows_chars"):
        find(USERS, "Who sounds friendly?", llm, max_rows_chars=20)
    assert len(llm.prompts) == 1


def test_unknown_ids_from_the_rows_step_are_reported() -> None:
    assert find(USERS, "x", Script("1\n99"), mode="rows").rejected == ["99"]


def test_edge_inputs() -> None:
    assert find([], "Anything?", Script()).records == []
    with pytest.raises(TypeError):
        find([1, 2], "x", Script())  # type: ignore[list-item]
    with pytest.raises(ValueError, match="mode"):
        find(USERS, "x", Script(), mode="magic")


def test_public_names() -> None:
    assert {"find", "ask", "Filter", "FilterError", "NeedsRowsError", "field_card"} <= set(slimagent.__all__)
