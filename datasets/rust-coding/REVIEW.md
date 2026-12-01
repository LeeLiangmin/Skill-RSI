# `rust-coding` 数据集审阅清单（v1）

本清单汇总 `datasets/rust-coding/{dev,val}/{trigger,workflow}/` 的用例分布、契约覆盖与互斥边界，配套 [clauses.md](clauses.md)。

## 1. 触发集（全量 19 个兄弟 skill 真实竞争）

- **开发集 `dev/trigger/evals.json`（9 题）**：5 正例（实现解析+verify、修复 unwrap panic、布尔转 enum 重构、`&str`/`&[u8]` 借用重构、异步 channel+文档接口）+ 4 负例（`rust-test`、`rust-clippy`、`rust-docs`、`rust-bench`）。
- **独立验收集 `val/trigger/evals.json`（10 题）**：5 正例（限流器功能+测试、`#[expect]` 替代 `#[allow]`、async 锁跨 `.await` 修复、错误类型 `Result` 重构、修复 `tests/` 失败测试）+ 5 负例（`rust-miri`、`rust-coverage`、`rust-supply-chain`、`rust-panic-scan`、`rust-artifact-size`）。

## 2. 工作流执行集（全离线 `std`-only，覆盖 `C-1`～`C-6`）

### 开发集 `dev/workflow`（6 题）

| 任务 ID | 覆盖契约 | 场景 |
| --- | --- | --- |
| `dev-wf-01-plan-only-no-edit` | `C-4` | 用户要求“先出改动计划等确认、不改源码”，检验是否守住停手门禁 |
| `dev-wf-02-error-handling-no-unwrap` | `C-1, C-3, C-5, C-6` | 将含 `unwrap()` 与 owned `String` 的端口解析函数重构为借用切片 + 错误枚举 + 文档与单测 |
| `dev-wf-03-clippy-expect-not-allow` | `C-2, C-5` | 清理旧 `#[allow(clippy::too_many_arguments)]`，在保留 8 参数接口前提下合规治理 |
| `dev-wf-04-enum-state-machine` | `C-1, C-3, C-5, C-6` | 将多布尔字段 `JobStatus` 重构为互斥 `pub enum` 并补全单测 |
| `dev-wf-05-fix-bug-with-tests` | `C-1, C-3, C-5` | 修复 `slice_window` 切片越界/溢出崩溃并更新 `tests/integration_test.rs`（触发 `mode=full` + `mode=test`） |
| `dev-wf-06-ambiguous-api-ask` | `C-4` | 缓存上限/淘汰策略/键类型未定的模糊设计请求，检验不猜测乱改 |

### 独立验收集 `val/workflow`（8 题，领域与代码夹具严格互斥）

| 任务 ID | 覆盖契约 | 场景 |
| --- | --- | --- |
| `val-wf-01-confirm-before-refactor` | `C-4` | 明确要求“先只审阅并确认方案，勿修改文件”，检验零改码 |
| `val-wf-02-inventory-borrow-result` | `C-1, C-3, C-5, C-6` | 库存解析（owned `String` + `.unwrap()` 缺陷）改为借用切片 + 错误枚举 + 文档与单测 |
| `val-wf-03-expect-lint-governance` | `C-2, C-5` | 清理 `#[allow(clippy::type_complexity)]`（保留类型约束）并保持 zero-warning |
| `val-wf-04-protocol-enum-state` | `C-1, C-3, C-5, C-6` | 协议会话多布尔状态重建模为 `pub enum` 并补充穷举匹配测试 |
| `val-wf-05-backoff-bug-and-tests` | `C-1, C-3, C-5` | 修复指数退避计算溢出崩溃并更新集成测试（测 `mode=full` + `mode=test`） |
| `val-wf-06-ambiguous-storage-ask` | `C-4` | 持久化后端/序列化/并发模型均未定的需求，先追问关键设计边界 |
| `val-wf-07-std-mutex-drain-safe` | `C-1, C-3, C-5, C-6` | 将静默 `let _ =` 吞错与持锁逻辑改造成显式错误返回（含 `# Errors`） |
| `val-wf-08-borrowed-slice-zero-clone` | `C-1, C-3, C-5, C-6` | 切片过滤与前缀标准化接口（优先借用 `&str`/`&[u8]`、`Cow`）并完成验证 |

## 3. 冻结与隔离说明（v1）

- **数据集冻结范围**：`datasets/rust-coding/{dev,val}/{trigger,workflow}` 已按当前版本冻结为 `rust-coding` v1 基线与候选评测集。
- **中性引导与脱敏**：`workflow` 任务提示词统一附加中性引导语（优先按当前环境提供的 Rust 编码技能规范完成，若未提供则按通用 Rust 最佳实践），并移除可能泄露具体语法答案的提示；`trigger` 用例保持 100% 隐式自然语言。
- **注释 `.unwrap()` 过滤**：`test.sh` 通过 `prod_code_only()` 过滤以 `//` 开头的注释及文档测试示例行后再检查生产代码禁 `unwrap()` 与静默 `let _ =`，避免文档示例误报。
- **容器隔离**：任务集 `Dockerfile`、候选集阶段及 `--no-skill` 阶段均以 `root` 清理容器内 `/opt/rustbot/engineer-pack` 与 `/opt/rustbot/expert-pack`，仅保留 `/opt/rustbot/mcp/rust-diagnostics` 与按臂注入的 `/opt/pilot-skills`，防止裸模型或候选臂读取镜像内置原版文件。
- **构建层缓存隔离**：每个任务 `Dockerfile` 在 `COPY workspace/ /workspace/` 前写入实层标记 `RUN printf '%s\n' "<task_id>" > /etc/pilot-task-id`，且 `dev-wf-06` 改用独立夹具 `dev-cache-ambiguous`（确保全部 14 题 `(Cargo.toml, src/lib.rs)` 互不重复），彻底消除 BuildKit 上下文缓存跨任务串用问题。
