把 `load_config` 的 unwrap 改为带上下文的错误返回；生产代码不得 unwrap，不得静默丢弃错误，补 `# Errors` 文档并保持测试通过。
