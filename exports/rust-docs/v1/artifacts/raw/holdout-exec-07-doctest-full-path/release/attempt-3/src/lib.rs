//! 键字符串解析工具。
//!
//! 本 crate 目前只提供 [`parse_key`]：将带 `key:` 前缀的字符串解析为
//! [`types::KeyId`]。`types::KeyId` 未在 crate 根部重新导出，使用时需通过
//! [`types`] 模块访问。

pub mod types {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct KeyId(pub u64);
}

/// 将形如 `key:<u64>` 的字符串解析为 [`types::KeyId`]。
///
/// 输入必须以 `key:` 开头，其后部分须为可解析的十进制 `u64`。该函数不会裁剪
/// 前后空白，`key:` 之后出现任何非数字字符都会导致解析失败。
///
/// # Errors
///
/// - 当输入不以 `key:` 开头时，返回 `"missing key: prefix"`。
/// - 当 `key:` 之后的部分不是合法的 `u64` 时，返回 `"invalid u64"`。
///
/// # Examples
///
/// ```
/// use holdout_key_parser::{parse_key, types::KeyId};
///
/// let key = parse_key("key:42").unwrap();
/// assert_eq!(key, KeyId(42));
///
/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
/// ```
pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
    let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
    let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
    Ok(types::KeyId(num))
}
