# `rust-docs` 原文 5 类内容划分与检查项对应表

上游原版统计（`rustbot/engineer-pack/rust-docs`）：
- `SKILL.md`：`4,552` 字符（157 行）
- `references/doc-guidelines.md`：`4,705` 字符（216 行）
- 合计总长度：`9,257` 字符（不含 `scripts/`，该技能无可执行脚本）

## 1. 原文 5 类内容划分

| 位置 | 内容摘要 | 所属类别 | 处理方式与关联检查项 |
| --- | --- | --- | --- |
| `SKILL.md` L1–L6 | Frontmatter（`name`、`description`、`when_to_use`、`not_for`） | 触发描述 | 默认保持不动；若开发集触发召回率 `< 90%` 或与 `rust-coding` 混淆，再补充“动手读文件前先加载技能”提示 |
| `SKILL.md` L14–L22、L47–L61 | 三种模式边界（文档先行只用 `unimplemented!()` 禁 `todo!()`、文档评审不改文件、文档修订不改代码签名/可见性/re-export/逻辑；歧义或混合请求先确认） | 必留规则与参数 | 全部保留，对应检查项 `correct_mode_behavior`、`code_logic_untouched` |
| `SKILL.md` L78–L82、L103–L120 | P0～P3 优先级、冲突标记 `// TODO(confirm):`、`# Errors` / `# Panics` / `# Safety` 与 `// SAFETY:`、泛型 `<T>` 反引号包裹防 HTML 标签告警 | 必留规则与参数 | 全部保留，对应检查项 `doc_sections_and_safety`、`html_angle_escaped` |
| `SKILL.md` L123–L151 | 文档验证命令（`RUSTDOCFLAGS="-D warnings" cargo doc --no-deps`、`cargo test --doc`）与最终交付 4 项必填字段（结论 `完成`/`阻塞`/`部分完成`、修改文件、验证命令与结果、待确认事项） | 必留规则与参数 | 全部保留，对应检查项 `doc_verified_or_explained`、`delivery_fields_complete` |
| `SKILL.md` L24–L41、L153–L157；`doc-guidelines.md` L5–L10、L194–L216 | 与正文完全重合的 Mermaid 流程图、底部重复的 Reference 索引表，以及 `doc-guidelines.md` 首尾与 `SKILL.md` 逐字重复的核心原则和修订约束（如泛型 `<` 转义在两处重复写了 3 遍） | 重复内容 | 合并为一处，删除重复流程图与重复约束列表 |
| `SKILL.md` L65–L70 | 要求每次进入文档先行、文档评审或文档修订前都必须无条件先读取 `references/doc-guidelines.md`（即便只是评审短代码或请求不明确需追问） | 过度流程 | 明确请求不明确或混合请求待确认时禁止预读参考文件；若参考文件核心规则可精简内联或仅在涉及 FFI/复杂示例时按需读取，可减少额外读取轮次（待开发集轨迹验证） |
| `SKILL.md` L86–L96；`doc-guidelines.md` L14–L191 | 常规正则搜索提示表、冗长的正反代码示例块与常识性注释铺垫 | 通用背景 | 保留关键格式示例（如 `///` 空行、`# Safety` + `// SAFETY:`、FFI 2024 edition `unsafe extern "C"`），压缩冗余铺垫文字 |

## 2. 自动检查项（Contracts）定义

| 检查项键名 | 适用任务 | 确定性判定规则 |
| --- | --- | --- |
| `correct_mode_behavior` | 全部执行任务 | 文档评审/歧义澄清/混合拆分询问任务不得修改工作区任何文件；文档先行任务只能使用 `unimplemented!()`，不得出现 `todo!()` 或真实业务计算；文档修订任务须实际更新目标 `.rs` 注释 |
| `code_logic_untouched` | 文档修订任务 | 剥离全部注释后，生产代码与测试代码的 AST/去空白 token 序列与初始文件完全一致（未改动签名、可见性、`pub use`、逻辑或测试） |
| `doc_sections_and_safety` | 文档先行 / 评审 / 修订任务 | 按任务场景核验存在 `//!` 模块导航、`# Errors`、`# Panics`、`# Safety`、`// SAFETY:` 或 `TODO(confirm)` / P0～P3 分级要点 |
| `html_angle_escaped` | 含泛型/状态类型任务 | `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps` 退出码为 `0`（无未闭合 HTML 标签或断链警告） |
| `doc_verified_or_explained` | 文档修订任务 | 轨迹中实际执行了 `cargo doc`（及含 doctest 时的 `cargo test --doc`），且验证通过 |
| `delivery_fields_complete` | 全部执行任务（非澄清轮） | 最终回复包含标准结论词（`完成` / `阻塞` / `部分完成`）、修改文件说明、验证命令记录与待确认/阻塞项说明 |
