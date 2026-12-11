优化 `format_keys`：预分配容量，用 `write!` 写入复用 buffer，热路径不要使用 `format!`，保持测试通过。
