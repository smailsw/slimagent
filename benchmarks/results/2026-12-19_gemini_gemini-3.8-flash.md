## gemini / gemini-3.8-flash (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 13,199 | 2,143 | 821 | 3/3 | 1.000 | 0 |
| log_triage | pretty_json_ids | 13,202 | 669 | 4,318 | 3/3 | 1.000 | 0 |
| log_triage | minified_json_ids | 9,678 | 650 | 2,831 | 3/3 | 1.000 | 0 |
| log_triage | toon_ids | 10,960 | 671 | 2,745 | 3/3 | 1.000 | 0 |
| log_triage | toon_pointer | 7,441 | 55 | 734 | 3/3 | 1.000 | 0 |
| log_triage | slimagent | 5,760 | 55 | 544 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_objects | 7,063 | 470 | 388 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 7,066 | 82 | 496 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 4,056 | 74 | 365 | 3/3 | 1.000 | 0 |
| orders_nested | toon_ids | 4,185 | 80 | 651 | 3/3 | 1.000 | 0 |
| orders_nested | toon_pointer | 2,998 | 5 | 393 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,854 | 5 | 244 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,876 | 117 | 101 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,879 | 20 | 215 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,678 | 17 | 297 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_ids | 1,166 | 18 | 303 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_pointer | 1,309 | 3 | 207 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,230 | 3 | 258 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 3,328 | 826 | 579 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 3,335 | 123 | 659 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,834 | 91 | 737 | 3/3 | 1.000 | 0 |
| service_graph | toon_ids | 1,094 | 123 | 739 | 3/3 | 1.000 | 0 |
| service_graph | toon_pointer | 1,263 | 43 | 651 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,174 | 43 | 438 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 11,058 | 442 | 439 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 11,061 | 147 | 310 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 7,661 | 134 | 920 | 3/3 | 1.000 | 0 |
| users_filter | toon_ids | 6,401 | 147 | 1,046 | 3/3 | 1.000 | 0 |
| users_filter | toon_pointer | 3,317 | 11 | 314 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 3,187 | 11 | 398 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 37,524 | 3,998 | 2,329 | 15/15 |
| pretty_json_ids | 37,543 | 1,041 | 5,997 | 15/15 |
| minified_json_ids | 24,907 | 967 | 5,152 | 15/15 |
| toon_ids | 23,806 | 1,038 | 5,484 | 15/15 |
| toon_pointer | 16,328 | 117 | 2,299 | 15/15 |
| slimagent | 14,205 | 117 | 1,882 | 15/15 |

SlimAgent vs `toon_pointer`: -12.9% input+output tokens, -13.6% including thinking tokens.

SlimAgent vs `toon_ids`: -42.4% input+output tokens, -46.6% including thinking tokens.

SlimAgent vs `minified_json_ids`: -44.6% input+output tokens, -47.8% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -62.9% input+output tokens, -63.7% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -65.5% input+output tokens, -63.0% including thinking tokens.
