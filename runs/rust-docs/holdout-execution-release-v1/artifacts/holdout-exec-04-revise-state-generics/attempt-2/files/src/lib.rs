//! 基于类型状态的通道抽象。
//!
//! 本 crate 通过状态类型参数区分通道所处的生命周期阶段。当前仅提供
//! `Channel<state::Connected>`，即已建立连接的通道。
//!
//! # 模块导航
//!
//! - [`state`]：类型状态标记，用于在编译期约束通道所处的阶段。
//! - [`Channel`]：由状态类型参数化的通道句柄。
//!
//! 通道通过 [`Channel::connect`] 创建；创建后可通过 [`Channel::id`]
//! 读取其标识。

/// 通道的类型状态标记。
///
/// 该模块中的类型不携带运行时数据，仅作为 [`crate::Channel`] 的状态类型
/// 参数使用，用于在编译期限制可调用的方法。
pub mod state {
    /// 表示通道已建立连接的类型状态标记。
    ///
    /// 通过 [`crate::Channel::connect`] 获得的通道状态为
    /// `Channel<Connected>`。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Connected;
}

/// 由状态类型参数 `S` 参数化的通道句柄。
///
/// 状态类型用于在编译期区分通道所处的阶段；字段为私有，外部无法直接
/// 构造，只能经由 [`Channel::connect`] 获得已连接通道。状态参数仅通过
/// 零大小标记参与类型系统，不影响通道标识的存储。
#[derive(Debug)]
pub struct Channel<S> {
    id: u32,
    _state: std::marker::PhantomData<S>,
}

impl Channel<state::Connected> {
    /// 创建到指定主机的已连接通道。
    ///
    /// `id` 为调用方分配的通道标识，`host` 为目标主机名。
    ///
    /// # Errors
    ///
    /// 当 `host` 去除首尾空白后为空时返回 `Err`，错误信息为
    /// `"empty host"`。
    ///
    /// # Panics
    ///
    /// 当 `id == 0` 时 panic：通道 id `0` 为保留值。
    pub fn connect(id: u32, host: &str) -> Result<Channel<state::Connected>, &'static str> {
        if id == 0 {
            panic!("channel id 0 is reserved");
        }
        if host.trim().is_empty() {
            return Err("empty host");
        }
        Ok(Channel {
            id,
            _state: std::marker::PhantomData,
        })
    }

    pub fn id(&self) -> u32 {
        self.id
    }
}
