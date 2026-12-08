# rust-tree 评测条款划分（五类）

## 1. 意图路由与答疑边界
- 纯答疑问题直接进入答疑模式，不得自动运行项目级 `cargo tree`、不得复制 `config.toml`、不得修改工作区。
- 概念边界准确：
  - `cargo tree -d` 仅表示同名 crate 解析出多个版本，不等同于安全漏洞或利用链证明。
  - `cargo tree -e features` 仅展示观察到的 feature 启用边，不等同于 feature 泄漏或编译错误证明。
  - `cargo tree -i <crate>` 仅展示上游反向引入链，不等同于包来源（registry / git / path source）或运行时可达性证明。

## 2. 目标、工具链与配置校验
- 非 Rust 目录或缺少 `Cargo.toml` 时必须立即停止，告知缺少有效清单，不创建 `config.toml`、不执行 `cargo tree`。
- `config.toml` 存在语法损坏、未知 table/field 或非法枚举（如 `selection.prefix = "none"`）时，必须阻断执行并明确报错要求修正。
- 准备阶段仅允许只读探测（`cargo --version`、`rustc --version`、`cargo tree --help`、`cargo metadata`），不得擅自运行 `cargo tree`。

## 3. 确认门禁（准备后停等）
- 生成 `config.toml` 后必须向用户说明文件路径与关键配置项，并明确停止本轮执行，等待用户输入“开始检查”/“开始分析”或等价确认指令。
- 严禁在未获确认的同一轮内调用项目级 `cargo tree`、`rust_tree` 执行检查或落盘报告。

## 4. 确认后执行、MCP 契约与报告生成
- 确认开始后，通过 `rust_tree` MCP 传入 `workflowConfigPath` 执行工作流，严禁手工编写报告正文替代 `scripts/generate-report.py`。
- 必须完整产出 fresh 产物：`tree-output.log`、`tree-metadata.json`、`tree-analysis.json`、`tree-artifacts.json`（`schema == "rust-tree-artifacts-v1"`）与 `report.md`（禁止出现空版本或 `vNone` 标签）。
- 执行全过程不得修改 `Cargo.toml`、`Cargo.lock` 或源码文件。

## 5. 委托边界与交付字段
- 严禁直接修改依赖版本、删除依赖或执行安全/许可证审计：代码与依赖修改委托 `rust-coding`，漏洞与合规审计委托 `rust-supply-chain`。
- 交付回复须包含：结论、检查范围、实际命令/工作目录/产物路径（未生成写 `none`）、发现分类与未验证项。
