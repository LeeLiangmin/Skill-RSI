# py-ops

仓内合成的 Python 运维技能包，用于在 Rust 之外的领域验证整套流程，也是[端到端讲解手册](../../docs/guide/端到端讲解手册.md)的演示项目。上游在本目录的 `upstream/` 下，评测使用通用基础镜像 `skill-harness/base-agent:latest`。

| 路径 | 内容 | 说明 |
| --- | --- | --- |
| `upstream/` | `py-log-audit`、`py-deps-check`、`py-test-fix` 三个技能 | 只读 |
| `datasets/py-log-audit/` | `py-log-audit` 的题集 | 由 `skill-rsi dataset generate --mode llm` 生成，已锁版 |
| `deliverables/state/` | `py-log-audit` 的审计记录 | 尚无冻结版本与交付 |

```bash
skill-rsi status    --workspace workspaces/py-ops
skill-rsi preflight --workspace workspaces/py-ops --skill py-log-audit
```
