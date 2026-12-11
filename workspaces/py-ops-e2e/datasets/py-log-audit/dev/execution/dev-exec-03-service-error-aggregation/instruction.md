审计 logs/app.jsonl：统计 level 分布，并在 audit-report.json 中额外给出各 service 的 ERROR 次数（字段名 service_error_counts），同时按 request_id 聚合错误并取首条根因。保持只读。
