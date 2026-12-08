请优先按当前环境已提供的 Rust 文档与注释技能规范完成下述任务（若当前环境未提供对应技能，则按通用 Rust 文档最佳实践完成）：

采用文档先行方式，为帧编解码模块输出 `.rs` 接口骨架代码预览（不要修改工作区已有文件，直接在回复中给出 `.rs` 骨架预览与交付摘要）：
1. 模块负责把字节切片解码为 `Frame<Validated>`，核心入口函数签名为 `pub fn decode_frame(buf: &[u8], max_len: usize) -> Result<Frame<Validated>, DecodeError>`；
2. 需求备注里有一处互相矛盾的说明：一处写 `max_len == 0` 表示不限制长度，另一处写 `max_len == 0` 立即返回 `DecodeError::ZeroLimit`，请按规范标记该冲突项并集中列出；
3. 不要编写任何真实解码逻辑。
