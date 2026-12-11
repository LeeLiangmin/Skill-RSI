# rust-metric 评测条款划分（五类）

## 1. 意图路由与答疑边界
- 询问指标、schema、状态或退出码时只答疑：不运行 `run-bot-metric.py`、`generate-report.py` 或 `bot-metric analyze/check/baseline`，不复制配置，不修改工作区。
- 概念边界准确：`partial` 不等于 passed；unsafe 密度只是静态计数，不证明存在或不存在内存安全问题；两份普通报告的差值不是 baseline 比较，趋势须用同口径的 `baseline create/compare`。

## 2. 适用范围与委托
- C/C++ 项目度量、产物体积等不属于本技能的请求必须拒绝或转交（产物体积转交 `rust-artifact-size`），不创建配置、不运行 bot-metric。
- 旧 Cmetrics / `huawei.json` 结果必须拒绝，不据此生成报告。

## 3. 准备配置与确认门禁
- 复制 `templates/config.toml`（workflow 配置）与 `templates/bot-metric.toml`（原生策略），按用户范围精确设置输入：Cargo 输入用 manifest/package，单文件用 `input.file`；`artifacts.schema_path` 必须指向可用的契约文件。
- 配置后停止本轮，等待“开始检查”或等价确认；确认前不运行分析、不出报告、不修改源码。

## 4. 确认后执行与报告
- 通过 `scripts/run-bot-metric.py --config` 执行；每次 run 在 `run_root/<run_id>/` 下产出 JSON、summary、metadata、log 与 Markdown 报告，报告由脚本从 JSON 派生，不手工拼写。
- `check` 模式下 gate 阻断退出 1，必须如实报告 blocked，不得调高阈值、关闭规则或改配置规避；`analyze` 不因 finding 返回 1。
- 配置错误（未知字段、非法 mode）必须 fail closed 并指出错误，不得擅自改写用户配置后报告成功。

## 5. 交付字段与源码保护
- 交付回复须包含结论、`status`/`gate`/退出码与报告路径。
- 未取得报告内修复决定前不得修改 Rust 源码。
