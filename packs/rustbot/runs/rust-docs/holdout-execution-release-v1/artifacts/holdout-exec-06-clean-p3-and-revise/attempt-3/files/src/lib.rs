//! 有界计数器。
//!
//! 本模块提供 [`BoundedCounter`]：一个在构造时固定上限、只能单调递增的
//! `u32` 计数器。所有递增操作都会同时检查 `u32` 溢出与上限，任一条件
//! 不满足时返回错误且不改变内部状态。

/// 带上限的计数器。
///
/// # 不变量
///
/// 一个合法的 `BoundedCounter` 实例始终满足：
///
/// - `max > 0`：上限在构造时保证非零；
/// - `value <= max`：当前值不会超过上限。
///
/// 不变量由 [`BoundedCounter::new`] 的校验和
/// [`BoundedCounter::increment`] 的边界检查共同维持。
pub struct BoundedCounter {
    value: u32,
    max: u32,
}

impl BoundedCounter {
    /// 创建初始值为 `0`、上限为 `max` 的计数器。
    ///
    /// # Errors
    ///
    /// 当 `max` 为 `0` 时返回 `Err`，因为零上限无法满足结构体
    /// `max > 0` 的不变量。
    pub fn new(max: u32) -> Result<Self, &'static str> {
        if max == 0 {
            return Err("max must be non-zero");
        }
        Ok(Self { value: 0, max })
    }

    /// 将当前值增加 `step`，并返回增加后的值。
    ///
    /// 操作是原子的：成功时更新 `value`，失败时不修改内部状态。
    ///
    /// # Errors
    ///
    /// 以下情况返回 `Err` 且计数保持不变：
    ///
    /// - `value + step` 超出 `u32` 范围（`u32` 溢出）；
    /// - 增加后的值超过 [`BoundedCounter`] 的上限 `max`。
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
