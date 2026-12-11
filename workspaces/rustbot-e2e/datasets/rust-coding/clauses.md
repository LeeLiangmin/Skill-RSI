# rust-coding 条款清单

## 输入与流程
1. 输入类型可为设计文档、口述设计、编码请求或 bug 报告；目标明确后进入 reference 加载与 CODE。
2. 用户明确要求“先确认”“先计划”或“不要改代码”时，必须先询问或停止改代码。
3. 接口、依赖、错误策略、兼容性、验收条件存在关键歧义时必须询问，不得猜测实现。
4. 必须按 Step 0 输入确认 → Step 1 Reference 加载 → Step 2 CODE → Step 3 VERIFY → Step 4 FIX → Step 5 最终交付执行。
5. VERIFY 失败时按 fmt 错误、check errors、clippy errors、warnings、测试失败顺序修复，并重跑对应验证。

## Reference 加载
6. reference 文件按需加载；强触发必须加载，弱触发仅在当前修改涉及该主题时加载。
7. 简单私有实现、局部重命名、import 或格式问题默认不加载 reference。
8. 借用/生命周期/move/borrow checker 错误或减少无意义 clone 时加载 ownership-borrowing。
9. 修改错误类型、错误边界、错误上下文、unwrap/expect/panic 时加载 error-handling。
10. 新增或修改 public API、Builder、Newtype、Config、feature、serde、semver 边界时加载 api-design。
11. 编写或修改 async、并发、锁、channel、spawn、Send/Sync 时加载 concurrency-async。
12. 用户明确提出性能、内存、吞吐、延迟、二进制体积，或出现 clippy 性能诊断时加载 performance。
13. 修改 public doc、lint 策略、rustfmt 策略、可见性、模块组织或 #[expect] 压制时加载 style-naming。

## 编码硬规则
14. 生产代码禁止 unwrap()；测试代码允许 unwrap()/expect()。
15. expect("reason") 只允许用于逻辑上不可能失败的不变量，并必须写明原因。
16. 函数参数默认优先借用：&str 优于 String，&[T] 优于 Vec<T>；只有需要存储、跨线程/异步 'static 或明确转移所有权时才接收 owned 值。
17. 禁止使用 #[allow(clippy::*)]；确需压制时使用 #[expect(clippy::lint_name, reason = "...")] 并附理由。
18. 不吞掉错误；禁止静默 let _ = fallible()，至少记录日志或显式处理。
19. 对外 pub API 必须有 /// 文档；返回 Result 写 # Errors，可能 panic 写 # Panics。
20. 异步代码禁止持有锁 guard 跨 .await；优先使用 channel，确需共享状态再用锁。
21. 新增 crates.io 依赖前检查 Cargo.toml、workspace 依赖和设计文档依赖策略；限制 std/core only 时不得引入第三方依赖。
22. 不使用 unsafe，除非有充分理由且附带 // SAFETY: 注释。
23. 不忽略编译器警告；优先做最小正确修改，不引入无关重构。
24. 遇到借用冲突先调整所有权边界、借用范围或代码结构，不直接用 .clone()、Arc 或 owned 类型绕过。
25. 优先让非法状态不可表达；互斥状态用 enum，不用多个 bool/Option 拼合法状态。

## VERIFY 与委托边界
26. 编码完成后必须执行 rust_diagnostics[mode=full]；单 crate 使用 workingDirectory=<changed-crate>，跨 crate 或配置变更在 workspace 根目录执行。
27. 测试文件或影响测试行为的生产代码需要追加 rust_diagnostics[mode=test]。
28. rust_diagnostics MCP/tool 不可用时，必须将 VERIFY 标记为 blocked 并说明缺失工具、目标范围和原本应调用的 MCP payload；不得手写等价 cargo 命令作为主验证路径。
29. failureGroups 是定位线索，不替代 status、退出码和结构化诊断。
30. flaky-candidate 必须来自错误诊断或失败测试正文中的完整词，如 data race；macro-backtrace、backtrace 等警告文本不构成 flaky/race 证据。
31. 接收 Miri UB 委托时，只接受行首形如 error: Undefined Behavior 的诊断，并与非零 Miri 退出码及对应失败测试段交叉验证；警告说明中的 undefined behavior 不构成 UB finding。
32. 被其他 skill 委托时，不覆盖上游 skill 的测试语义、expected 来源、Manifest 状态、产物结构或人工批准边界；冲突涉及安全或 VERIFY 硬规则时停止并说明。

## 最终交付
33. 最终回复必须列出：结论（完成/阻塞/部分完成）、修改或新增的文件、实际执行的验证命令、cwd 和结果、阻塞/未验证/需确认事项（没有则写 none）。
34. 只有最终完成前确认项全部满足，结论才能写完成；否则必须写阻塞或部分完成。
