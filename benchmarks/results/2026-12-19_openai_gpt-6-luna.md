## openai / gpt-6-luna (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 9,990 | 1,550 | 291 | 2/3 | 0.980 | 0 |
| log_triage | pretty_json_ids | 9,993 | 425 | 423 | 2/3 | 0.990 | 0 |
| log_triage | minified_json_ids | 7,362 | 425 | 226 | 2/3 | 0.990 | 0 |
| log_triage | slimagent | 4,301 | 41 | 122 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_objects | 5,488 | 368 | 54 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 5,491 | 56 | 61 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 3,311 | 56 | 64 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,397 | 9 | 52 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,313 | 100 | 20 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,316 | 17 | 37 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,416 | 16 | 22 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,154 | 9 | 33 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 2,681 | 668 | 99 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 2,688 | 82 | 97 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,548 | 82 | 98 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,266 | 35 | 78 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 8,546 | 352 | 34 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 8,549 | 103 | 36 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 6,050 | 101 | 0 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 2,850 | 13 | 23 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 29,018 | 3,038 | 498 | 14/15 |
| pretty_json_ids | 29,037 | 683 | 655 | 14/15 |
| minified_json_ids | 19,687 | 680 | 409 | 14/15 |
| slimagent | 11,968 | 107 | 309 | 15/15 |

SlimAgent vs `minified_json_ids`: -40.7% input+output tokens, -40.4% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -59.4% input+output tokens, -59.2% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -62.3% input+output tokens, -62.0% including thinking tokens.
