<!-- Run on a Colab L4 GPU with the prototype of filter mode, before it moved into the library. Raw replies were not kept. -->

# Filter mode vs reading rows

Exact answers, as filter / filter + second look / rows

| model | benchmark | loose | real data | tokens per question |
|---|---|---|---|---|
| gemma4:12b | 15/15 · 15/15 · 11/15 | 15/15 · 15/15 · 6/15 | 10/10 · 10/10 · 4/10 | 567 · 1422 · 4342 |
| qwen3.5:9b | 15/15 · 15/15 · 6/15 | 9/15 · 9/15 · 0/15 | 9/10 · 9/10 · 2/10 | 554 · 1381 · 4181 |
| granite4.1:8b | 15/15 · 15/15 · 3/15 | 12/15 · 12/15 · 0/15 | 8/10 · 8/10 · 0/10 | 488 · 1196 · 3244 |
| llama3.1:8b | 12/15 · 12/15 · 0/15 | 9/15 · 9/15 · 0/15 | 6/10 · 6/10 · 0/10 | 567 · 1265 · 3134 |
| granite4:3b | 13/15 · 13/15 · 0/15 | 9/15 · 9/15 · 0/15 | 4/10 · 4/10 · 0/10 | 497 · 1207 · 3377 |
| gpt-oss:20b | 15/15 · 15/15 · 10/15 | 12/15 · 13/15 · 7/15 | 10/10 · 10/10 · 3/10 | 591 · 1427 · 4210 |

| model | READ when it should | READ when it should not | retried | second look fixed / broke |
|---|---|---|---|---|
| gemma4:12b | 8/10 | 0/40 | 0 | 0 / 0 |
| qwen3.5:9b | 0/10 | 0/40 | 0 | 0 / 0 |
| granite4.1:8b | 0/10 | 0/40 | 0 | 0 / 0 |
| llama3.1:8b | 0/10 | 0/40 | 5 | 0 / 0 |
| granite4:3b | 0/10 | 0/40 | 0 | 0 / 0 |
| gpt-oss:20b | 7/10 | 0/40 | 0 | 1 / 0 |

| model | rows | filter exact | filter tokens | rows exact | rows tokens |
|---|---|---|---|---|---|
| gemma4:12b | 100 | 3/3 | 509 | 1/3 | 5110 |
| gemma4:12b | 1000 | 3/3 | 512 | too big | - |
| gemma4:12b | 10000 | 3/3 | 515 | too big | - |
| qwen3.5:9b | 100 | 3/3 | 494 | 1/3 | 4855 |
| qwen3.5:9b | 1000 | 3/3 | 497 | too big | - |
| qwen3.5:9b | 10000 | 3/3 | 500 | too big | - |
| granite4.1:8b | 100 | 3/3 | 430 | 0/3 | 4226 |
| granite4.1:8b | 1000 | 3/3 | 432 | too big | - |
| granite4.1:8b | 10000 | 3/3 | 433 | too big | - |
| llama3.1:8b | 100 | 2/3 | 454 | 0/3 | 5280 |
| llama3.1:8b | 1000 | 2/3 | 459 | too big | - |
| llama3.1:8b | 10000 | 2/3 | 458 | too big | - |
| granite4:3b | 100 | 3/3 | 449 | 0/3 | 4031 |
| granite4:3b | 1000 | 3/3 | 451 | too big | - |
| granite4:3b | 10000 | 2/3 | 455 | too big | - |
| gpt-oss:20b | 100 | 3/3 | 553 | 2/3 | 4591 |
| gpt-oss:20b | 1000 | 3/3 | 553 | too big | - |
| gpt-oss:20b | 10000 | 3/3 | 554 | too big | - |

## Wrong filters (at most 5 per model)

gemma4:12b: 2
- judgement/judge_6/0: `r["Title"] is not None and any(word in r["Title"].lower() for word in ["winter", "snow", "ice", "frozen", "holiday", "christmas", "solstice"])` (f1 n/a)
- judgement/judge_8/0: `r["Creative Type"] == "Factual" or r["Creative Type"] == "Dramatization" or (r["Creative Type"] == "Historical Fiction" and r["Source"] == "Based on Play") or (r["Creative Type"] =` (f1 n/a)
qwen3.5:9b: 17
- loose/users_date/7: `r["signup"].startswith("2025-10") and r["status"] == "pending"` (f1 0.0)
- loose/logs_missing/7: `r["user_id"] is None` (f1 0.262)
- loose/users_date/11: `r["signup"].startswith("2025-10") and r["status"] == "pending"` (f1 0.333)
- loose/logs_missing/11: `r["user_id"] is None` (f1 0.2)
- loose/users_date/23: `r["signup"].startswith("2025-10") and r["signup"].startswith("2025-11") and r["status"] == "pending"` (f1 0.0)
granite4.1:8b: 15
- loose/users_loose/7: `(r["status"] == "suspended") and (r["country"] in ["MA", "BR"])` (f1 0.909)
- loose/users_loose/11: `(r["status"] == "suspended") and (r["country"] in ["MA", "BR"])` (f1 0.5)
- loose/logs_missing/11: `r["user_id"] is None` (f1 0.2)
- real/movies_flops/0: `r["Worldwide Gross"] < r["Production Budget"]` (f1 0.077)
- real/quakes_other/0: `r["type"] != "earthquake" and r["properties"]["mag"] > 1.5` (f1 0.044)
llama3.1:8b: 26
- benchmark/logs/7: `(r["level"] == "error") or (r["latency_ms"] > 2000)` (f1 0.735)
- loose/users_date/7: `r["status"] == "pending"` (f1 0.154)
- loose/logs_missing/7: `r["user_id"] is None` (f1 0.262)
- benchmark/logs/11: `(r["level"] == "error") or (r["service"] == "payments") or (r["latency_ms"] > 2000)` (f1 0.608)
- loose/users_date/11: `r["status"] == "pending"` (f1 0.417)
granite4:3b: 25
- benchmark/logs/7: `r["level"] == "error" and r["service"] == "payments" or r["level"] == "error" and r["latency_ms"] > 2000` (f1 0.56)
- loose/users_loose/7: `r["country"] in ["MA", "BR"] and r["status"] == "suspended"` (f1 0.909)
- loose/orders_value/7: `r["status"] == "shipped" and r["status"] != "cancelled" and sum([x["qty"] * x["price"] for x in r["items"]]) > 300` (f1 0.759)
- loose/users_loose/11: `r["country"] in ["MA", "BR"] and r["status"] == "suspended"` (f1 0.5)
- loose/orders_value/11: `r["status"] == "shipped" and r["status"] != "cancelled" and sum(item["qty"] * item["price"] for item in r["items"]) > 300` (f1 0.8)
gpt-oss:20b: 6
- loose/users_loose/7: `r["status"] == "suspended" and r["country"] in ("BR", "MA")` (f1 0.909)
- loose/users_date/7: `(r["status"] == "pending") and ("2025-07-01" <= r["signup"] <= "2025-09-30")` (f1 0.0)
- loose/users_date/11: `(r["status"] == "pending") and ("2025-07-01" <= r["signup"] <= "2025-09-30")` (f1 0.0)
- judgement/judge_3/0: `any(word.lower() in r["Title"].lower() for word in ["love", "romance", "heart", "affair", "passion", "crush", "date", "marriage", "together"])` (f1 n/a)
- judgement/judge_6/0: `r["Title"] is not None and isinstance(r["Title"], str) and any(word in r["Title"] for word in ["Winter", "Snow", "Frost", "Ice", "Cold", "Chill"])` (unknown name 'str'; the only record is r)
