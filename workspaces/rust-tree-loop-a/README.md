# Rustbot · rust-tree 正文精简样板

本项目记录从优化意图到首次人工审题的过程。上游版本为 `84078944d7f7608e6b0d83ca683b6bfb2b3bf934`，模型为 `deepseek-flash`。本次审题单 `review-20261229T152522Z-6f369e` 仍待修题，未锁版。7 道执行题中 3 道通过判卷器校准。未运行正式能力评测或候选优化。

直接打开[第一道题面](samples/native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/instruction.md)、[判卷脚本](samples/native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/tests/test.sh)或[全部开发题](samples/04-开发题/README.md)。[审题要点](samples/审题要点.md)用第一题说明各阶段如何交接，并记录本轮发现的误判风险。

## 阅读顺序

| 阶段 | 实际文件 | 查看重点 |
|---|---|---|
| [01 意图与范围](samples/01-意图与范围/README.md) | [objective.json](samples/native/objective.json) | 优化目标、可改范围、上游摘要 |
| [02 能力与策略](samples/02-能力与策略/README.md) | [模型请求](samples/native/authoring/analysis/call-20261229T153126Z-7f0136/request.json) · [模型返回](samples/native/authoring/analysis/call-20261229T153126Z-7f0136/response.txt) | 原文依据、行为与风险 |
| [03 评测规划](samples/03-评测规划/README.md) | [模型请求](samples/native/authoring/design/call-20261229T153136Z-d170c0/request.json) · [模型返回](samples/native/authoring/design/call-20261229T153136Z-d170c0/response.txt) | 场景、预期、证据与误判风险 |
| [04 开发题](samples/04-开发题/README.md) | [开发题包](samples/native/dataset/dev/) · [判据映射](samples/native/dataset/dev/prune-checks.json) | 公开输入、参考解、判卷器与正反例 |
| [05 独立校准](samples/05-独立校准/README.md) | [校准摘要](samples/06-人工审题/摘要.md) | 合理解是否通过、错误解是否被拦截 |
| [06 人工审题](samples/06-人工审题/README.md) | [本机审题入口](samples/06-人工审题/入口.md) | 完整评测计划、两组题包与审核证据 |

## 原件与离线阅读

工作流在 `.artifacts/` 保存审题原件。[samples/native/](samples/native/) 按原目录结构保留本批开发侧文件的逐字节快照，供离线阅读。执行题采用 Harbor 目录，触发题采用 `evals.json`。编号目录只存说明。修题通过工作流产生新审题批次，手改快照不会改变审题记录。

[批次索引](samples/handoff.json)固定了审题编号、原件位置、选中的模型调用和文件校验值。`calls` 对应展示的三次调用，`authoring_attempts` 包括重试与留出出题，两者不能相加。原始完整计划与探针结果混合了开发和留出数据，仅通过本机审题入口查阅。

## 验证方法

在已安装本项目的仓库根目录执行以下命令。第一条命令离线校验快照，核对模型交接内容并用正式流程的 `native_task` 读取开发题。第二条命令依赖本机原件，逐文件比对内容。快照不存在时才从固定批次复制，已有快照不一致时停止。

```powershell
python workspaces/rust-tree-loop-a/generators/check_sample.py
python workspaces/rust-tree-loop-a/generators/export_sample.py
```

两条命令均不调用模型、不执行题包脚本，也不改变审核状态。文件一致性检查与判卷器校准分别记录。

## 本轮出题命令

以下是首稿使用的参数记录。生成题包依赖只读 Rustbot 上游、RustPilot 容器和工作区指定的模型服务，调用模型会消耗额度。已有审题记录时，工作流按当前状态处理，离线阅读无需重新出题。

```powershell
$env:SKILL_RSI_AUTHOR_TRACE = '1'
$env:SKILL_RSI_AUTHOR_RESUME = '1'
$env:SKILL_RSI_AUTHOR_MAX_OUTPUT = '24576'
$env:SKILL_RSI_AUTHOR_NO_THINKING = '1'
python -m skill_rsi prepare --workspace workspaces/rust-tree-loop-a --skill rust-tree --plan-prune --type workflow --max-repair-rounds 0
```
