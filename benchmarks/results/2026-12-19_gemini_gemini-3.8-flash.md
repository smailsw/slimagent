## gemini / gemini-3.8-flash (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 13,199 | 2,143 | 1,818 | 3/3 | 1.000 | 0 |
| log_triage | pretty_json_ids | 13,202 | 669 | 2,077 | 3/3 | 1.000 | 0 |
| log_triage | minified_json_ids | 9,678 | 669 | 1,213 | 3/3 | 1.000 | 0 |
| log_triage | slimagent | 5,760 | 55 | 715 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_objects | 7,063 | 470 | 354 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 7,066 | 82 | 501 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 4,056 | 74 | 276 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,854 | 5 | 237 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,876 | 117 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,879 | 23 | 324 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,678 | 17 | 302 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,435 | 3 | 304 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 3,328 | 826 | 620 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 3,335 | 123 | 613 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,834 | 75 | 939 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,757 | 43 | 437 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 11,058 | 442 | 417 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 11,061 | 147 | 495 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 7,661 | 133 | 631 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 3,692 | 11 | 232 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 37,524 | 3,997 | 3,209 | 15/15 |
| pretty_json_ids | 37,543 | 1,044 | 4,009 | 15/15 |
| minified_json_ids | 24,907 | 968 | 3,361 | 15/15 |
| slimagent | 15,498 | 117 | 1,925 | 15/15 |

SlimAgent vs `minified_json_ids`: -39.7% input+output tokens, -40.0% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -59.5% input+output tokens, -58.8% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -62.4% input+output tokens, -60.8% including thinking tokens.
