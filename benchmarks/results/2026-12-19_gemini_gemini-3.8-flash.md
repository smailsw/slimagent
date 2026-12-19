## gemini / gemini-3.8-flash (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 13,199 | 2,130 | 183 | 3/3 | 1.000 | 0 |
| log_triage | pretty_json_ids | 13,202 | 669 | 2,819 | 3/3 | 1.000 | 0 |
| log_triage | minified_json_ids | 9,678 | 650 | 1,392 | 3/3 | 1.000 | 0 |
| log_triage | toon_ids | 10,960 | 669 | 4,369 | 3/3 | 1.000 | 0 |
| log_triage | toon_pointer | 7,441 | 55 | 1,151 | 3/3 | 1.000 | 0 |
| log_triage | slimagent | 5,760 | 55 | 487 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_objects | 7,063 | 470 | 564 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 7,066 | 79 | 388 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 4,056 | 74 | 498 | 3/3 | 1.000 | 0 |
| orders_nested | toon_ids | 4,185 | 80 | 437 | 3/3 | 1.000 | 0 |
| orders_nested | toon_pointer | 2,998 | 5 | 280 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,854 | 5 | 184 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,876 | 117 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,879 | 20 | 192 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,678 | 17 | 306 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_ids | 1,166 | 18 | 342 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_pointer | 1,309 | 3 | 207 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,435 | 3 | 289 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 3,328 | 826 | 220 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 3,335 | 123 | 655 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,834 | 75 | 758 | 3/3 | 1.000 | 0 |
| service_graph | toon_ids | 1,094 | 123 | 797 | 3/3 | 1.000 | 0 |
| service_graph | toon_pointer | 1,263 | 43 | 701 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,757 | 43 | 504 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 11,058 | 442 | 280 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 11,061 | 147 | 409 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 7,661 | 133 | 709 | 3/3 | 1.000 | 0 |
| users_filter | toon_ids | 6,401 | 150 | 596 | 3/3 | 1.000 | 0 |
| users_filter | toon_pointer | 3,317 | 11 | 302 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 3,692 | 11 | 133 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 37,524 | 3,984 | 1,247 | 15/15 |
| pretty_json_ids | 37,543 | 1,038 | 4,463 | 15/15 |
| minified_json_ids | 24,907 | 950 | 3,662 | 15/15 |
| toon_ids | 23,806 | 1,040 | 6,541 | 15/15 |
| toon_pointer | 16,328 | 117 | 2,642 | 15/15 |
| slimagent | 15,498 | 116 | 1,597 | 15/15 |

SlimAgent vs `toon_pointer`: -5.1% input+output tokens, -9.8% including thinking tokens.

SlimAgent vs `toon_ids`: -37.2% input+output tokens, -45.2% including thinking tokens.

SlimAgent vs `minified_json_ids`: -39.6% input+output tokens, -41.7% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -59.5% input+output tokens, -60.0% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -62.4% input+output tokens, -59.7% including thinking tokens.
