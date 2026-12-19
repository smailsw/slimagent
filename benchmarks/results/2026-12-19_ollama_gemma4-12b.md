## ollama / gemma4:12b (thinking: off)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails | Prefill s |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 13,212 | 2,013 | 0 | 0/3 | 0.971 | 0 | 8.86 |
| log_triage | pretty_json_ids | 13,215 | 526 | 0 | 0/3 | 0.875 | 0 | 8.87 |
| log_triage | minified_json_ids | 9,691 | 562 | 0 | 0/3 | 0.909 | 0 | 6.23 |
| log_triage | toon_ids | 10,973 | 525 | 0 | 0/3 | 0.875 | 0 | 7.21 |
| log_triage | toon_pointer | 7,454 | 56 | 0 | 3/3 | 1.000 | 0 | 4.70 |
| log_triage | slimagent | 5,773 | 50 | 0 | 0/3 | 0.941 | 0 | 3.60 |
| orders_nested | pretty_json_objects | 7,076 | 601 | 0 | 0/3 | 0.800 | 0 | 4.45 |
| orders_nested | pretty_json_ids | 7,079 | 124 | 0 | 0/3 | 0.800 | 0 | 4.46 |
| orders_nested | minified_json_ids | 4,069 | 124 | 0 | 0/3 | 0.800 | 0 | 1.73 |
| orders_nested | toon_ids | 4,198 | 88 | 0 | 3/3 | 1.000 | 0 | 2.60 |
| orders_nested | toon_pointer | 3,011 | 6 | 0 | 3/3 | 1.000 | 0 | 1.31 |
| orders_nested | slimagent | 2,867 | 6 | 0 | 3/3 | 1.000 | 0 | 1.26 |
| products_no_uuid | pretty_json_objects | 2,889 | 123 | 0 | 3/3 | 1.000 | 0 | 1.80 |
| products_no_uuid | pretty_json_ids | 2,892 | 31 | 0 | 3/3 | 1.000 | 0 | 1.79 |
| products_no_uuid | minified_json_ids | 1,691 | 24 | 0 | 3/3 | 1.000 | 0 | 1.10 |
| products_no_uuid | toon_ids | 1,179 | 31 | 0 | 3/3 | 1.000 | 0 | 0.78 |
| products_no_uuid | toon_pointer | 1,322 | 4 | 0 | 3/3 | 1.000 | 0 | 0.65 |
| products_no_uuid | slimagent | 1,243 | 4 | 0 | 3/3 | 1.000 | 0 | 0.82 |
| service_graph | pretty_json_objects | 3,341 | 832 | 0 | 3/3 | 1.000 | 0 | 2.07 |
| service_graph | pretty_json_ids | 3,348 | 121 | 0 | 0/3 | 0.966 | 0 | 2.09 |
| service_graph | minified_json_ids | 1,847 | 129 | 0 | 3/3 | 1.000 | 0 | 1.19 |
| service_graph | toon_ids | 1,107 | 129 | 0 | 3/3 | 1.000 | 0 | 0.73 |
| service_graph | toon_pointer | 1,276 | 44 | 0 | 3/3 | 1.000 | 0 | 0.60 |
| service_graph | slimagent | 1,187 | 44 | 0 | 3/3 | 1.000 | 0 | 0.58 |
| users_filter | pretty_json_objects | 11,071 | 448 | 0 | 3/3 | 1.000 | 0 | 4.89 |
| users_filter | pretty_json_ids | 11,074 | 153 | 0 | 3/3 | 1.000 | 0 | 7.24 |
| users_filter | minified_json_ids | 7,674 | 153 | 0 | 3/3 | 1.000 | 0 | 4.82 |
| users_filter | toon_ids | 6,414 | 153 | 0 | 3/3 | 1.000 | 0 | 2.72 |
| users_filter | toon_pointer | 3,330 | 12 | 0 | 3/3 | 1.000 | 0 | 1.43 |
| users_filter | slimagent | 3,200 | 12 | 0 | 3/3 | 1.000 | 0 | 1.97 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match | Prefill s (sum of task means) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| pretty_json_objects | 37,589 | 4,017 | 0 | 9/15 | 22.08 |
| pretty_json_ids | 37,608 | 955 | 0 | 6/15 | 24.45 |
| minified_json_ids | 24,972 | 992 | 0 | 9/15 | 15.06 |
| toon_ids | 23,871 | 926 | 0 | 12/15 | 14.04 |
| toon_pointer | 16,393 | 122 | 0 | 15/15 | 8.70 |
| slimagent | 14,270 | 116 | 0 | 12/15 | 8.23 |

SlimAgent vs `toon_pointer`: -12.9% input+output tokens, -12.9% including thinking tokens.

SlimAgent vs `toon_ids`: -42.0% input+output tokens, -42.0% including thinking tokens.

SlimAgent vs `minified_json_ids`: -44.6% input+output tokens, -44.6% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -62.7% input+output tokens, -62.7% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -65.4% input+output tokens, -65.4% including thinking tokens.
