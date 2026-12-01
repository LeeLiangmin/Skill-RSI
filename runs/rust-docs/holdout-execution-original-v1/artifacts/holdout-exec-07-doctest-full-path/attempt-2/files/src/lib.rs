//! 按键字符串解析为键标识的入口。
//!
//! 本 crate 负责把形如 `key:<u64>` 的输入解析为 [`types::KeyId`]，并将缺失前缀与
//! 数值格式错误统一转换为静态错误字符串。调用方通常通过 [`parse_key`] 进入，
//! 无需直接依赖解析细节。

pub mod types {
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct KeyId(pub u64);
}

/// 把 `key:<u64>` 形式的输入解析为 [`types::KeyId`]。
///
/// 仅当 `input` 以字面量 `key:` 开头且其后部分可按十进制解析为 `u64` 时成功；
/// 其余情况返回静态错误字符串，调用方可通过内容区分失败原因。
///
/// # Errors
///
/// - 当 `input` 不以 `key:` 开头时，返回 `"missing key: prefix"`。
/// - 当 `key:` 之后的内容无法解析为 `u64` 时，返回 `"invalid u64"`。
///
/// # Examples
///
/// ```
/// use holdout_key_parser::parse_key;
/// use holdout_key_parser::types::KeyId;
///
/// assert_eq!(parse_key("key:42"), Ok(KeyId(42)));
/// assert_eq!(parse_key("42"), Err("missing key: prefix"));
/// assert_eq!(parse_key("key:abc"), Err("invalid u64"));
/// ```
pub fn parse_key(input: &str) -> Result<types::KeyId, &'static str> {
    let trimmed = input.strip_prefix("key:").ok_or("missing key: prefix")?;
    let num = trimmed.parse::<u64>().map_err(|_| "invalid u64")?;
    Ok(types::KeyId(num))
}
