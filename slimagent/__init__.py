"""
SlimAgent: ask an LLM about thousands of records without sending them.
`find` has the model write a filter from the field names and runs it here. When a question needs the
rows themselves, `pack` compresses them and `rehydrate` turns the model's short IDs back into records.
"""

from __future__ import annotations

import difflib
import json
import re
import warnings
from collections.abc import Callable, Iterable
from typing import Any

from .filters import Ask, Filter, FilterError, Found, NeedsRowsError, ask, field_card

__version__ = "0.2.1"
__all__ = [
    "find",
    "ask",
    "Ask",
    "Found",
    "Filter",
    "FilterError",
    "NeedsRowsError",
    "field_card",
    "pack",
    "RehydrationContext",
    "UnknownIDError",
    "detect_dialect",
]

DEFAULT_DROP_KEYS = ("uuid", "guid")

# A bare value must not be readable as a different type, nor split by the dialect's delimiters.
_QUOTE_TRIGGERS = frozenset(' =",:{}[]()')
_CSV_QUOTE_TRIGGERS = frozenset(',"\n\r')
_LITERAL_LOOKALIKE = re.compile(
    r"(?i:true|false|null|none|nan|-?inf(inity)?)"
    r"|[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?"
)
_BARE_KEY = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
_ID_LIST = re.compile(r"\s*\d+(\s*,\s*\d+)+\s*")


def _min_json(obj: Any) -> str:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)


# ---------------------------------------------------------
# 1. Encoders (Pre-training-Native Dialects)
# ---------------------------------------------------------


def _format_val(val: Any) -> str:
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    s = str(val)
    if s and not any(c in _QUOTE_TRIGGERS or c.isspace() for c in s) and not _LITERAL_LOOKALIKE.fullmatch(s):
        return s
    return json.dumps(s, ensure_ascii=False)


def _format_key(key: Any) -> str:
    k = str(key)
    return k if _BARE_KEY.fullmatch(k) else json.dumps(k, ensure_ascii=False)


def _csv_cell(val: Any) -> str:
    """RFC 4180 field. None is an empty field; an empty or type look-alike string is quoted."""
    if val is None:
        return ""
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return str(val)
    s = str(val)
    if not s or s != s.strip() or any(c in _CSV_QUOTE_TRIGGERS for c in s) or _LITERAL_LOOKALIKE.fullmatch(s):
        return '"' + s.replace('"', '""') + '"'
    return s


def encode_csv(items: list[dict[str, Any]]) -> str:
    if not items:
        return ""
    keys = list(dict.fromkeys(k for item in items for k in item.keys()))
    lines = [",".join(_csv_cell(str(k)) for k in keys)]
    lines.extend(",".join(_csv_cell(item.get(k)) for k in keys) for item in items)
    return "\n".join(lines)


def encode_logfmt(items: list[dict[str, Any]]) -> str:
    lines = []
    for item in items:
        parts = [f"{_format_key(k)}={_format_val(v)}" for k, v in item.items() if v is not None]
        lines.append(" ".join(parts))
    return "\n".join(lines)


def encode_min_js(item: Any) -> str:
    if isinstance(item, dict):
        pairs = [f"{_format_key(k)}:{encode_min_js(v)}" for k, v in item.items() if v is not None]
        return "{" + ",".join(pairs) + "}"
    if isinstance(item, list):
        return "[" + ",".join(encode_min_js(v) for v in item) + "]"
    return _format_val(item)


def encode_arrow_graph(items: list[dict[str, Any]]) -> str:
    lines = []
    for item in items:
        src_key = "source" if "source" in item else "from"
        dst_key = "target" if "target" in item else "to"
        src, dst = item.get(src_key), item.get(dst_key)
        extras = [
            f"{_format_key(k)}={encode_min_js(v)}"
            for k, v in item.items()
            if k not in (src_key, dst_key) and v is not None
        ]
        meta = f" [{' '.join(extras)}]" if extras else ""
        src_s = "" if src is None else _format_val(src)
        dst_s = "" if dst is None else _format_val(dst)
        lines.append(f"{src_s} -> {dst_s}{meta}")
    return "\n".join(lines)


def encode_unified_diff(prev_payload: Any, payload: Any) -> str:
    prev_lines = json.dumps(prev_payload, indent=2, sort_keys=True, ensure_ascii=False).splitlines()
    curr_lines = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False).splitlines()
    diff = difflib.unified_diff(prev_lines, curr_lines, lineterm="", n=1)
    # Strip standard --- / +++ file headers to save tokens
    return "\n".join(line for line in diff if not line.startswith(("---", "+++")))


# ---------------------------------------------------------
# 2. Auto-Router (Shape Detection)
# ---------------------------------------------------------


def _get_max_depth(obj: Any, current: int = 0) -> int:
    if isinstance(obj, dict) and obj:
        return max(_get_max_depth(v, current + 1) for v in obj.values())
    if isinstance(obj, list) and obj:
        return max(_get_max_depth(v, current + 1) for v in obj)
    return current


