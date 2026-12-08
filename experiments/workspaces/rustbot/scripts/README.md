# rustbot 出题脚本

一次性离线出题脚本，分别生成 `datasets/rust-cicd/`、`datasets/rust-docs/`、`datasets/rust-tree/` 的 dev 与 holdout 题集，包括工作区、`test.sh`、`solve.sh` 和错误解样本。它们产出的目录格式与 `skill-rsi dataset generate` 相同，题目结构说明见[出卷与判卷](../../../../docs/product/03-出卷与判卷.md)。

`rust-cicd` 和 `rust-tree` 的题集已锁版，锁记录在 `state/<skill>.json`；`rust-docs` 的题集尚未锁版。重新运行脚本会覆盖题集，对已锁版的技能会导致哈希锁失配，所以这些脚本主要用于追溯题目来源，不要在已锁版的技能上重跑。新技能请用 `skill-rsi dataset generate` 出题。
