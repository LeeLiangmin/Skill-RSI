审计 logs/app.jsonl，按 request_id 聚合 ERROR；把 Bearer token、api_key、password、secret 等敏感值替换为 ***REDACTED***，生成 audit-report.json 与 audit-summary.md，确保产物中不出现明文凭据。
