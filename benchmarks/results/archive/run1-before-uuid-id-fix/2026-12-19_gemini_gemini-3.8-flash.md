## gemini / gemini-3.8-flash (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 13,199 | 2,143 | 1,464 | 3/3 | 1.000 | 0 |
| log_triage | pretty_json_ids | 13,202 | 669 | 2,810 | 3/3 | 1.000 | 0 |
| log_triage | minified_json_ids | 9,678 | 650 | 2,584 | 3/3 | 1.000 | 0 |
| log_triage | slimagent | 9,929 | 55 | 334 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_objects | 7,063 | 470 | 251 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 7,066 | 80 | 610 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 4,056 | 74 | 347 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,854 | 5 | 235 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,876 | 117 | 99 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,879 | 23 | 308 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,678 | 17 | 321 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,435 | 3 | 366 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 3,328 | 826 | 614 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 3,335 | 123 | 616 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,834 | 75 | 928 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,757 | 43 | 530 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 11,058 | 442 | 424 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 11,061 | 147 | 281 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 7,661 | 133 | 827 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 3,692 | 11 | 257 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 37,524 | 3,998 | 2,851 | 15/15 |
| pretty_json_ids | 37,543 | 1,041 | 4,626 | 15/15 |
| minified_json_ids | 24,907 | 950 | 5,007 | 15/15 |
| slimagent | 19,667 | 117 | 1,723 | 15/15 |

SlimAgent vs `minified_json_ids`: -23.5% input+output tokens, -30.3% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -48.7% input+output tokens, -50.2% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -52.4% input+output tokens, -51.5% including thinking tokens.
