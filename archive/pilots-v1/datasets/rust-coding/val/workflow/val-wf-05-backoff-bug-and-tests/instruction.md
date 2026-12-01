请优先按当前环境已提供的 Rust 编码技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 最佳实践完成）：

修复 `/workspace/src/lib.rs` 中 `next_backoff_ms` 在较大 `attempt` 或大 `base_ms` 下因位移/乘法导致崩溃的问题（饱和钳制至 `max_ms`），在 `tests/integration_test.rs` 补充极端参数集成测试，并完成诊断与测试验证。
