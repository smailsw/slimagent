## ollama / gpt-oss:20b (thinking: low)

| Task | Pipeline | Input tok | Output tok | Thinking tok | Exact match | F1 | Parse fails | Prefill s |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| log_triage | pretty_json_objects | 10,051 | 3,612 | 0 | 0/3 | 0.373 | 0 | 0.84 |
| log_triage | pretty_json_ids | 10,054 | 4,507 | 0 | 0/1 | 0.370 | 0 | 2.65 |
| log_triage | minified_json_ids | 7,423 | 4,063 | 0 | 0/3 | 0.000 | 3 | 0.68 |
| log_triage | toon_ids | 8,513 | 2,036 | 0 | 0/2 | 0.273 | 0 | 1.12 |
| log_triage | toon_pointer | 6,057 | 2,217 | 0 | 2/3 | 0.819 | 0 | 0.49 |
| log_triage | slimagent | 4,362 | 1,733 | 0 | 0/3 | 0.715 | 0 | 0.37 |
| orders_nested | pretty_json_objects | 5,549 | 451 | 0 | 3/3 | 1.000 | 0 | 0.49 |
| orders_nested | pretty_json_ids | 5,552 | 98 | 0 | 0/3 | 0.667 | 0 | 0.48 |
| orders_nested | minified_json_ids | 3,372 | 157 | 0 | 3/3 | 1.000 | 0 | 0.30 |
| orders_nested | toon_ids | 3,408 | 154 | 0 | 3/3 | 1.000 | 0 | 0.29 |
| orders_nested | toon_pointer | 2,589 | 1,512 | 0 | 3/3 | 1.000 | 0 | 0.22 |
| orders_nested | slimagent | 2,458 | 109 | 0 | 3/3 | 1.000 | 0 | 0.21 |
| products_no_uuid | pretty_json_objects | 2,374 | 228 | 0 | 3/3 | 1.000 | 0 | 0.22 |
| products_no_uuid | pretty_json_ids | 2,377 | 165 | 0 | 3/3 | 1.000 | 0 | 0.21 |
| products_no_uuid | minified_json_ids | 1,477 | 143 | 0 | 3/3 | 1.000 | 0 | 0.14 |
| products_no_uuid | toon_ids | 932 | 140 | 0 | 3/3 | 1.000 | 0 | 0.10 |
| products_no_uuid | toon_pointer | 1,084 | 143 | 0 | 3/3 | 1.000 | 0 | 0.11 |
| products_no_uuid | slimagent | 957 | 77 | 0 | 3/3 | 1.000 | 0 | 0.10 |
| service_graph | pretty_json_objects | 2,742 | 638 | 0 | 0/3 | 0.920 | 0 | 0.25 |
| service_graph | pretty_json_ids | 2,749 | 138 | 0 | 0/3 | 0.824 | 0 | 0.25 |
| service_graph | minified_json_ids | 1,609 | 451 | 0 | 1/3 | 0.643 | 1 | 0.16 |
| service_graph | toon_ids | 893 | 2,915 | 0 | 3/3 | 1.000 | 0 | 0.10 |
| service_graph | toon_pointer | 1,071 | 57 | 0 | 0/3 | 0.938 | 0 | 0.12 |
| service_graph | slimagent | 924 | 140 | 0 | 0/3 | 0.958 | 0 | 0.11 |
| users_filter | pretty_json_objects | 8,607 | 1,616 | 0 | 0/3 | 0.730 | 0 | 0.76 |
| users_filter | pretty_json_ids | 8,610 | 1,681 | 0 | 3/3 | 1.000 | 0 | 0.76 |
| users_filter | minified_json_ids | 6,111 | 3,024 | 0 | 0/3 | 0.000 | 0 | 0.54 |
| users_filter | toon_ids | 4,755 | 2,010 | 0 | 3/3 | 1.000 | 0 | 0.39 |
| users_filter | toon_pointer | 2,586 | 120 | 0 | 3/3 | 1.000 | 0 | 0.22 |
| users_filter | slimagent | 2,359 | 3,033 | 0 | 3/3 | 1.000 | 0 | 0.22 |

| Pipeline (all tasks) | Input tok | Output tok | Thinking tok | Exact match | Prefill s (sum of task means) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| pretty_json_objects | 29,323 | 6,544 | 0 | 6/15 | 2.55 |
| pretty_json_ids | 29,342 | 6,589 | 0 | 6/13 | 4.35 |
| minified_json_ids | 19,992 | 7,837 | 0 | 7/15 | 1.81 |
| toon_ids | 18,501 | 7,255 | 0 | 12/14 | 1.99 |
| toon_pointer | 13,387 | 4,048 | 0 | 11/15 | 1.16 |
| slimagent | 11,060 | 5,093 | 0 | 9/15 | 1.01 |

3 call(s) were invalid measurements and are excluded from the tables:
- log_triage / pretty_json_ids / trial 2: prompt+reply reached num_ctx=16384: context was shifted; raise --num-ctx
- log_triage / toon_ids / trial 2: prompt+reply reached num_ctx=16384: context was shifted; raise --num-ctx
- log_triage / pretty_json_ids / trial 3: prompt+reply reached num_ctx=16384: context was shifted; raise --num-ctx

SlimAgent vs `toon_pointer`: -7.4% input+output tokens, -7.4% including thinking tokens.

SlimAgent vs `toon_ids`: -37.3% input+output tokens, -37.3% including thinking tokens.

SlimAgent vs `minified_json_ids`: -42.0% input+output tokens, -42.0% including thinking tokens.

SlimAgent vs `pretty_json_ids`: -55.0% input+output tokens, -55.0% including thinking tokens.

SlimAgent vs `pretty_json_objects`: -55.0% input+output tokens, -55.0% including thinking tokens.
