# 组件一 · 优化目标管理

**组件一唯一的业务输出是 `objective.json`，即本次优化的初始目标。** 它回答五个基本问题中的“什么叫更好”，明确优化对象、可改范围、必须保留的要求和衡量改善的指标。当前支持单个 Skill 的正文精简（Prune）。

对 JSON Report，目标是在保留业务能力、必要命令和顺序约束的条件下，降低完整任务的 Token 消耗。跳过独立验证即使节省了 Token，也违反保护要求。具体如何发现这种退化，由[组件二](../评测规划/README.md)规划。

## 输入与处理

| 输入 | 来源 | 处理规则 |
|---|---|---|
| 目标 Skill 和原文 | 用户指定工作区与 Skill，程序读取对应的 `SKILL.md` | 校验文件，计算原文摘要，绑定本次版本 |
| 优化方向和修改范围 | 内置 `prune-body-v2` 策略 | 仅允许精简正文，保持元数据、脚本、引用文件和上游原文只读 |
| 附加要求 | 可选的 `--goal` 和可重复的 `--requirement` | 保留原话，先收录目标补充说明，再按顺序收录保护要求。拒绝空白项和重复项 |
| 最低降幅 | 可选的 `--min-saving-pct` | 取值为 0～100 的百分数。未指定时留空，不默认要求降幅达到 5% |

程序在本地合并和校验上述输入，调用模型 0 次。自然语言要求不能扩大编辑权限。组件一不逐段解释原文、不生成能力清单，也不裁决语义冲突。没有分析的细节不自动获得删除授权。

## 接口与契约格式

### 初始目标的完整输出

在仓库根目录执行以下命令。示例显式要求保留独立验证命令。

```powershell
skill-rsi analyze json-report --workspace workspaces/prune-live --requirement "保留独立验证命令" --summary
```

程序把以下内容写入批次目录的 `objective.json`。`--summary` 同时将其显示在终端。

```json
{
  "version": "prune-objective-v2",
  "skill": "json-report",
  "source_ref": "8ec03e402ec53cdabda5786462373781f0dcd13ecf08aaee64f9abd630096c88",
  "mode": "prune",
  "editable": [
    "SKILL.md#body"
  ],
  "goal": "保持业务能力、关键流程、节点、核心规则和工程纪律，降低完整任务 Token",
  "policy_ref": "prune-body-v2",
  "primary_metric": "task.total_tokens",
  "min_saving_pct": null,
  "user_requirements": [
    "保留独立验证命令"
  ]
}
```

### 字段定义

[初始目标 Schema](format/objective.schema.json)规定以下 10 个字段全部必填，拒绝额外字段。[默认样例](format/json-report/objective.json)展示未提供附加要求的情况。

| 字段 | 类型 | 含义与约束 |
|---|---|---|
| `version` | 字符串 | 交接格式版本，固定为 `prune-objective-v2` |
| `skill` | 字符串 | 工作区内的目标名称，必须与本次请求一致 |
| `source_ref` | 字符串 | 原文映射的 64 位十六进制摘要，由程序计算。接收方使用同一[快照算法](../../src/skill_rsi/core/semantic_model.py)复算 |
| `mode` | 字符串 | 当前固定为 `prune` |
| `editable` | 字符串数组 | 当前只允许 `SKILL.md#body` |
| `goal` | 字符串 | 策略规定的保护原则与优化方向，用户补充说明另存 |
| `policy_ref` | 字符串 | 目标策略版本，固定为 `prune-body-v2` |
| `primary_metric` | 字符串 | `task.total_tokens` 表示 Skill 引导完成一次任务的全部输入与输出 Token，不含优化过程消耗 |
| `min_saving_pct` | 数值或空值 | 用户指定的最低降幅。空值表示未指定数值门槛，不表示已取得收益 |
| `user_requirements` | 字符串数组 | 用户附加要求，无要求时为 `[]`。接收方按顺序建立 U1、U2 等引用 |

### 组件二接收条件

[工作流](../../src/skill_rsi/workflow/objective_analysis.py)在指定 `--plan` 时，将初始目标放入 `context.initial_objective`，另行提供同版本的原文、目标名称和可用策略目录。原文摘要用于校验版本，无法代替原文内容。

1. [规划器](../../src/skill_rsi/strategies/assessment_planner.py)核对目标版本、Skill、原文摘要、策略和修改权限。不一致时停止交接。
2. 规划器为用户要求分配编号。示例中的 U1 必须关联至少一个必要意图，不能降级为探索项。例如可检查写入后是否有独立验证命令及其执行结果。
3. 程序用完整目标的摘要生成计划中的 `objective_ref`。即使原文不变，新增 U1 也会改变目标摘要。未覆盖用户要求的计划不能通过校验。

## 文件归属与完成条件

| 文件 | 责任方 | 用途 |
|---|---|---|
| `objective.json` | 组件一 | 通过本地校验并写入后，组件一完成交付 |
| `sources.json`、`run.json` | 工作流 | 原文快照、版本和运行记录，用于追溯与离线核查 |
| `assessment-plan.json` | 组件二 | 指定 `--plan` 且规划校验通过后生成。规划失败时已写入的初始目标仍可用 |
| `optimization-contract.json` | 人工审核①后的正式工作流 | 绑定获批的目标、计划、题集、判据和校准记录。当前独立入口不生成此文件 |

使用以下命令离线检查已生成的目标。省略 `--summary` 可查看报告。

```powershell
# <目录> 为生成目标时打印的批次路径
skill-rsi analyze --from-run "<目录>" --summary
```

## 正式契约的生效边界

[契约实现](../../src/skill_rsi/core/optimization_contract.py)已提供审核回执校验和契约构造函数。正式锁版尚未接入。调用方须核验审核身份、人工决定和实际证据。必要意图未完成校准、仍有证据能力缺口或阻塞、版本不一致时，不能构造获批契约。

[正式契约 Schema](format/optimization-contract.schema.json)和[模拟审核样例](format/json-report/optimization-contract.json)用于接口验证。样例中的审核者和证据摘要均为模拟值。初始目标和评测计划不能代替人工批准，也不能证明优化已取得收益。独立终验后仍由人工审核②决定是否采用。
