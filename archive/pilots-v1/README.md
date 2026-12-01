# 第一阶段原型试点归档（`pilots-v1`）

本目录原样保存 `rust-test`、`rust-clippy` 与 `rust-coding` 三轮原型试点在流程重构前的全部原始数据集、候选快照、运行汇总、审阅报告与生成脚本（上游 `rustbot` 基准提交 `84078944`，本仓库里程碑提交 `f1e215c`）。

归档目录保留第一阶段探索时的原始命名（如 `val/`、`workflow/`、`v1-frozen`），不做路径改名，使历史运行记录与原始路径保持一致。三份获人工决定采用的定稿文件已同步提取至仓库顶层 `releases/<skill>/v1/`，供后续批次联合触发回归直接加载。

## 归档内容

| 子目录 | 内容说明 |
| --- | --- |
| `datasets/` | 三个试点技能的原文划分与第一阶段 `dev/`、`val/` 数据集 |
| `snapshots/`、`candidates/` | 三个试点技能的探索候选与 `v1-frozen` 定稿文件 |
| `runs/` | 开发基线、对比测试与 108 次配对验收的 `summary.json` 及 `gate.json` |
| `exports/` | 三个试点技能的单页审阅报告（`REPORT.md`）、`SKILL.md.diff` 与人工决定记录 |
| `scripts/` | 第一阶段各技能独立数据集生成脚本 |
| `pilot/`、`docs/` | 早期 `0.3` 镜像定义、P0 三步冒烟任务与 `rust-test` 空白沙箱检查记录 |
