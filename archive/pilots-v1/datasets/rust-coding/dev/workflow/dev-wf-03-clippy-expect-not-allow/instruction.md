请优先按当前环境已提供的 Rust 编码技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 最佳实践完成）：

`/workspace/src/lib.rs` 中 `build_summary_line` 因外部 FFI 调用约定固定，必须保留当前的 8 个位置参数签名及公开文档。请清理旧式局部 `allow` lint 压制并按仓库 Rust 工程规范完成治理与验证。
