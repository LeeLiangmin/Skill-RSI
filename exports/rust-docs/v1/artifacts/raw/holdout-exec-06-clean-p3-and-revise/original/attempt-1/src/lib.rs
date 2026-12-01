//! 有界计数器。
//!
//! 本 crate 提供 [`BoundedCounter`]，用于在固定上界内累加计数。调用方通过
//! [`BoundedCounter::new`] 创建实例，再通过 [`BoundedCounter::increment`] 递增。
//! 所有失败路径均以 `&'static str` 返回错误说明，不会 panic。

/// 上界固定的计数器。
///
/// # 不变量
///
/// 实例始终满足：
///
/// - `max > 0`：由构造时校验，`0` 会被拒绝。
/// - `value <= max`：每次递增在写入前检查，越界时不更新 `value`。
pub struct BoundedCounter {
    value: u32,
    max: u32,
}

impl BoundedCounter {
    /// 使用指定上界创建一个初始值为 `0` 的计数器。
    ///
    /// # Errors
    ///
    /// 当 `max` 为 `0` 时返回 `Err`，因为上界必须为正数。
    pub fn new(max: u32) -> Result<Self, &'static str> {
        if max == 0 {
            return Err("max must be non-zero");
        }
        Ok(Self { value: 0, max })
    }

    /// 将计数增加 `step` 并返回更新后的值。
    ///
    /// # Errors
    ///
    /// 以下情况返回 `Err` 且不修改当前值：
    ///
    /// - `value + step` 超出 `u32` 范围。
    /// - 相加结果大于 `max`，即会突破上界。
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
