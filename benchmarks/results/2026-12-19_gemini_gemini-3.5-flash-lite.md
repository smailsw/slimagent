## gemini / gemini-3.5-flash-lite (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 13,199 | 1,924 | 0 | 0/3 | 0.951 | 0 |
| log_triage | pretty_json_ids | 13,202 | 594 | 0 | 0/3 | 0.941 | 0 |
| log_triage | minified_json_ids | 9,678 | 423 | 0 | 0/3 | 0.771 | 0 |
| log_triage | toon_ids | 10,960 | 729 | 0 | 0/3 | 0.889 | 0 |
| log_triage | toon_pointer | 7,441 | 49 | 0 | 0/3 | 0.941 | 0 |
| log_triage | slimagent | 5,760 | 46 | 0 | 0/3 | 0.909 | 0 |
| orders_nested | pretty_json_objects | 7,063 | 470 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | pretty_json_ids | 7,066 | 82 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | minified_json_ids | 4,056 | 82 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | toon_ids | 4,185 | 82 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | toon_pointer | 2,998 | 5 | 0 | 3/3 | 1.000 | 0 |
| orders_nested | slimagent | 2,854 | 5 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_objects | 2,876 | 117 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | pretty_json_ids | 2,879 | 25 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | minified_json_ids | 1,678 | 23 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_ids | 1,166 | 25 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | toon_pointer | 1,309 | 3 | 0 | 3/3 | 1.000 | 0 |
| products_no_uuid | slimagent | 1,230 | 3 | 0 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_objects | 3,328 | 826 | 0 | 3/3 | 1.000 | 0 |
| service_graph | pretty_json_ids | 3,335 | 123 | 0 | 3/3 | 1.000 | 0 |
| service_graph | minified_json_ids | 1,834 | 123 | 0 | 3/3 | 1.000 | 0 |
| service_graph | toon_ids | 1,094 | 123 | 0 | 3/3 | 1.000 | 0 |
| service_graph | toon_pointer | 1,263 | 43 | 0 | 3/3 | 1.000 | 0 |
| service_graph | slimagent | 1,174 | 43 | 0 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_objects | 11,058 | 442 | 0 | 3/3 | 1.000 | 0 |
| users_filter | pretty_json_ids | 11,061 | 147 | 0 | 3/3 | 1.000 | 0 |
| users_filter | minified_json_ids | 7,661 | 147 | 0 | 3/3 | 1.000 | 0 |
| users_filter | toon_ids | 6,401 | 147 | 0 | 3/3 | 1.000 | 0 |
| users_filter | toon_pointer | 3,317 | 11 | 0 | 3/3 | 1.000 | 0 |
| users_filter | slimagent | 3,187 | 11 | 0 | 3/3 | 1.000 | 0 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match |
| :--- | ---: | ---: | ---: | ---: |
| pretty_json_objects | 37,524 | 3,779 | 0 | 12/15 |
| pretty_json_ids | 37,543 | 971 | 0 | 12/15 |
| minified_json_ids | 24,907 | 798 | 0 | 12/15 |
| toon_ids | 23,806 | 1,106 | 0 | 12/15 |
| toon_pointer | 16,328 | 111 | 0 | 12/15 |
| slimagent | 14,205 | 108 | 0 | 12/15 |

SlimAgent vs `toon_pointer`: -12.9% input+output tokens, -12.9% including thinking tokens.

SlimAgent vs `toon_ids`: -42.5% input+output tokens, -42.5% including thinking tokens.

SlimAgent vs `minified_json_ids`: -44.3% input+output tokens, -44.3% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -62.8% input+output tokens, -62.8% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -65.3% input+output tokens, -65.3% including thinking tokens.
