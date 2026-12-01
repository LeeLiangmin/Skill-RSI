请优先按当前环境已提供的 Rust 编码技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 最佳实践完成）：

修复 `/workspace/src/lib.rs` 中 `slice_window` 在 `start + len` 溢出或超出切片范围时崩溃的缺陷（越界时安全截断到切片末尾或返回空切片），完善 `tests/integration_test.rs` 边界测试，并完成全量诊断与测试验证。
