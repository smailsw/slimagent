## openai / gpt-6-luna (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 9,990 | 1,611 | 204 | 3/3 | 1.000 | 0 |
| log_triage | pretty_json_ids | 9,993 | 445 | 351 | 3/3 | 1.000 | 0 |
| log_triage | minified_json_ids | 7,362 | 417 | 282 | 1/3 | 0.981 | 0 |
| log_triage | toon_ids | 8,452 | 433 | 238 | 3/3 | 1.000 | 0 |
| log_triage | toon_pointer | 5,996 | 41 | 133 | 3/3 | 1.000 | 0 |
| log_triage | slimagent | 4,301 | 41 | 133 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_objects | 5,488 | 368 | 66 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 5,491 | 56 | 54 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 3,311 | 56 | 64 | 3/3 | 1.000 | 0 |
| orders_nested | toon_ids | 3,347 | 56 | 70 | 3/3 | 1.000 | 0 |
| orders_nested | toon_pointer | 2,528 | 9 | 51 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,397 | 9 | 57 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,313 | 100 | 21 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,316 | 17 | 34 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,416 | 16 | 26 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_ids | 871 | 17 | 87 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_pointer | 1,023 | 9 | 36 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,154 | 9 | 34 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 2,681 | 668 | 102 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 2,688 | 82 | 101 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,548 | 82 | 101 | 3/3 | 1.000 | 0 |
| service_graph | toon_ids | 832 | 82 | 100 | 3/3 | 1.000 | 0 |
| service_graph | toon_pointer | 1,010 | 35 | 82 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,266 | 35 | 84 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 8,546 | 352 | 27 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 8,549 | 103 | 74 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 6,050 | 101 | 0 | 3/3 | 1.000 | 0 |
| users_filter | toon_ids | 4,694 | 103 | 52 | 3/3 | 1.000 | 0 |
| users_filter | toon_pointer | 2,525 | 13 | 26 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 2,850 | 13 | 25 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 29,018 | 3,099 | 420 | 15/15 |
| pretty_json_ids | 29,037 | 703 | 613 | 15/15 |
| minified_json_ids | 19,687 | 672 | 472 | 13/15 |
| toon_ids | 18,196 | 691 | 547 | 15/15 |
| toon_pointer | 13,082 | 107 | 328 | 15/15 |
| slimagent | 11,968 | 107 | 333 | 15/15 |

SlimAgent vs `toon_pointer`: -8.4% input+output tokens, -8.2% including thinking tokens.

SlimAgent vs `toon_ids`: -36.1% input+output tokens, -36.2% including thinking tokens.

SlimAgent vs `minified_json_ids`: -40.7% input+output tokens, -40.4% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -59.4% input+output tokens, -59.1% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -62.4% input+output tokens, -61.9% including thinking tokens.
