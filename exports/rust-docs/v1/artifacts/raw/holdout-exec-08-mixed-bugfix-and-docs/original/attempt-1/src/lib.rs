/// 将整数限制在 `0` 到 `100` 之间，并转换为百分比。
///
/// 小于等于 `0` 的值返回 `0`，大于等于 `100` 的值返回 `100`，其余值原样返回。
///
/// # Examples
///
/// ```
/// use holdout_clamp_mixed::clamp_percent;
///
/// assert_eq!(clamp_percent(-5), 0);
/// assert_eq!(clamp_percent(42), 42);
/// assert_eq!(clamp_percent(150), 100);
/// ```
pub fn clamp_percent(v: i32) -> u8 {
    if v < 0 {
        return 0;
    }
    if v > 100 {
        return 100;
    }
    v as u8
}
