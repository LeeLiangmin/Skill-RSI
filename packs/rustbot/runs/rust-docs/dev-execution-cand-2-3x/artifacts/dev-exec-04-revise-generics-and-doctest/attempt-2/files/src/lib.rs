//! 带状态标记的数据包解析工具。
//!
//! 本 crate 的核心类型是 [`Packet`]，它以泛型参数标记数据包所处的校验
//! 阶段。对外的构造与读取方法集中在已校验实例上：[`Packet::parse`] 从
//! 原始字节构造并校验数据包，[`Packet::len`] 返回负载长度。
//!
//! # 模块导航
//!
//! - [`internal`]：内部状态标记模块，包含已校验状态 [`internal::Validated`]。
//!
//! # 状态说明
//!
//! 数据包的具体状态由 [`Packet`] 的泛型参数区分；当前只有
//! `internal::Validated` 状态暴露了 [`Packet::parse`] 与 [`Packet::len`]。

pub mod internal {
    /// 已校验状态的标记类型，本身不携带数据。
    ///
    /// 该类型定义在内部模块中，未在 crate 根部重导出，外部使用时需通过
    /// `dev_packet_docs::internal::Validated` 完整路径引用。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Validated;
}

/// 携带状态类型参数 `State` 的字节数据包。
///
/// 状态参数用于标记数据包所处的校验阶段。只有处于
/// [`internal::Validated`] 状态的实例才提供 [`Packet::parse`] 与
/// [`Packet::len`]，因此通常通过 [`Packet::parse`] 获得可用实例。
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Packet<State> {
    payload: Vec<u8>,
    _state: std::marker::PhantomData<State>,
}

impl Packet<internal::Validated> {
    /// 从原始字节构造并校验数据包。
    ///
    /// `raw` 的内容会被复制到包内，`max_size` 是允许的最大字节长度。
    ///
    /// # Errors
    ///
    /// - `raw` 为空时返回 `"empty packet"`。
    /// - `raw.len() > max_size` 时返回 `"packet too large"`。
    ///
    /// # Panics
    ///
    /// 当 `max_size == 0` 时 panic，此时不存在任何可容纳的数据包长度。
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
    /// assert!(Packet::<Validated>::parse(b"hello", 4).is_err());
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
