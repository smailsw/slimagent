"""Filter mode: the model writes one filter from the field names, and Python runs it on every record.

The expression runs in a small interpreter over a whitelisted syntax tree. It is never passed to `eval`.
"""

from __future__ import annotations

import ast
import json
import operator
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

Record = dict[str, Any]

_COMPARE: dict[type, Callable[[Any, Any], Any]] = {
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}
_ARITHMETIC: dict[type, Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_REDUCERS: dict[str, Callable[[Any], Any]] = {"sum": sum, "min": min, "max": max, "any": any, "all": all}
_FUNCTIONS: dict[str, Callable[..., Any]] = {
    "len": len,
    "str": str,
    "int": int,
    "float": float,
    "abs": abs,
    "round": round,
}
_METHODS = frozenset({"lower", "upper", "strip", "startswith", "endswith", "split"})
_TYPES: dict[str, type] = {"str": str, "int": int, "float": float, "bool": bool, "list": list, "dict": dict}
_DATE = re.compile(r"\d{4}-\d{2}(-\d{2}([T ][\d:.]*(Z|[+-][\d:]+)?)?)?")
_CALENDAR = re.compile(
    r"(?i:jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|may|june?|july?|aug(ust)?|sep(t(ember)?)?"
    r"|oct(ober)?|nov(ember)?|dec(ember)?|(mon|tues?|wed(nes)?|thu(rs)?|fri|sat(ur)?|sun)(day)?)"
)
_FENCE = re.compile(r"```(?:python|py)?\s*\n?(.*?)```", re.DOTALL)

_PROMPT = """{question}

You cannot see the {count} records, only their fields:
{card}

Reply with ONLY one Python boolean expression that is true for each record that answers the question.
- `r` is ONE record. There is no list of records.
- [*] marks a list: use any(x["a"] > 1 for x in r["list"]), sum(...), or "value" in r["list"].
- Missing fields and nulls are None. None never satisfies <, > or in.
- Cover every condition in the question.
If the answer depends on what free text means (a name, a title, a message),
do not guess values you cannot see: reply only READ."""

_RETRY = """

Your previous reply was:
{reply}
It failed: {error}
Reply with ONLY the corrected expression."""


class FilterError(ValueError):
    """The expression is not allowed, or it cannot run on these records."""


class NeedsRowsError(ValueError):
    """The question cannot be answered from the field names; the model has to read the rows."""


class Filter:
    """One boolean expression over a record `r`. Missing fields and nulls are both None."""

    MAX_CHARS = 2_000
    MAX_STEPS = 100_000

    def __init__(self, source: str):
        self.source = source.strip()
        if len(self.source) > self.MAX_CHARS:
            raise FilterError(f"the expression is longer than {self.MAX_CHARS} characters")
        try:
            # Wrapped so that an expression spread over several lines still parses.
            self._tree = ast.parse(f"(\n{self.source}\n)", mode="eval").body
        except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
            raise FilterError(f"not a valid expression ({exc})") from None
        always_true = isinstance(self._tree, (ast.Tuple, ast.List, ast.Set, ast.GeneratorExp, ast.ListComp))
        if always_true or (isinstance(self._tree, ast.Constant) and not isinstance(self._tree.value, bool)):
            raise FilterError("the expression must be true or false for a record")

    def __repr__(self) -> str:
        return f"Filter({self.source!r})"

    def matches(self, record: Record) -> bool:
        self._steps = 0
        try:
            return bool(self._eval(self._tree, {"r": record}))
        except FilterError:
            raise
        except (TypeError, ValueError, LookupError, ArithmeticError, RecursionError) as exc:
            raise FilterError(f"{type(exc).__name__}: {exc}") from None

    def field_names(self) -> list[str]:
        """Every field name the expression looks up, at any depth."""
        return [node.value for node in self._key_nodes()]

    def text_values(self) -> list[str]:
        """Every text value the expression compares with, leaving out field names."""
        keys = {id(node) for node in self._key_nodes()}
        return [
            node.value
            for node in ast.walk(self._tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in keys
        ]

    def _key_nodes(self) -> Iterator[Any]:
        for node in ast.walk(self._tree):
            key: Any = None
            if isinstance(node, ast.Subscript):
                key = node.slice
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                key = node.args[0] if node.func.attr == "get" and node.args else None
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                yield key

    def _eval(self, node: ast.AST, env: Record) -> Any:
        self._steps += 1
        if self._steps > self.MAX_STEPS:
            raise FilterError("the expression does too much work on one record")
        handler = getattr(self, "_on_" + type(node).__name__, None)
        if handler is None:
            raise FilterError(f"{type(node).__name__} is not allowed")
        return handler(node, env)

    def _on_Constant(self, node: ast.Constant, env: Record) -> Any:
        return node.value

    def _on_Name(self, node: ast.Name, env: Record) -> Any:
        if node.id not in env:
            raise FilterError(f"unknown name {node.id!r}; the only record is r")
        return env[node.id]

    def _on_List(self, node: Any, env: Record) -> list[Any]:
        return [self._eval(item, env) for item in node.elts]

    _on_Tuple = _on_Set = _on_List

    def _on_Dict(self, node: ast.Dict, env: Record) -> Record:
        if node.keys:
            raise FilterError("only an empty dict is allowed")
        return {}

    def _on_BoolOp(self, node: ast.BoolOp, env: Record) -> Any:
        stop = isinstance(node.op, ast.Or)
        value: Any = None
        for item in node.values:
            value = self._eval(item, env)
            if bool(value) is stop:
                break
        return value

    def _on_UnaryOp(self, node: ast.UnaryOp, env: Record) -> Any:
        value = self._eval(node.operand, env)
        if isinstance(node.op, ast.Not):
            return not value
        if isinstance(node.op, ast.USub):
            return None if value is None else -value
        raise FilterError(f"{type(node.op).__name__} is not allowed")

    def _on_IfExp(self, node: ast.IfExp, env: Record) -> Any:
        return self._eval(node.body if self._eval(node.test, env) else node.orelse, env)

    def _on_BinOp(self, node: ast.BinOp, env: Record) -> Any:
        apply = _ARITHMETIC.get(type(node.op))
        if apply is None:
            raise FilterError(f"{type(node.op).__name__} is not allowed")
        left, right = self._eval(node.left, env), self._eval(node.right, env)
        if left is None or right is None:
            return None
        if not (isinstance(left, (int, float)) and isinstance(right, (int, float))):
            raise FilterError("arithmetic needs numbers")
        return apply(left, right)

    def _on_Compare(self, node: ast.Compare, env: Record) -> bool:
        left = self._eval(node.left, env)
        for op, item in zip(node.ops, node.comparators):
            right = self._eval(item, env)
            if not self._compare(op, left, right):
                return False
            left = right
        return True

    @staticmethod
    def _compare(op: ast.cmpop, left: Any, right: Any) -> bool:
        if isinstance(op, (ast.Eq, ast.Is)):
            return bool(left == right)
        if isinstance(op, (ast.NotEq, ast.IsNot)):
            return bool(left != right)
        if isinstance(op, (ast.In, ast.NotIn)):
            found = left is not None and right is not None and left in right
            return found is isinstance(op, ast.In)
        if left is None or right is None:
            return False
        if isinstance(left, str) is not isinstance(right, str):
            raise FilterError(f"cannot order {type(left).__name__} against {type(right).__name__}")
        return bool(_COMPARE[type(op)](left, right))

    def _on_Subscript(self, node: ast.Subscript, env: Record) -> Any:
        base = self._eval(node.value, env)
        if base is None:
            return None
        if isinstance(node.slice, ast.Slice):
            bounds = (node.slice.lower, node.slice.upper, node.slice.step)
            return base[slice(*(None if bound is None else self._eval(bound, env) for bound in bounds))]
        key = self._eval(node.slice, env)
        if isinstance(base, dict):
            return base.get(key)
        return base[key] if -len(base) <= key < len(base) else None

    def _on_GeneratorExp(self, node: Any, env: Record) -> list[Any]:
        loop = node.generators[0]
        if len(node.generators) != 1 or not isinstance(loop.target, ast.Name):
            raise FilterError("only one simple loop is allowed")
        out = []
        for item in self._eval(loop.iter, env) or []:
            scope = {**env, loop.target.id: item}
            if all(self._eval(condition, scope) for condition in loop.ifs):
                out.append(self._eval(node.elt, scope))
        return out

    _on_ListComp = _on_SetComp = _on_GeneratorExp

    def _on_Call(self, node: ast.Call, env: Record) -> Any:
        if node.keywords:
            raise FilterError("keyword arguments are not allowed")
        if isinstance(node.func, ast.Attribute):
            base = self._eval(node.func.value, env)
            return self._method(base, node.func.attr, [self._eval(arg, env) for arg in node.args])
        name = node.func.id if isinstance(node.func, ast.Name) else type(node.func).__name__
        if name == "isinstance" and len(node.args) == 2:
            return isinstance(self._eval(node.args[0], env), self._types(node.args[1]))
        if not node.args or (name not in _REDUCERS and name not in _FUNCTIONS):
            raise FilterError(f"function {name!r} is not allowed")
        args = [self._eval(arg, env) for arg in node.args]
        if name in _REDUCERS:
            values = args[0] if len(args) == 1 else args
            if name != "all":
                values = [value for value in values or [] if value is not None]
            return None if name in ("min", "max") and not values else _REDUCERS[name](values or [])
        if args[0] is None:
            return 0 if name == "len" else None
        if name == "round" and len(args) > 1 and not 0 <= args[1] <= 20:
            raise FilterError("round() takes 0 to 20 decimals")
        return _FUNCTIONS[name](*args)

    @staticmethod
    def _types(node: ast.expr) -> tuple[type, ...]:
        names = node.elts if isinstance(node, ast.Tuple) else [node]
        types = [_TYPES.get(name.id) if isinstance(name, ast.Name) else None for name in names]
        if None in types:
            raise FilterError("isinstance() takes only basic types")
        return tuple(found for found in types if found is not None)

    @staticmethod
    def _method(base: Any, name: str, args: list[Any]) -> Any:
        if name == "get" and args and (base is None or isinstance(base, dict)):
            value = (base or {}).get(args[0])
            return args[1] if value is None and len(args) > 1 else value
        if name not in _METHODS:
            raise FilterError(f"method {name!r} is not allowed")
        if base is None:
            return None
        text = base if isinstance(base, str) else str(base)
        return getattr(text, name)(*(tuple(arg) if isinstance(arg, list) else arg for arg in args))


def _fields(records: list[Record]) -> dict[str, list[Any]]:
    """Path as the model should write it -> every value found there."""
    found: dict[str, list[Any]] = {}

    def walk(path: str, value: Any) -> None:
        if isinstance(value, dict) and value:
            for key, item in value.items():
                walk(f"{path}[{json.dumps(key, ensure_ascii=False)}]", item)
        elif isinstance(value, list):
            if not value:
                found.setdefault(path + "[*]", [])
            for item in value:
                walk(path + "[*]", item)
        else:
            found.setdefault(path, []).append(value)

    for record in records:
        walk("r", record)
    return found


def _type_name(value: Any) -> str:
    if isinstance(value, bool):
        return "true/false"
    if isinstance(value, (int, float)):
        return "number"
    return "text" if isinstance(value, str) else type(value).__name__


def _describe(records: list[Record], show_values: bool, max_values: int) -> tuple[str, list[str]]:
    lines, shown_texts = [], []
    for path, raw in _fields(records).items():
        values = [value for value in raw if value is not None]
        if not values:
            lines.append(f"{path}: always {'empty' if path.endswith('[*]') else 'null'}")
            continue
        types = sorted({_type_name(value) for value in values})
        line = f"{path}: {' or '.join(types)}"
        if "[*]" not in path and len(values) < len(records):
            line += f", filled in {len(values)}/{len(records)}"
        if types == ["number"]:
            line += f", {min(values)} to {max(values)}"
        elif show_values and types != ["true/false"]:
            texts = list(dict.fromkeys(str(value) for value in values))
            few = len(texts) <= max_values
            shown = [text[:60] for text in (texts if few else texts[:3])]
            shown_texts += shown
            quoted = ", ".join(json.dumps(text, ensure_ascii=False) for text in shown)
            line += f", {'one of' if few else 'e.g.'} {quoted}"
        lines.append(line)
    return "\n".join(lines), shown_texts


def field_card(records: list[Record], *, show_values: bool = True, max_values: int = 15) -> str:
    """One line per field: its path, type, how often it is filled in, and its range or some values.

    With ``show_values=False``, no text value from the records appears; number ranges still do.
    """
    return _describe(records, show_values, max_values)[0]


@dataclass(frozen=True)
class Found:
    """The matching records, and how they were found."""

    records: list[Record]
    mode: str
    """``"filter"``, or ``"rows"`` when the model read the rows."""
    filter: str | None = None
    reason: str | None = None
    """Why the model had to read the rows, if it did."""
    guessed: list[str] = field(default_factory=list)
    """Text values in the filter that are neither in the question nor on the field card."""
    rejected: list[str] = field(default_factory=list)
    """IDs in a rows reply that were never sent."""


class Ask:
    """One question about some records: send ``prompt`` to a model, then pass its reply to ``run``."""

    def __init__(self, records: list[Record], question: str, *, show_values: bool = True):
        if not all(isinstance(record, dict) for record in records):
            raise TypeError("records must be a list of dicts")
        self.records = records
        self.question = question
        card, shown = _describe(records, show_values, 15)
        self.prompt = _PROMPT.format(question=question, count=len(records), card=card)
        self._known_text = "\n".join([question, *shown]).lower()
        self._names = set(self._field_names(records))

    @classmethod
    def _field_names(cls, value: Any) -> Iterator[str]:
        if isinstance(value, dict):
            yield from value
        if isinstance(value, (dict, list)):
            for item in value.values() if isinstance(value, dict) else value:
                yield from cls._field_names(item)

    def run(self, reply: str, *, allow_guess: bool = False) -> Found:
        """Runs the filter in a model's reply.

        Raises ``FilterError`` when it is broken (``retry_prompt`` asks for a fix), and
        ``NeedsRowsError`` when the model asked to read the rows or guessed a value it never saw.
        """
        source = self._clean(reply)
        if source.strip(" .'\"").upper() == "READ":
            raise NeedsRowsError("the model asked to read the rows")
        query = Filter(source)
        for name in query.field_names():
            if name not in self._names:
                raise FilterError(f"there is no field named {name!r}")
        matches = [record.copy() for record in self.records if query.matches(record)]
        guessed = [text for text in query.text_values() if self._is_guess(text)]
        if guessed and not allow_guess:
            raise NeedsRowsError(f"the filter guessed values it was never shown: {', '.join(guessed)}")
        return Found(matches, "filter", filter=query.source, guessed=guessed)

    def retry_prompt(self, reply: str, error: FilterError) -> str:
        return self.prompt + _RETRY.format(reply=self._clean(reply)[: Filter.MAX_CHARS], error=error)

    @staticmethod
    def _clean(reply: str) -> str:
        fenced = _FENCE.search(reply)
        return (fenced.group(1) if fenced else reply).strip().strip("`").strip()

    def _is_guess(self, text: str) -> bool:
        has_letters = any(char.isalpha() for char in text)
        if not has_letters or _DATE.fullmatch(text) or _CALENDAR.fullmatch(text):
            return False
        return text.lower() not in self._known_text


def ask(records: list[Record], question: str, *, show_values: bool = True) -> Ask:
    """Prepares a question for callers who make the model call themselves. See ``find``."""
    return Ask(records, question, show_values=show_values)
