# rust-tree 端到端样板（主线：采用并交付）

`rustbot` 工作区 `rust-tree` 技能一轮真实跑批（出题 → 锁版 → `dev baseline` → `v1-rc1` → `v1-rc2` → `dev verify` → `freeze` → `ship` → `decide adopt` → `deliver`）的过程产物精选副本。`artifacts/` 对应工作区的 `.artifacts/`，文件按原路径摆放，原样复制；`exports/rust-tree/v1/REPORT.html` 是用当前版本工具基于原始留出集运行结果补生成的（跑批时尚无 HTML 报告）。题集、状态、定稿与交付补丁已在 `experiments/workspaces/rustbot/` 入库。

每个文件是哪一步产出的、字段含义与本例取值，见[端到端样板与产物说明](../../../docs/guide/端到端样板与产物说明.md)；逐步摘录原文的实例页见[端到端实例：rust-tree](../../../docs/guide/端到端实例-rust-tree.html)，由本目录 `build_page.py` 从真实文件生成（仓库根目录执行 `python experiments/samples/rust-tree-e2e/build_page.py`）；对照样板见 [`../rust-cicd-e2e/`](../rust-cicd-e2e/)。

本目录含 `rust-tree` 留出集运行结果，这批留出集已暴露；在 `rust-tree` 上做 `v2` 前须先执行 `skill-rsi dataset rotate-holdout`。
