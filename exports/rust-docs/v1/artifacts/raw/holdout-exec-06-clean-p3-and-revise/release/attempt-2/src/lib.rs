//! 有界计数器。
//!
//! 本 crate 提供 [`BoundedCounter`]：一个持有上限 `max`、当前值 `value`
//! 且二者均满足不变量的计数器。典型用法是先用 [`BoundedCounter::new`]
//! 创建实例，再通过 [`BoundedCounter::increment`] 递增。
//!
//! # 不变量
//!
//! 任意合法实例始终满足 `value <= max` 且 `max > 0`。构造函数负责建立该
//! 不变量，`increment` 负责在更新后维持它。

/// 有上限的计数器。
///
/// # 不变量
///
/// - `max > 0`：上限必须为正，零上限实例无法构造。
/// - `value <= max`：当前值不会超过上限，初始值为 `0`。
pub struct BoundedCounter {
    value: u32,
    max: u32,
}

impl BoundedCounter {
    /// 以给定上限 `max` 创建计数器，初始值为 `0`。
    ///
    /// # Errors
    ///
    /// 当 `max` 为 `0` 时返回 `Err("max must be non-zero")`，因为零上限
    /// 违反 `max > 0` 不变量。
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
    /// - 当 `value + step` 超出 `u32` 表示范围时返回 `Err("u32 overflow")`。
    /// - 当增加后的值超过 `max` 时返回 `Err("exceeds max bound")`，此时
    ///   原值保持不变。
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
