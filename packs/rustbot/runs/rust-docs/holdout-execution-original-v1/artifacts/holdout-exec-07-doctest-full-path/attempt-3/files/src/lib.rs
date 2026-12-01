//! `key:` 前缀的键标识解析。
//!
//! 本 crate 提供 [`parse_key`]，将形如 `key:42` 的文本解析为 [`types::KeyId`]。
//! [`types::KeyId`] 定义在 [`types`] 模块中，未在 crate 根部重新导出，调用方需通过
//! `types` 模块引用该类型。

pub mod types {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct KeyId(pub u64);
}

/// 解析带 `key:` 前缀的键标识字符串。
///
/// 输入必须以 `key:` 开头，其后紧跟可被解析为 `u64` 的十进制数字；解析成功时
/// 返回包含该数值的 [`types::KeyId`]。
///
/// # Errors
///
/// - 输入缺少 `key:` 前缀时返回 `"missing key: prefix"`。
/// - 前缀之后的部分无法解析为 `u64` 时返回 `"invalid u64"`。
///
/// # Examples
///
/// ```
/// use holdout_key_parser::types::KeyId;
/// use holdout_key_parser::parse_key;
///
/// let id: KeyId = parse_key("key:42").unwrap();
/// assert_eq!(id.0, 42);
///
/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
/// ```
pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
    let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
    let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
    Ok(types::KeyId(num))
}
