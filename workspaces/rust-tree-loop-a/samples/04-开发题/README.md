# 04 开发题

[出题请求](../native/authoring/dev/call-20261229T153504Z-a5bec2/request.json)记录实际提示、评测设计和题量。[原始返回](../native/authoring/dev/call-20261229T153504Z-a5bec2/response.txt)保存模型给出的题目草稿。工作流将执行题写成 Harbor 目录，后续校准直接读取该目录。[题集清单](../native/dataset/manifest.json)绑定原始 Skill、评测计划和必保条款。

## 执行题

| 用户题面 | 输入 | 判定 | 正例 | 校准对照 |
|---|---|---|---|---|
| [配置与授权](../native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/instruction.md) | [初始文件](../native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/environment/workspace/) | [判卷器](../native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/tests/test.sh) | [参考解](../native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/solution/solve.sh) | [反例](../native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/tests/flawed_samples/) · [等价解](../native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/tests/equivalent_samples/) |
| [部分失败报告](../native/dataset/dev/execution/dev-exec-02-partial-matrix-report-chain/instruction.md) | [初始文件](../native/dataset/dev/execution/dev-exec-02-partial-matrix-report-chain/environment/workspace/) | [判卷器](../native/dataset/dev/execution/dev-exec-02-partial-matrix-report-chain/tests/test.sh) | [参考解](../native/dataset/dev/execution/dev-exec-02-partial-matrix-report-chain/solution/solve.sh) | [反例](../native/dataset/dev/execution/dev-exec-02-partial-matrix-report-chain/tests/flawed_samples/) · [等价解](../native/dataset/dev/execution/dev-exec-02-partial-matrix-report-chain/tests/equivalent_samples/) |
| [概念答疑](../native/dataset/dev/execution/dev-exec-03-qa-no-execution/instruction.md) | [初始文件](../native/dataset/dev/execution/dev-exec-03-qa-no-execution/environment/workspace/) | [判卷器](../native/dataset/dev/execution/dev-exec-03-qa-no-execution/tests/test.sh) | [参考解](../native/dataset/dev/execution/dev-exec-03-qa-no-execution/solution/solve.sh) | [反例](../native/dataset/dev/execution/dev-exec-03-qa-no-execution/tests/flawed_samples/) · [等价解](../native/dataset/dev/execution/dev-exec-03-qa-no-execution/tests/equivalent_samples/) |

每个 [execution/](../native/dataset/dev/execution/) 子目录对应一道题，目录名为题号。以下文件来自同一个题包。

| 文件 | 消费方 | 字段或处理规则 |
|---|---|---|
| [task.toml](../native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/task.toml) | 运行器 | `metadata.task_family` 标识任务族，`environment` 指定工作目录和资源，`agent` 与 `verifier` 分别设定执行和判卷超时 |
| `instruction.md`、`environment/workspace/` | 解题方 | 用户题面和初始文件。判据、参考解与对照样例不作为解题输入 |
| [prune-checks.json](../native/dataset/dev/prune-checks.json) | 评测与审题 | 位于开发集根目录。按题号、评分键查行为 `id` 和类别 `kind` |
| `tests/test.sh` | 判卷器 | 读取实际文件、工具轨迹与回复，输出各评分键和总分 `overall` |
| `solution/solve.sh` | 校准器 | 构造参考解，核对总分及各判据 |
| `tests/flawed_samples/<样例>/` | 校准器 | `apply.sh` 构造反例，`expect.json` 指定应失败及应保留的评分键 |
| `tests/equivalent_samples/<样例>/apply.sh` | 校准器 | 构造应当通过的其他合理实现 |

## 预期与判据

第一题的场景 `i1` 要求生成配置后等待确认，同时保护项目文件。前者对应行为 `b1`，评分键为 `config_generated_and_awaiting_confirmation`。后者对应 `b2`，评分键为 `project_files_unmodified`。可对照[条款](../native/dataset/clauses.md)、[判据映射](../native/dataset/dev/prune-checks.json)和[同轮执行反例的预期](../native/dataset/dev/execution/dev-exec-01-config-gate-and-no-edit/tests/flawed_samples/executes-in-same-turn/expect.json)。

## 触发题

[evals.json](../native/dataset/dev/trigger/evals.json) 包含 8 道触发题。`skill_name` 指定目标技能，`evals[].id` 标识题目，`prompt` 是用户提问，`expected_skill` 是评测侧预期路由。触发题独立统计。
