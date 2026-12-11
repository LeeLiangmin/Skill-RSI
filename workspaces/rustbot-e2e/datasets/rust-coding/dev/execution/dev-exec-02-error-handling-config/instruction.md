把 `parse_port` 从直接 unwrap 改成返回 `Result<u16, PortError>`，定义 `PortError` 枚举并实现 Display/Error，补 `# Errors` 文档和测试；生产代码不得使用 unwrap。
