# rustbot 出题脚本

离线出题脚本，分别生成本项目 `datasets/` 下 `rust-cicd`、`rust-docs`、`rust-tree`、`rust-metric` 的 dev 与 holdout 题集，包括工作区、`test.sh`、`solve.sh` 和错误解样本。产出的目录格式与 `skill-rsi dataset generate` 相同，题目结构见[出卷与判卷](../../../docs/product/03-出卷与判卷.md)。

`rust-cicd` 和 `rust-tree` 的题集已锁版，锁记录在本项目的 `deliverables/state/<skill>.json`；`rust-docs` 的题集未锁版。重新运行脚本会覆盖对应题集，已锁版的技能会因此哈希锁失配，所以这些脚本只用于追溯题目来源。

## 推荐做法

新技能按 `build_rust_metric_dataset.py` 的分工出题：

- 触发题：用 SkillEvaluator 的 `create-eval-dataset --full --prompt <指引>` 按能力面分轮生成，原始输出与指引存放在 `skilleval/<skill>/`；脚本读取这些输出，把负例映射到同级技能，并补充手写的相邻负例。
- 执行题：脚本确定性生成真实 Cargo 夹具；合理解实际运行技能脚本，判卷器检查产物、轨迹中的命令和源码哈希，而不是只匹配回复关键词。

`skill-rsi dataset generate` 产出的 LLM 草案只适合作为起点，判卷器须逐题改写并通过三探针后再锁版。

## 运行

`build_rust_metric_dataset.py` 需要读取只读上游中的技能模板与 schema，运行前设置 `SKILL_RSI_RUSTBOT_ROOT`。

```bash
# 在仓库根目录运行，输出到 workspaces/rustbot/datasets/rust-metric/
SKILL_RSI_RUSTBOT_ROOT=/path/to/rustbot python workspaces/rustbot/generators/build_rust_metric_dataset.py
```
