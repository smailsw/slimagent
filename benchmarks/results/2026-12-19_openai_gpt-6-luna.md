## openai / gpt-6-luna (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 9,990 | 1,611 | 199 | 3/3 | 1.000 | 0 |
| log_triage | pretty_json_ids | 9,993 | 433 | 342 | 3/3 | 1.000 | 0 |
| log_triage | minified_json_ids | 7,362 | 425 | 268 | 2/3 | 0.990 | 0 |
| log_triage | toon_ids | 8,452 | 425 | 265 | 2/3 | 0.990 | 0 |
| log_triage | toon_pointer | 5,996 | 41 | 141 | 3/3 | 1.000 | 0 |
| log_triage | slimagent | 4,301 | 41 | 147 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_objects | 5,488 | 368 | 54 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 5,491 | 56 | 63 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 3,311 | 56 | 69 | 3/3 | 1.000 | 0 |
| orders_nested | toon_ids | 3,347 | 56 | 71 | 3/3 | 1.000 | 0 |
| orders_nested | toon_pointer | 2,528 | 9 | 49 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,397 | 9 | 45 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,313 | 100 | 20 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,316 | 17 | 38 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,416 | 17 | 40 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_ids | 871 | 17 | 79 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_pointer | 1,023 | 9 | 38 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 896 | 9 | 48 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 2,681 | 668 | 101 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 2,688 | 82 | 102 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,548 | 82 | 102 | 3/3 | 1.000 | 0 |
| service_graph | toon_ids | 832 | 82 | 98 | 3/3 | 1.000 | 0 |
| service_graph | toon_pointer | 1,010 | 35 | 86 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 863 | 35 | 83 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 8,546 | 352 | 34 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 8,549 | 103 | 49 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 6,050 | 101 | 0 | 3/3 | 1.000 | 0 |
| users_filter | toon_ids | 4,694 | 103 | 51 | 3/3 | 1.000 | 0 |
| users_filter | toon_pointer | 2,525 | 13 | 25 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 2,298 | 13 | 23 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 29,018 | 3,099 | 408 | 15/15 |
| pretty_json_ids | 29,037 | 691 | 594 | 15/15 |
| minified_json_ids | 19,687 | 681 | 478 | 14/15 |
| toon_ids | 18,196 | 683 | 564 | 14/15 |
| toon_pointer | 13,082 | 107 | 338 | 15/15 |
| slimagent | 10,755 | 107 | 346 | 15/15 |

SlimAgent vs `toon_pointer`: -17.6% input+output tokens, -17.1% including thinking tokens.

SlimAgent vs `toon_ids`: -42.5% input+output tokens, -42.4% including thinking tokens.

SlimAgent vs `minified_json_ids`: -46.7% input+output tokens, -46.2% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -63.5% input+output tokens, -63.0% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -66.2% input+output tokens, -65.5% including thinking tokens.
