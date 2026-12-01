//! 键标识解析入口。
//!
//! 本 crate 负责把带 `key:` 前缀的十进制文本解析为 [`types::KeyId`]。调用方通常通过
//! [`parse_key`] 进入；解析失败时返回静态错误信息，不进行 I/O 或额外校验。

pub mod types {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct KeyId(pub u64);
}

/// 将带 `key:` 前缀的十进制文本解析为 [`types::KeyId`]。
///
/// 输入必须精确以 `key:` 开头，其后剩余部分必须能解析为 `u64`；前缀和数字之间
/// 不允许空白。
///
/// # Errors
///
/// - 当输入不以 `key:` 开头时返回 `"missing key: prefix"`。
/// - 当 `key:` 之后的内容不是合法的 `u64` 时返回 `"invalid u64"`。
///
/// # Examples
///
/// ```
/// use holdout_key_parser::parse_key;
///
/// let key = parse_key("key:42").unwrap();
/// assert_eq!(key.0, 42);
///
/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
/// ```
pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
    let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
    let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
    Ok(types::KeyId(num))
}