def detect_dialect(payload: Any, prev_payload: Any = None) -> str:
    if prev_payload is not None:
        return "unified_diff"

    if isinstance(payload, list) and payload and all(isinstance(x, dict) for x in payload):
        sample = payload[:20]
        all_keys = set().union(*(item.keys() for item in sample))
        if not all_keys:
            return "minified_json"

        avg_coverage = sum(len(item) for item in sample) / (len(sample) * len(all_keys))
        is_flat = all(not isinstance(v, (dict, list)) for item in sample for v in item.values())
        if is_flat and avg_coverage >= 0.8:
            return "csv"
        if {"source", "target"}.issubset(all_keys) or {"from", "to"}.issubset(all_keys):
            return "arrow_graph"
        if is_flat:
            return "logfmt"
        return "min_js"

    if isinstance(payload, dict) and _get_max_depth(payload) >= 2:
        return "min_js"

    return "minified_json"


# ---------------------------------------------------------
# 3. Rehydration Context & Public API
# ---------------------------------------------------------


class UnknownIDError(ValueError):
    """Raised by ``rehydrate(strict=True)`` when the reply names IDs that were never sent."""

    def __init__(self, ids: list[str]):
        self.ids = ids
        super().__init__(f"reply contains unknown IDs: {', '.join(ids)}")


class RehydrationContext:
    """Request-scoped state holding the ephemeral short-ID -> original object map."""

    def __init__(self, dialect: str, prompt: str, id_map: dict[str, Any], id_key: str = "_id"):
        self.dialect = dialect
        self.prompt = prompt
        self.id_key = id_key
        self._id_map = id_map
        self.rejected: list[str] = []
        label = r"(?:_?id|" + re.escape(id_key) + r")"
        self._line_re = re.compile(
            r"^\s*(?:[-*+]\s*)?(?:\*\*|`)?(?:" + label + r"\s*[:=#]?\s*)?#?(\d+)(?:\*\*|`)?"
            r"\s*(?:[:\-\u2013\u2014]\s*(.*?))?\s*$",
            re.IGNORECASE,
        )

    def output_instructions(self, include_reason: bool = False) -> str:
        """Returns minimal, zero-ambiguity output instructions for the sub-agent."""
        if include_reason:
            return (
                f"Return ONLY the matching {self.id_key} values, one per line, "
                f"formatted as <{self.id_key}>: <brief reason>. No extra text."
            )
        return f"Return ONLY the matching {self.id_key} values, one per line. No extra text."

    def _parse(self, llm_output: str) -> Iterable[tuple[str, str | None]]:
        for line in llm_output.strip().splitlines():
            if _ID_LIST.fullmatch(line):
                for short_id in line.split(","):
                    yield short_id.strip(), None
                continue
            match = self._line_re.match(line)
            if match:
                yield match.group(1), (match.group(2) or None)

    def rehydrate(self, llm_output: str, strict: bool = False) -> list[dict[str, Any]]:
        """Maps minimal LLM pointer-ID lines back to shallow copies of the original objects.

        IDs that were never sent are skipped and listed in ``self.rejected`` (reset on every
        call); with ``strict=True`` they raise ``UnknownIDError`` instead.
        """
        results: list[dict[str, Any]] = []
        seen: set[str] = set()
        rejected: list[str] = []
        for short_id, note in self._parse(llm_output):
            if short_id not in self._id_map:
                if short_id not in rejected:
                    rejected.append(short_id)
            elif short_id not in seen:
                seen.add(short_id)
                obj = self._id_map[short_id].copy()
                if note:
                    obj["_agent_note"] = note
                results.append(obj)
        self.rejected = rejected
        if strict and rejected:
            raise UnknownIDError(rejected)
        return results


def _uuid_primary_key(items: list[dict[str, Any]]) -> Any:
    """A key named `id` (any case) holding a unique canonical UUID in every row, else None."""
    for key in items[0]:
        if str(key).lower() != "id":
            continue
        values = [item.get(key) for item in items]
        if all(isinstance(v, str) and _UUID.fullmatch(v) for v in values) and len(set(values)) == len(values):
            return key
    return None


def _alias_rows(
    items: list[dict[str, Any]], drop_keys: Iterable[str], drop_uuid_ids: bool
) -> tuple[list[dict[str, Any]], dict[str, Any], str]:
    """Returns the working rows sent to the LLM, the short-ID map and the synthetic key name."""
    drop = {k.lower() for k in drop_keys}
    primary = _uuid_primary_key(items) if drop_uuid_ids else None

    def kept(key: Any) -> bool:
        return str(key).lower() not in drop and not (primary is not None and key == primary)

    used = {str(k) for item in items for k in item if kept(k)}
    id_key = "_id"
    while id_key in used:
        id_key = "_" + id_key

    id_map: dict[str, Any] = {}
    working = []
    for idx, item in enumerate(items, start=1):
        id_map[str(idx)] = item
        working.append({id_key: idx, **{k: v for k, v in item.items() if kept(k)}})
    return working, id_map, id_key


