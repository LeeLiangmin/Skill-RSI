//! 数据包类型状态标记与解析入口。
//!
//! 本 crate 使用 [`Packet`] 的泛型状态参数区分数据包所处的处理阶段：
//! [`Packet::parse`] 成功后得到状态为 `Packet<internal::Validated>` 的实例，
//! 表示字节内容已通过长度校验，随后可调用 [`Packet::len`] 读取负载长度。
//!
//! 典型调用路径：[`Packet::parse`] -> [`Packet::len`]。状态类型
//! [`internal::Validated`] 未在 crate 根部重新导出，crate 外引用时需使用完整
//! 路径 `dev_packet_docs::internal::Validated`，crate 内写作
//! `crate::internal::Validated`。

pub mod internal {
    /// 表示数据包已通过解析校验的类型状态标记。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Validated;
}

/// 带有类型状态标记的数据包。
///
/// 泛型参数 `State` 在编译期区分数据包所处的处理阶段，例如解析成功后的
/// `Packet<internal::Validated>`。实例只能通过 [`Packet::parse`] 在
/// `Packet<internal::Validated>` 上构造。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Packet<State> {
    payload: Vec<u8>,
    _state: std::marker::PhantomData<State>,
}

impl Packet<internal::Validated> {
    /// 从原始字节解析并校验数据包。
    ///
    /// 成功时返回状态为 `Packet<internal::Validated>` 的数据包；空输入或长度
    /// 超过 `max_size` 的输入会被拒绝。
    ///
    /// # Errors
    ///
    /// - `raw` 为空时返回 `"empty packet"`。
    /// - `raw.len()` 超过 `max_size` 时返回 `"packet too large"`。
    ///
    /// # Panics
    ///
    /// 当 `max_size` 为 `0` 时 panic，该值必须为正数上限。
    ///
    /// # Examples
    ///
    /// ```
    /// use dev_packet_docs::internal::Validated;
    /// use dev_packet_docs::Packet;
    ///
    /// let packet: Packet<Validated> = Packet::parse(b"hello", 16).unwrap();
    /// assert_eq!(packet.len(), 5);
    /// ```
    pub fn parse(raw: &[u8], max_size: usize) -> Result<Packet<internal::Validated>, &'static str> {
        assert!(max_size > 0, "max_size must be positive");
        if raw.is_empty() {
            return Err("empty packet");
        }
        if raw.len() > max_size {
            return Err("packet too large");
        }
        Ok(Packet {
            payload: raw.to_vec(),
            _state: std::marker::PhantomData,
        })
    }

    /// 返回已校验数据包的负载字节长度。
    ///
    /// 该长度等于 [`Packet::parse`] 接收的原始字节长度。
    pub fn len(&self) -> usize {
        self.payload.len()
    }
}
