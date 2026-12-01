//! 有界计数器。
//!
//! 本 crate 提供 [`BoundedCounter`]：一个带 `u32` 上界的计数器，在自增时显式
//! 检测溢出与越界，而不是静默回绕。

/// 以 `max` 为上界、当前值从 `0` 开始的计数器。
///
/// # 不变量
///
/// 任一实例在构造后始终满足：
///
/// - `max > 0`：由 [`BoundedCounter::new`] 保证，零上界无法构造；
/// - `value <= max`：由 [`BoundedCounter::increment`] 保证，越界更新会被拒绝。
pub struct BoundedCounter {
    value: u32,
    max: u32,
}

impl BoundedCounter {
    /// 创建当前值为 `0`、上界为 `max` 的计数器。
    ///
    /// # Errors
    ///
    /// 当 `max == 0` 时返回 `Err("max must be non-zero")`，以保证不变量 `max > 0`。
    pub fn new(max: u32) -> Result<Self, &'static str> {
        if max == 0 {
            return Err("max must be non-zero");
        }
        Ok(Self { value: 0, max })
    }

    /// 将当前值增加 `step`，成功时返回更新后的值。
    ///
    /// # Errors
    ///
    /// 出错时不会修改当前值：
    ///
    /// - `value + step` 超出 `u32` 范围时返回 `Err("u32 overflow")`；
    /// - 增加后的值大于 `max` 时返回 `Err("exceeds max bound")`。
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
