## gemini / gemini-3.5-flash-lite (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 13,199 | 2,007 | 0 | 0/3 | 0.971 | 0 |
| log_triage | pretty_json_ids | 13,202 | 593 | 0 | 0/3 | 0.922 | 0 |
| log_triage | minified_json_ids | 9,678 | 424 | 0 | 0/3 | 0.743 | 0 |
| log_triage | toon_ids | 10,960 | 718 | 0 | 0/3 | 0.913 | 0 |
| log_triage | toon_pointer | 7,441 | 45 | 0 | 0/3 | 0.894 | 0 |
| log_triage | slimagent | 5,760 | 46 | 0 | 0/3 | 0.909 | 0 |
| orders_nested | pretty_json_objects | 7,063 | 470 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 7,066 | 82 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 4,056 | 82 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | toon_ids | 4,185 | 82 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | toon_pointer | 2,998 | 5 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,854 | 5 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,876 | 117 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,879 | 25 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,678 | 18 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_ids | 1,166 | 25 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_pointer | 1,309 | 3 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,435 | 3 | 0 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 3,328 | 826 | 0 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 3,335 | 123 | 0 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,834 | 123 | 0 | 3/3 | 1.000 | 0 |
| service_graph | toon_ids | 1,094 | 123 | 0 | 3/3 | 1.000 | 0 |
| service_graph | toon_pointer | 1,263 | 43 | 0 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,757 | 43 | 0 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 11,058 | 442 | 0 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 11,061 | 147 | 0 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 7,661 | 147 | 0 | 3/3 | 1.000 | 0 |
| users_filter | toon_ids | 6,401 | 147 | 0 | 3/3 | 1.000 | 0 |
| users_filter | toon_pointer | 3,317 | 12 | 0 | 2/3 | 0.667 | 0 |
| users_filter | slimagent | 3,692 | 11 | 0 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 37,524 | 3,862 | 0 | 12/15 |
| pretty_json_ids | 37,543 | 970 | 0 | 12/15 |
| minified_json_ids | 24,907 | 794 | 0 | 12/15 |
| toon_ids | 23,806 | 1,095 | 0 | 12/15 |
| toon_pointer | 16,328 | 108 | 0 | 11/15 |
| slimagent | 15,498 | 108 | 0 | 12/15 |

SlimAgent vs `toon_pointer`: -5.1% input+output tokens, -5.1% including thinking tokens.

SlimAgent vs `toon_ids`: -37.3% input+output tokens, -37.3% including thinking tokens.

SlimAgent vs `minified_json_ids`: -39.3% input+output tokens, -39.3% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -59.5% input+output tokens, -59.5% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -62.3% input+output tokens, -62.3% including thinking tokens.
