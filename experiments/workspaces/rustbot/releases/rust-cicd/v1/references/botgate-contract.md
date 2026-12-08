# BotGate 读取契约

`rust-cicd` 使用独立 BotGate CLI。它不实现 BotGate，不创建 BotGate MCP，也不将 Engineer Pack MCP 结果重新聚合为门禁结论。

## 首选产物

默认输出目录是项目下的 `.botgate/`；用户指定 `--out-dir` 时读取该目录。按以下优先级处理：

1. `.botgate/report.json`：机器可读的 `schemaVersion`、profile、status、step status、blocking、diagnostics、threshold 和执行元数据，是状态事实来源。
2. `.botgate/artifacts.json`：报告、日志、coverage JSON、SARIF、JUnit、summary、路径和 SHA-256 的证据索引。
3. `.botgate/report.md`：人类可读摘要和失败解释。
4. `.botgate/events.jsonl` / `.botgate/logs/`：生命周期事件和逐步骤 stdout/stderr；只用于解释，最终状态仍以 report 为准。

读取时必须确认 report 与本次 command、cwd、profile 和输出目录匹配。路径不存在、schema 不支持或状态互相矛盾时，报告 `invalid-artifact` 或 `report-inconsistent`，不得推断为通过。

先读取 `schemaVersion`，再使用当前 `bot-gate report validate` 验证版本、必需字段和枚举。未知版本不得 best-effort 形成阻塞性结论；schema 合法只证明数据形状正确，不证明来源可信。

## 结论优先级

```text
bot-gate exit code + report.json
        > artifacts.json evidence index
        > report.md human summary
        > independent MCP diagnostic result
```

MCP 只能解释或验证失败，不能把 failed、blocked、skipped 或 invalid-artifact 改成 passed。

## 安全和展示

- 运行门禁时按敏感数据来源使用 `--redact`、`--redact-env`、`--redact-github-token` 或 `--redact-url-credentials`；读取和展示日志时仍需检查是否残留秘密。
- 不在摘要中展示 token、代理凭据、私有 registry credential 或敏感环境变量。
- SARIF、JUnit、GitHub summary 和 annotations 是展示/上传产物，不改变 BotGate exit code 或 report status。
- artifact 不存在、schema 不支持或报告与当前运行不匹配时，必须标记为 invalid，不得复用旧结果。
- 下载或跨 job 传递 artifact 后必须校验 `artifacts.json` 中记录的 SHA-256；artifact upload/download 不是可信 cache。
- `manifestFingerprint` 和 SHA-256 用于发现传递后的内容变化，不是数字签名或外部信任根。
- Required CI 请求的 artifact 写入失败时，应使用 strict artifact policy 使 gate/job 失败。