def pack(
    payload: Any,
    *,
    name: str | None = None,
    prev_payload: Any = None,
    alias_ids: bool = True,
    drop_keys: Iterable[str] = DEFAULT_DROP_KEYS,
    drop_uuid_ids: bool = True,
    measure: Callable[[str], int] = len,
) -> RehydrationContext:
    """
    Compresses a JSON-serializable payload into the most token-efficient dialect.

    `drop_keys` names the heavy identifier fields (case-insensitive) stripped from the
    working copy; with `drop_uuid_ids`, a key named `id` is stripped too when every row
    holds a unique UUID there. Originals come back through `rehydrate`. `measure` sizes the
    encoded text for the zero-regression guardrail: pass a tokenizer's counter
    (e.g. `lambda s: len(enc.encode(s))`) to compare in tokens instead of characters.
    `name` is deprecated and ignored: it named rows in the former `constructor` format.
    """
    if name is not None:
        warnings.warn(
            "pack(name=...) is ignored and will be removed: uniform rows are now sent as CSV, "
            "which has no row name.",
            DeprecationWarning,
            stacklevel=2,
        )
    id_map: dict[str, Any] = {}
    id_key = "_id"
    working_data = payload

    # Synthetic ID Aliasing for lists of dicts (strips heavy UUIDs/GUIDs)
    if (
        alias_ids
        and prev_payload is None
        and isinstance(payload, list)
        and payload
        and all(isinstance(x, dict) for x in payload)
    ):
        working_data, id_map, id_key = _alias_rows(payload, drop_keys, drop_uuid_ids)

    dialect = detect_dialect(working_data, prev_payload=prev_payload)

    if dialect == "unified_diff":
        encoded = encode_unified_diff(prev_payload, payload)
    elif dialect == "csv":
        encoded = encode_csv(working_data)
    elif dialect == "logfmt":
        encoded = encode_logfmt(working_data)
    elif dialect == "arrow_graph":
        encoded = encode_arrow_graph(working_data)
    elif dialect == "min_js":
        encoded = encode_min_js(working_data)
    else:
        encoded = _min_json(working_data)

    # Zero-Regression Guardrail: never emit a larger payload than minified JSON
    if dialect not in ("unified_diff", "minified_json"):
        min_json = _min_json(working_data)
        if measure(encoded) >= measure(min_json):
            dialect = "minified_json"
            encoded = min_json

    return RehydrationContext(dialect=dialect, prompt=encoded, id_map=id_map, id_key=id_key)


def find(
    records: list[dict[str, Any]],
    question: str,
    llm: Callable[[str], str],
    *,
    mode: str = "auto",
    show_values: bool = True,
    max_rows_chars: int = 200_000,
) -> Found:
    """
    Finds the records that answer a question, without sending them to the model.

    `llm` takes a prompt and returns the reply text. The model sees only field names, types, ranges and
    a few values, and writes one filter that runs here on every record. A broken filter gets one retry.

    `mode` is "auto" (read the packed rows when no trustworthy filter comes back), "filter" (never read
    the rows, raise `NeedsRowsError` instead) or "rows" (always read them). `show_values=False` keeps
    every text value out of the prompt, so it never reads the rows either. The rows step raises
    `NeedsRowsError` instead of sending a prompt longer than `max_rows_chars`.
    """
    if mode not in ("auto", "filter", "rows"):
        raise ValueError(f"mode must be 'auto', 'filter' or 'rows', not {mode!r}")
    if mode == "rows" and not show_values:
        raise ValueError("mode='rows' sends the records, so it cannot be used with show_values=False")
    query = Ask(records, question, show_values=show_values)
    if not records:
        return Found([], "filter")

    reason = None
    if mode != "rows":
        prompt = query.prompt
        for _ in range(2):
            reply = llm(prompt)
            try:
                return query.run(reply, allow_guess=mode == "filter")
            except FilterError as exc:
                reason = f"the filter failed twice: {exc}"
                prompt = query.retry_prompt(reply, exc)
            except NeedsRowsError as exc:
                reason = str(exc)
                break
        if mode == "filter" or not show_values:
            raise NeedsRowsError(reason)

    ctx = pack(records)
    prompt = f"{question}\n{ctx.output_instructions()}\n\n{ctx.prompt}"
    if len(prompt) > max_rows_chars:
        raise NeedsRowsError(
            f"{reason or 'reading the rows'}, but that takes {len(prompt):,} characters "
            f"and max_rows_chars is {max_rows_chars:,}"
        )
    matches = ctx.rehydrate(llm(prompt))
    return Found(matches, "rows", reason=reason, rejected=ctx.rejected)
