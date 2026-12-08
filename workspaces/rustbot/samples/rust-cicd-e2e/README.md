# rust-cicd 端到端样板（对照：留出集退回）

`rustbot` 项目 `rust-cicd` 技能一轮真实跑批的过程产物精选副本，流程为：出题 → 锁版 → `iterate` → `dev verify` → `freeze` → `ship` → `decide reject`。

- `artifacts/` 对应工作区的 `.artifacts/`，文件按原路径摆放，原样复制；留出集产物对比文件只节选了第 1 次试次。
- 题集在本项目的 [`datasets/rust-cicd/`](../../datasets/rust-cicd/)，冻结版本与状态在 [`deliverables/`](../../deliverables/)。

讲解见[端到端对照：rust-cicd](../../../../docs/guide/端到端对照-rust-cicd.md)。

本目录含 `rust-cicd` 留出集的运行结果，这批留出集已经暴露。下一轮改写 `rust-cicd` 之前，须先执行 `skill-rsi dataset rotate-holdout`。
