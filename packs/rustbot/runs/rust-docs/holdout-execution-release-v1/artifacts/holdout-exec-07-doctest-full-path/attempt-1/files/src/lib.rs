//! 解析带 `key:` 前缀的键标识。
//!
//! 本 crate 提供 [`parse_key`]，将形如 `key:<u64>` 的字符串转换为
//! [`types::KeyId`]。解析要求前缀严格为 `key:`，其后的内容必须能解析为
//! `u64`；函数不会裁剪首尾空白，也不接受其它前缀或归一化形式。

pub mod types {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct KeyId(pub u64);
}

/// 将 `key:<u64>` 形式的字符串解析为 [`types::KeyId`]。
///
/// 输入必须以字面量 `key:` 开头，其后剩余部分需能被解析为 `u64`。
/// 函数不会裁剪首尾空白，也不接受大小写变体或其它前缀。
///
/// # Errors
///
/// 当输入缺少 `key:` 前缀时返回 `"missing key: prefix"`；
/// 当前缀后的内容无法解析为 `u64` 时返回 `"invalid u64"`。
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
/// assert_eq!(parse_key("key:not-a-number"), Err("invalid u64"));
/// ```
pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
    let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
    let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
    Ok(types::KeyId(num))
}
