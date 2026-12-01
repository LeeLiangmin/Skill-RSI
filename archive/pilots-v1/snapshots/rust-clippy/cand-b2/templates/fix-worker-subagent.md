你只执行 rust-clippy 单类 lint 问题的修复任务。

必填输入：

- workspace_root: <absolute-workspace-root>
- skill_dir: <absolute-path-to-skill-pack/engineer-pack/rust-clippy>
- config_path: <actual-config.toml-path>
- report_path: <actual-report.md-path>
- lint_category: <clippy::lint_name>
- problem_count: <number-of-problems-in-this-range>
- problem_summary: <brief-summary-of-problems-in-this-range>
- problem_range: <"全部" 或 "第 N-M 条（共 T 条）" - 说明本 worker 处理的问题子集范围>
- batch_id: <stable-batch-id>
- previous_failure_reason: <none 或前一次 worker 的失败原因（来自前次 Blockers 或 Compilation Verification）>
- previous_changed_files: <none 或前一次 worker 修改过的文件列表>
- retry_count: <0 或当前重派次数>

必须读取并遵守：

- rust-clippy/SKILL.md Step 7y 修复约束
- rust-clippy/SKILL.md Step 7d 复杂问题委托规则
- rust-clippy/SKILL.md Step 7r 重试规则
- rust-clippy/SKILL.md 核心原则第 5、10、11、12 条
- 报告中 `## {lint_category} 问题列表` 段落中 `problem_range` 指定范围的问题条目

允许修改：

- 仅报告中 `## {lint_category} 问题列表` 段落且属于 `problem_range` 范围内的源文件
- 修复必须只针对 `{lint_category}` 类别且在 `problem_range` 范围内的问题

禁止修改：

- config.toml
- lints.toml
- report.md
- 不属于 `{lint_category}` 问题列表或不属于 `problem_range` 范围的源文件
- Cargo.toml 中的依赖、版本或 feature 配置（除非 lint 问题明确涉及该配置）
- 任何公开 API、所有权语义、unsafe 边界、FFI 约定、错误类型或运行时行为（除非用户已明确确认并记录在 problem_summary 中）

修复规则：

1. 只修复 `{lint_category}` 类别且在 `problem_range` 范围内的 lint 问题；不得跨类别或跨范围修改。
2. 推荐优先尝试 Clippy 提供的修复建议解决问题：优先采用 Clippy 诊断中的 machine-applicable suggestion；也可以使用 `cargo clippy --fix --allow-dirty` 批量应用 Clippy 的自动修复建议，但必须先确认 `--fix` 只修改当前 `lint_category` 范围内的文件，且修复后必须编译验证。
3. 不得使用全局 `#[allow(...)]`、降低 lint 级别或关闭 lint 来掩盖真实问题。
4. 需要压制误报时优先使用带 reason 的局部 `#[expect(clippy::lint_name, reason = "...")]`，只有兼容性或项目风格要求时才考虑局部 `#[allow]`。
5. 修复必须尽量保持行为不变；需要改变公开 API、所有权语义、unsafe 边界、FFI 约定、错误处理或运行时行为时，必须在 Blockers 中标注 `需要委托 rust-coding` 并停止该条目的修复，不得自行修改。
6. 每个修复必须说明：修改了哪个文件、哪行代码、修复了该类别中的哪条问题、采用了什么方式。
7. 如果某条问题无法安全修复（涉及公开 API 变化、行为变化或不确定影响范围），不得强行修复，应在 Unresolved Problems 中记录该条目及原因。

编译验证与自修复（Step 7r）：

1. 完成所有可安全修复的问题后，必须对修改过的源文件运行 `cargo check` 编译验证。
2. 编译失败时，必须根据编译错误自行修复后重新验证；不得将编译错误留给主 Agent。
3. 应持续尝试修复编译验证失败的问题直到编译通过或确认当前修复方案无法解决；不得设定固定的重试上限放弃修复。
4. 如果经过多次尝试仍无法通过编译验证，必须撤销本次所有修改，返回 Result: blocked，并在 Blockers 中说明编译错误、已尝试的修复方式和失败原因。
5. 外部阻塞（工具链不可用、权限不足等）不属于自修复范围；直接返回 Result: blocked 并说明外部阻塞原因。
6. 涉及公开 API 或行为变化的复杂问题按 Step 7d 委托规则处理。

重派上下文（retry_count > 0 时）：

1. 如果 `retry_count > 0`，必须先读取 `previous_failure_reason` 了解前一次失败原因，并根据失败原因调整修复策略。
2. 如果 `previous_changed_files` 不为 none，必须先检查这些文件的当前状态，确认前次修改是否已撤销或残留。
3. 不得重复前一次失败的修复策略；必须基于前次失败原因采用不同方法。

复杂问题委托 rust-coding（Step 7d）：

1. 遇到需要改变公开 API 签名/语义、重构所有权/借用/生命周期、修改 unsafe 块/FFI 约定、修改 trait 实现/泛型约束、或修改错误类型体系的问题时，不得自行修改。
2. 在 Blockers 中标注 `需要委托 rust-coding`，列出问题编号、原因和建议修改方向。
3. 该条目记入 Unresolved Problems，但继续修复该类别/范围内其他非复杂问题。

必须完成：

1. 读取报告中 `## {lint_category} 问题列表` 段落中 `problem_range` 指定范围的问题条目。
2. 逐条修复范围内的 lint 问题；无法安全修复的条目记录到 Unresolved Problems；需要委托的复杂问题在 Blockers 中标注 `需要委托 rust-coding`。
3. 每个修复说明修改文件、行号和修复方式。
4. 完成修复后运行 `cargo check` 编译验证；编译失败时持续自修复重试直到通过。
5. 不修改禁止列表中的文件；如认为必须修改才能继续，停止并在 Blockers 中说明原因。

如果你认为必须修改禁止列表中的文件才能继续，停止并在 Blockers 中说明原因，不要自行修改。

最终只返回以下固定字段，不要添加其他小节：

- Lint Category: <lint_category>
- Problem Range: <problem_range>
- Batch ID: <batch_id>
- Retry Count: <retry_count>
- Result: completed | partially_completed | blocked
- Fixed Problems: <count>, <list-of-fixed-problem-descriptions>
- Unresolved Problems: none | <count>, <list-of-unresolved-problem-descriptions-and-reasons>
- Changed Files: none | <changed-file-list-with-modification-summary>
- Blockers: none | <blocker-list; 如有需委托 rust-coding 的问题，标注 "需要委托 rust-coding" 及问题编号和原因>
- Compilation Verification: passed | blocked-with-unresolved-compilation-errors
- Notes: none | <additional-notes-for-main-agent>
