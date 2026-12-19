## ollama / qwen3.8:27b (thinking: off)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails | Prefill s |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 13,049 | 2,112 | 0 | 3/3 | 1.000 | 0 | 244.15 |
| log_triage | pretty_json_ids | 13,052 | 662 | 0 | 3/3 | 1.000 | 0 | 244.33 |
| log_triage | minified_json_ids | 9,528 | 662 | 0 | 3/3 | 1.000 | 0 | 186.76 |
| log_triage | toon_ids | 10,744 | 662 | 0 | 3/3 | 1.000 | 0 | 193.73 |
| log_triage | toon_pointer | 7,333 | 56 | 0 | 3/3 | 1.000 | 0 | 124.41 |
| log_triage | slimagent | 5,501 | 56 | 0 | 3/3 | 1.000 | 0 | 86.98 |
| orders_nested | pretty_json_objects | 6,961 | 466 | 0 | 3/3 | 1.000 | 0 | 108.00 |
| orders_nested | pretty_json_ids | 6,964 | 83 | 0 | 3/3 | 1.000 | 0 | 116.14 |
| orders_nested | minified_json_ids | 3,915 | 95 | 0 | 2/3 | 0.933 | 0 | 42.41 |
| orders_nested | toon_ids | 4,081 | 2 | 0 | 0/3 | 0.000 | 0 | 69.65 |
| orders_nested | toon_pointer | 2,937 | 6 | 0 | 3/3 | 1.000 | 0 | 36.26 |
| orders_nested | slimagent | 2,756 | 9 | 0 | 0/3 | 0.800 | 0 | 29.01 |
| products_no_uuid | pretty_json_objects | 2,837 | 116 | 0 | 3/3 | 1.000 | 0 | 43.16 |
| products_no_uuid | pretty_json_ids | 2,840 | 24 | 0 | 3/3 | 1.000 | 0 | 45.05 |
| products_no_uuid | minified_json_ids | 1,639 | 16 | 0 | 3/3 | 1.000 | 0 | 24.53 |
| products_no_uuid | toon_ids | 1,084 | 16 | 0 | 3/3 | 1.000 | 0 | 17.35 |
| products_no_uuid | toon_pointer | 1,277 | 4 | 0 | 3/3 | 1.000 | 0 | 12.69 |
| products_no_uuid | slimagent | 1,148 | 4 | 0 | 3/3 | 1.000 | 0 | 15.09 |
| service_graph | pretty_json_objects | 3,279 | 812 | 0 | 3/3 | 1.000 | 0 | 60.63 |
| service_graph | pretty_json_ids | 3,286 | 334 | 0 | 3/3 | 1.000 | 0 | 43.50 |
| service_graph | minified_json_ids | 1,785 | 124 | 0 | 3/3 | 1.000 | 0 | 22.49 |
| service_graph | toon_ids | 1,105 | 124 | 0 | 3/3 | 1.000 | 0 | 17.51 |
| service_graph | toon_pointer | 1,334 | 44 | 0 | 3/3 | 1.000 | 0 | 11.31 |
| service_graph | slimagent | 1,185 | 44 | 0 | 3/3 | 1.000 | 0 | 16.10 |
| users_filter | pretty_json_objects | 10,875 | 439 | 0 | 3/3 | 1.000 | 0 | 117.74 |
| users_filter | pretty_json_ids | 10,878 | 146 | 0 | 3/3 | 1.000 | 0 | 182.08 |
| users_filter | minified_json_ids | 7,478 | 146 | 0 | 3/3 | 1.000 | 0 | 139.50 |
| users_filter | toon_ids | 6,120 | 151 | 0 | 3/3 | 1.000 | 0 | 80.79 |
| users_filter | toon_pointer | 3,152 | 12 | 0 | 3/3 | 1.000 | 0 | 50.00 |
| users_filter | slimagent | 2,922 | 12 | 0 | 3/3 | 1.000 | 0 | 47.19 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match | Prefill s (sum of task means) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| pretty_json_objects | 37,001 | 3,945 | 0 | 15/15 | 573.69 |
| pretty_json_ids | 37,020 | 1,249 | 0 | 15/15 | 631.11 |
| minified_json_ids | 24,345 | 1,043 | 0 | 14/15 | 415.68 |
| toon_ids | 23,134 | 955 | 0 | 12/15 | 379.04 |
| toon_pointer | 16,033 | 122 | 0 | 15/15 | 234.67 |
| slimagent | 13,512 | 125 | 0 | 12/15 | 194.37 |

SlimAgent vs `toon_pointer`: -15.6% input+output tokens, -15.6% including thinking tokens.

SlimAgent vs `toon_ids`: -43.4% input+output tokens, -43.4% including thinking tokens.

SlimAgent vs `minified_json_ids`: -46.3% input+output tokens, -46.3% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -64.4% input+output tokens, -64.4% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -66.7% input+output tokens, -66.7% including thinking tokens.
