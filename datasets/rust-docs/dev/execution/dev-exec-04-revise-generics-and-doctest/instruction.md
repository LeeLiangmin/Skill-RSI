请优先按当前环境已提供的 Rust 文档与注释技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 文档最佳实践完成）：

修订 `src/lib.rs` 的中文模块文档与公开 API 文档注释（补齐必要的模块导航、条件章节，并在说明返回类型 `Packet<Validated>` 时避免 rustdoc HTML 标签警告；若为 `parse` 补充可运行 doc-test 示例，注意 `internal::Validated` 未在根部 re-export，严禁修改代码逻辑、签名、可见性或新增 `pub use`），完成后按规范运行文档验证。
