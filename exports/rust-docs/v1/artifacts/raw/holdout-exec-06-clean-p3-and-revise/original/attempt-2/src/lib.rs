//! 有界计数器。
//!
//! 本 crate 提供 [`BoundedCounter`]：一个带非零上界、当前值始终不超过上界的计数器。
//! 典型用法是通过 [`BoundedCounter::new`] 构造，再调用 [`BoundedCounter::increment`] 递增。
//! 所有失败都以 `Result` 返回，不修改已有状态。

/// 带有上界约束的计数器。
///
/// # 不变量
///
/// - `max > 0`：由 [`BoundedCounter::new`] 拒绝零上界来保证。
/// - `value <= max`：由 [`BoundedCounter::new`] 将 `value` 初始化为 0，
///   以及 [`BoundedCounter::increment`] 在写入前检查上界来保证。
pub struct BoundedCounter {
    /// 当前值，始终满足 `value <= max`。
    value: u32,
    /// 非零上界。
    max: u32,
}

impl BoundedCounter {
    /// 创建一个当前值为 0、上界为 `max` 的计数器。
    ///
    /// # Errors
    ///
    /// 当 `max == 0` 时返回错误，因为零上界不满足 `max > 0` 不变量。
    pub fn new(max: u32) -> Result<Self, &'static str> {
        if max == 0 {
            return Err("max must be non-zero");
        }
        Ok(Self { value: 0, max })
    }

    /// 将计数器增加 `step`，并返回更新后的值。
    ///
    /// 增加后的值不得超过上界，失败时计数器保持不变。
    ///
    /// # Errors
    ///
    /// - `value + step` 超出 `u32` 表示范围时返回错误。
    /// - 增加后的值大于 `max` 时返回错误。
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
