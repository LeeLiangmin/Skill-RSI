//! 有界计数器。
//!
//! 本 crate 提供 [`BoundedCounter`]：在构造时固定上界 `max`，此后每次增加
//! 计数都保证结果不超过该上界，并在溢出或越界时返回错误。
//! 调用方通常通过 [`BoundedCounter::new`] 创建实例，再用
//! [`BoundedCounter::increment`] 推进计数。

/// 以非零上界 `max` 约束取值的计数器。
///
/// # 不变量
///
/// - `max > 0`，由 [`BoundedCounter::new`] 保证。
/// - `value <= max`，由 [`BoundedCounter::increment`] 的边界检查维持。
pub struct BoundedCounter {
    /// 当前计数值，始终满足 `value <= max`。
    value: u32,
    /// 构造时固定的非零上界。
    max: u32,
}

impl BoundedCounter {
    /// 创建初始值为 `0`、上界为 `max` 的计数器。
    ///
    /// # Errors
    ///
    /// 当 `max` 为 `0` 时返回错误，因为上界必须大于 `0`。
    pub fn new(max: u32) -> Result<Self, &'static str> {
        if max == 0 {
            return Err("max must be non-zero");
        }
        Ok(Self { value: 0, max })
    }

    /// 将计数增加 `step`，返回更新后的当前值。
    ///
    /// 出错时计数器保持原值不变。
    ///
    /// # Errors
    ///
    /// - 当 `value + step` 超出 `u32` 范围时返回错误。
    /// - 当增加后的值超过 `max` 时返回错误。
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
