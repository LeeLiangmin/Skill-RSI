# 计费单价说明

`configs/deepseek-prices.json` 遵循 SkillEvaluator `PriceBook` 格式（顶层键均为模型标识，仅包含 `input_per_mtok`、`cached_input_per_mtok` 和 `output_per_mtok` 三个数值字段），单位为 **USD / 100 万 tokens**。

## 来源与口径

- **核实日期**：2026-11-27
- **来源**：DeepSeek 官方 API 文档（`api-docs.deepseek.com`），对应模型 `deepseek-flash`（`DeepSeek-V4.1-Flash-1017`）。
- **已确认口径——统一采用峰值（Peak）单价，不区分峰谷时段**：
  - 未缓存输入（Cache Miss）：`$0.30 / 1M tokens`
  - 缓存命中输入（Cache Hit）：`$0.006 / 1M tokens`
  - 输出（Output）：`$1.20 / 1M tokens`
- 统一从 token 消耗出发并固定按峰值费率复算，避免峰谷时段差异干扰原版与候选之间的横向比较。

## 基于 P0 实测的单次与试点估算

按 P0 三步冒烟实测（`run-20261127-120726`：未缓存输入 `13,213`、缓存命中 `229,504`、输出 `2,569` tokens）：

- 单次完整三步工作流估算费用（峰值）：**`$0.0084`（约 0.06 元人民币）**。
- `rust-test` 整轮试点（开发集基线 + A/B 档快筛与门控 + 验收 8～10 题 × 3 次 × 2 组 + 触发集，合计约 180～250 次运行）模型直接费用预计在 **`$1.5～$2.5`（约 11～18 元人民币）** 量级，远低于 P0 已批的 50 元额度。
