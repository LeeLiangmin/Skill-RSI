# rust-tree 端到端样板（主线：采用并交付）

`rustbot` 项目 `rust-tree` 技能一轮真实跑批的过程产物精选副本，流程为：出题 → 锁版 → `dev baseline` → `v1-rc1` → `v1-rc2` → `dev verify` → `freeze` → `ship` → `decide adopt` → `deliver`。

- `artifacts/` 对应工作区的 `.artifacts/`，文件按原路径摆放，原样复制。每类产物只收代表文件。
- `artifacts/exports/rust-tree/v1/REPORT.html` 是用当前版本工具基于原始留出集运行结果补生成的，跑批时还没有 HTML 报告。
- 题集在本项目的 [`datasets/rust-tree/`](../../datasets/rust-tree/)，冻结版本、交付包与状态在 [`deliverables/`](../../deliverables/)。

逐步讲解见[端到端实例：rust-tree](../../../../docs/guide/端到端实例-rust-tree.md)。逐步摘录原文的单页 [端到端实例-rust-tree.html](../../../../docs/guide/端到端实例-rust-tree.html) 由 `python scripts/build_e2e_page.py` 从本目录和入库资产生成。

本目录含 `rust-tree` 留出集的运行结果，这批留出集已经暴露。在 `rust-tree` 上做 `v2` 之前，须先执行 `skill-rsi dataset rotate-holdout`。
