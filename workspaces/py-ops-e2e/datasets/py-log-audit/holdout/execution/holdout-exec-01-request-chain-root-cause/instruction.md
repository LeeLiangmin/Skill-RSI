审计 logs/checkout.jsonl，重点把 request_id 为 req-77 的请求链错误聚合出来，根因必须取该链最早一条 ERROR 的 message，并生成 audit-report.json 与 audit-summary.md。
