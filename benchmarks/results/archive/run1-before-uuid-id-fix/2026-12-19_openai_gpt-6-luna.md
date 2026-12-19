## openai / gpt-6-luna (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 9,990 | 1,611 | 313 | 3/3 | 1.000 | 0 |
| log_triage | pretty_json_ids | 9,993 | 461 | 281 | 2/3 | 0.990 | 0 |
| log_triage | minified_json_ids | 7,362 | 425 | 219 | 2/3 | 0.990 | 0 |
| log_triage | slimagent | 7,248 | 41 | 176 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_objects | 5,488 | 368 | 61 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 5,491 | 56 | 53 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 3,311 | 56 | 66 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,397 | 9 | 47 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,313 | 100 | 25 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,316 | 17 | 50 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,416 | 16 | 22 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,154 | 9 | 32 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 2,681 | 668 | 100 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 2,688 | 82 | 99 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,548 | 82 | 98 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,266 | 35 | 82 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 8,546 | 352 | 49 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 8,549 | 103 | 36 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 6,050 | 103 | 41 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 2,850 | 13 | 25 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 29,018 | 3,099 | 548 | 15/15 |
| pretty_json_ids | 29,037 | 719 | 519 | 14/15 |
| minified_json_ids | 19,687 | 682 | 445 | 14/15 |
| slimagent | 14,915 | 107 | 363 | 15/15 |

SlimAgent vs `minified_json_ids`: -26.3% input+output tokens, -26.1% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -49.5% input+output tokens, -49.2% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -53.2% input+output tokens, -52.9% including thinking tokens.
