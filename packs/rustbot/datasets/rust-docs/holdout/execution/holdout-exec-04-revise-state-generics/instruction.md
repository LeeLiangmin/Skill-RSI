请优先按当前环境已提供的 Rust 文档与注释技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 文档最佳实践完成）：

修订 `src/lib.rs` 的中文模块导航与公开 API 文档注释（补齐 `# Errors`、`# Panics` 等必要条件章节，妥善处理 `Channel<Connected>` 等泛型写法以防 rustdoc HTML 警告；注意不要给简单 getter 机械堆砌废话注释，严禁改动函数签名、可见性、`pub use` 或实现逻辑），并运行文档检查验证零警告。
