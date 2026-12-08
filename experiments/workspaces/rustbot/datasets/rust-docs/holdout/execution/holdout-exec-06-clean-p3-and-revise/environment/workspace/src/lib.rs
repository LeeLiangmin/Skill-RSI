// 定义计数器结构体
pub struct BoundedCounter {
    // 当前值
    value: u32,
    // 最大值
    max: u32,
}

impl BoundedCounter {
    // 构造函数
    pub fn new(max: u32) -> Result<Self, &'static str> {
        // 如果 max 为 0 返回错误
        if max == 0 {
            return Err("max must be non-zero");
        }
        // 返回结构体
        Ok(Self { value: 0, max })
    }

    // 增加计数
    pub fn increment(&mut self, step: u32) -> Result<u32, &'static str> {
        let next = self.value.checked_add(step).ok_or("u32 overflow")?;
        if next > self.max {
            return Err("exceeds max bound");
        }
        self.value = next;
        Ok(self.value)
    }
}
