## gemini / gemini-3.5-flash-lite (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 13,199 | 2,007 | 0 | 0/3 | 0.971 | 0 |
| log_triage | pretty_json_ids | 13,202 | 606 | 0 | 0/3 | 0.932 | 0 |
| log_triage | minified_json_ids | 9,678 | 411 | 0 | 0/3 | 0.758 | 0 |
| log_triage | slimagent | 5,760 | 46 | 0 | 0/3 | 0.909 | 0 |
| orders_nested | pretty_json_objects | 7,063 | 470 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 7,066 | 106 | 0 | 1/3 | 0.867 | 0 |
| orders_nested | minified_json_ids | 4,056 | 82 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,854 | 5 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,876 | 117 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,879 | 25 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,678 | 20 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,435 | 3 | 0 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 3,328 | 826 | 0 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 3,335 | 123 | 0 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,834 | 123 | 0 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,757 | 43 | 0 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 11,058 | 442 | 0 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 11,061 | 147 | 0 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 7,661 | 147 | 0 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 3,692 | 11 | 0 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 37,524 | 3,862 | 0 | 12/15 |
| pretty_json_ids | 37,543 | 1,007 | 0 | 10/15 |
| minified_json_ids | 24,907 | 783 | 0 | 12/15 |
| slimagent | 15,498 | 108 | 0 | 12/15 |

SlimAgent vs `minified_json_ids`: -39.3% input+output tokens, -39.3% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -59.5% input+output tokens, -59.5% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -62.3% input+output tokens, -62.3% including thinking tokens.
