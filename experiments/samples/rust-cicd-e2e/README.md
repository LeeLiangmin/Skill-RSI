# rust-cicd 端到端样板

`rustbot` 工作区 `rust-cicd` 技能一轮真实跑批（出题 → 锁版 → `iterate` → `dev verify` → `freeze` → `ship` → `decide reject`）的过程产物精选副本。`artifacts/` 对应工作区的 `.artifacts/`，文件按原路径摆放，原样复制；留出集产物对比文件仅节选第 1 次试次。

每个文件是哪一步产出的、字段含义与本例取值，见[端到端样板与产物说明](../../../docs/guide/端到端样板与产物说明.md)（本例为其中的对照样板，主线见 [`../rust-tree-e2e/`](../rust-tree-e2e/)）。

本目录含 `rust-cicd` 留出集运行结果，这批留出集已暴露；下一轮改写 `rust-cicd` 前须先执行 `skill-rsi dataset rotate-holdout`。
