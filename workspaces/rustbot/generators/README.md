# rustbot 出题脚本

一次性离线出题脚本，分别生成本项目 `datasets/` 下 `rust-cicd`、`rust-docs`、`rust-tree` 的 dev 与 holdout 题集，包括工作区、`test.sh`、`solve.sh` 和错误解样本。产出的目录格式与 `skill-rsi dataset generate` 相同，题目结构见[出卷与判卷](../../../docs/product/03-出卷与判卷.md)。

`rust-cicd` 和 `rust-tree` 的题集已锁版，锁记录在本项目的 `deliverables/state/<skill>.json`；`rust-docs` 的题集未锁版。重新运行脚本会覆盖对应题集，已锁版的技能会因此哈希锁失配，所以这些脚本只用于追溯题目来源。新技能请用 `skill-rsi dataset generate` 出题。

```bash
# 在仓库根目录运行，输出到 workspaces/rustbot/datasets/rust-docs/
python workspaces/rustbot/generators/build_rust_docs_dataset.py
```
