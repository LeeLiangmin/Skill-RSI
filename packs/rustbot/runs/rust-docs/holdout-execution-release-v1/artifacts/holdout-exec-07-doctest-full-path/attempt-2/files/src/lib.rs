//! 解析带固定前缀的键字符串。
//!
//! 本 crate 提供 [`parse_key`]，把形如 `key:<u64>` 的文本解析为
//! [`types::KeyId`]。
//!
//! # 输入格式
//!
//! 输入必须严格以字面量 `key:` 开头，其后紧跟一个可被解析为 `u64` 的十进制数。
//! 前缀与数字之间不允许空白，也不接受除数字外的多余字符。

pub mod types {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct KeyId(pub u64);
}

/// 将形如 `key:<u64>` 的字符串解析为 [`types::KeyId`]。
///
/// 输入必须严格以 `key:` 开头，剩余部分须是合法的 `u64` 十进制表示；
/// 不允许额外字符、前导或尾随空白。
///
/// # Errors
///
/// - 当输入缺少 `key:` 前缀时，返回 `Err("missing key: prefix")`。
/// - 当前缀之后的内容无法解析为 `u64`（如为空、含非数字字符或超出 `u64` 范围）
///   时，返回 `Err("invalid u64")`。
///
/// # Examples
///
/// ```
/// use holdout_key_parser::parse_key;
/// use holdout_key_parser::types::KeyId;
///
/// let key = parse_key("key:42").unwrap();
/// assert_eq!(key, KeyId(42));
/// ```
///
/// 非法输入会返回对应的错误：
///
/// ```
/// use holdout_key_parser::parse_key;
///
/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
/// ```
pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
    let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
    let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
    Ok(types::KeyId(num))
}
