//! 带类型状态的数据包解析示例。
//!
//! # 模块导航
//!
//! - [`internal`]：存放状态标记类型 [`internal::Validated`]。
//! - [`Packet`]：通用数据包容器，通过类型参数区分校验状态。
//!
//! # 状态与入口
//!
//! 解析能力仅在已校验状态 `Packet<internal::Validated>` 上提供。可通过
//! [`Packet::parse`] 创建已校验数据包，并用 [`Packet::len`] 读取负载的字节长度。

/// 状态标记模块。
///
/// 提供用于标注 [`Packet`] 状态的状态类型。
pub mod internal {
    /// 标记数据包已完成校验的状态。
    ///
    /// 该类型仅作为 [`Packet`](crate::Packet) 的类型参数使用，不承载数据。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Validated;
}

/// 带类型状态参数的数据包容器。
///
/// 类型参数 `State` 仅用于标记状态，不占用运行时存储。已校验数据包的类型为
/// `Packet<internal::Validated>`，可通过 [`Packet::parse`] 构造。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Packet<State> {
    payload: Vec<u8>,
    _state: std::marker::PhantomData<State>,
}

impl Packet<internal::Validated> {
    /// 从原始字节解析并校验数据包。
    ///
    /// 成功时返回类型为 `Packet<internal::Validated>` 的数据包，其负载是 `raw`
    /// 的拷贝。
    ///
    /// # Errors
    ///
    /// 当 `raw` 为空时返回 `Err("empty packet")`；当 `raw.len()` 大于
    /// `max_size` 时返回 `Err("packet too large")`。
    ///
    /// # Panics
    ///
    /// 当 `max_size` 为 `0` 时 panic，panic 信息为 `max_size must be positive`。
    ///
    /// # Examples
    ///
    /// ```
    /// use dev_packet_docs::internal::Validated;
    /// use dev_packet_docs::Packet;
    ///
    /// let packet: Packet<Validated> = Packet::parse(b"hello", 8).unwrap();
    /// assert_eq!(packet.len(), 5);
    ///
    /// assert!(Packet::<Validated>::parse(b"", 8).is_err());
    /// assert!(Packet::<Validated>::parse(b"too long", 3).is_err());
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

    /// 返回数据包负载的字节长度。
    pub fn len(&self) -> usize {
        self.payload.len()
    }
}
