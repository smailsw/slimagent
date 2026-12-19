"""Seeded synthetic datasets with exact ground truth, one per SlimAgent dialect."""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from typing import Any, Callable

FIRST = ["Ana", "Omar", "Li", "Sara", "Yuki", "Karim", "Lena", "Tom", "Ines", "Ravi", "Maya", "Hugo"]
LAST = ["Silva", "Haddad", "Chen", "Muller", "Sato", "Benali", "Novak", "Smith", "Garcia", "Patel"]
COUNTRIES = ["US", "DE", "FR", "MA", "BR", "JP"]
PRODUCT_ADJ = ["Basic", "Pro", "Mini", "Max"]
PRODUCT_NOUN = ["Pan", "Lamp", "Book", "Kite"]
SERVICES = [
    "gateway",
    "auth",
    "users",
    "payments",
    "ledger",
    "search",
    "catalog",
    "cart",
    "orders",
    "shipping",
    "email",
    "notify",
    "media",
    "reports",
    "billing",
]


@dataclass(frozen=True)
class Dataset:
    name: str
    task: str
    records: list[dict[str, Any]]
    truth: list[dict[str, Any]]
    key_field: str
    key: Callable[[Any], Any]
    expected_dialect: str


def _uuid(rng: random.Random) -> str:
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))


def _pick(rng: random.Random, weighted: dict[str, int]) -> str:
    return rng.choices(list(weighted), weights=list(weighted.values()))[0]


def users(rng: random.Random, n: int = 100) -> Dataset:
    records = [
        {
            "uuid": _uuid(rng),
            "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            "email": f"user{i}@example.com",
            "status": _pick(rng, {"active": 70, "suspended": 15, "pending": 15}),
            "plan": rng.choice(["free", "pro", "team"]),
            "country": rng.choice(COUNTRIES),
            "signup": f"2025-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
        }
        for i in range(n)
    ]
    truth = [r for r in records if r["status"] == "suspended" and r["plan"] == "pro"]
    return Dataset(
        "users_filter",
        "Find all users whose status is suspended and whose plan is pro.",
        records,
        truth,
        "uuid",
        lambda r: r["uuid"],
        "constructor",
    )


def logs(rng: random.Random, n: int = 120) -> Dataset:
    templates = ["request handled", "cache miss", "upstream timeout", "token refreshed", "db retry"]
    records = []
    for i in range(n):
        level = _pick(rng, {"info": 70, "warn": 20, "error": 10})
        event: dict[str, Any] = {
            "id": _uuid(rng),
            "ts": f"2026-12-01T{i // 60:02d}:{i % 60:02d}:{rng.randint(0, 59):02d}Z",
            "level": level,
            "service": rng.choice(["auth", "payments", "search", "api"]),
            "msg": rng.choice(templates),
        }
        if rng.random() < 0.4:
            event["user_id"] = rng.randint(1000, 9999)
        if rng.random() < 0.5:
            event["latency_ms"] = rng.choice([rng.randint(5, 900), rng.randint(900, 3000)])
        if level == "error":
            event["error_code"] = rng.choice(["E502", "E504", "E401"])
        records.append(event)
    truth = [
        r
        for r in records
        if (r["level"] == "error" and r["service"] == "payments") or r.get("latency_ms", 0) > 2000
    ]
    return Dataset(
        "log_triage",
        "Find all error-level events from the payments service, plus every event whose "
        "latency_ms is above 2000.",
        records,
        truth,
        "id",
        lambda r: r["id"],
        "logfmt",
    )


def service_graph(rng: random.Random, n: int = 60) -> Dataset:
    pairs: list[tuple[str, str]] = []
    while len(pairs) < n:
        a, b = rng.sample(SERVICES, 2)
        if (a, b) not in pairs:
            pairs.append((a, b))
    records = [
        {
            "from": a,
            "to": b,
            "protocol": rng.choice(["http", "grpc"]),
            "latency_ms": rng.randint(5, 900),
            "error_rate": round(rng.uniform(0, 0.12), 3),
        }
        for a, b in pairs
    ]
    truth = [r for r in records if r["error_rate"] > 0.05 and r["protocol"] == "grpc"]
    return Dataset(
        "service_graph",
        "Find all calls between services that use grpc and have an error_rate above 0.05.",
        records,
        truth,
        "[from, to]",
        lambda r: (r["from"], r["to"]),
        "arrow_graph",
    )


def orders(rng: random.Random, n: int = 40) -> Dataset:
    records = [
        {
            "uuid": _uuid(rng),
            "status": _pick(rng, {"shipped": 60, "pending": 25, "cancelled": 15}),
            "customer": {"name": f"{rng.choice(FIRST)} {rng.choice(LAST)}", "country": rng.choice(COUNTRIES)},
            "items": [
                {
                    "sku": f"SKU-{rng.randint(100, 999)}",
                    "qty": rng.randint(1, 4),
                    "price": rng.randint(3, 120),
                }
                for _ in range(rng.randint(1, 4))
            ],
        }
        for _ in range(n)
    ]
    truth = [
        r
        for r in records
        if r["status"] == "shipped"
        and r["customer"]["country"] == "DE"
        and sum(item["qty"] for item in r["items"]) > 4
    ]
    return Dataset(
        "orders_nested",
        "Find all shipped orders whose customer is in Germany (DE) and whose items add up to "
        "more than 4 units in total (sum of qty).",
        records,
        truth,
        "uuid",
        lambda r: r["uuid"],
        "min_js",
    )


def products(rng: random.Random, n: int = 50) -> Dataset:
    records = [
        {
            "sku": f"SKU-{1000 + i}",
            "name": f"{rng.choice(PRODUCT_ADJ)} {rng.choice(PRODUCT_NOUN)}",
            "category": rng.choice(["books", "toys", "garden", "kitchen"]),
            "price": round(rng.uniform(5, 80), 2),
            "in_stock": rng.random() < 0.7,
        }
        for i in range(n)
    ]
    truth = [r for r in records if r["in_stock"] and r["category"] == "kitchen" and r["price"] < 30]
    return Dataset(
        "products_no_uuid",
        "Find all in-stock products in the kitchen category priced under 30.",
        records,
        truth,
        "sku",
        lambda r: r["sku"],
        "constructor",
    )


BUILDERS = [users, logs, service_graph, orders, products]


def build_all(seed: int = 7) -> list[Dataset]:
    return [build(random.Random(f"{seed}:{build.__name__}")) for build in BUILDERS]
