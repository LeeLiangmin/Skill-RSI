//! 使用类型状态（typestate）约束通道生命周期的示例 crate。
//!
//! 本 crate 通过泛型状态参数在编译期区分通道所处的阶段，避免在运行时
//! 检查状态是否合法。
//!
//! # 模块导航
//!
//! - [`state`]：状态标记模块，目前提供 [`state::Connected`]。
//! - [`Channel`]：通道句柄，其状态由类型参数 `S` 表示；当前仅实现
//!   `Channel<state::Connected>`。
//!
//! # 示例
//!
//! ```
//! use holdout_channel_docs::Channel;
//!
//! let channel = Channel::connect(1, "localhost").unwrap();
//! assert_eq!(channel.id(), 1);
//! ```

/// 通道状态标记类型。
///
/// 该模块以零大小类型表示 [`Channel`] 所处的生命周期阶段，
/// 供类型参数选择，以便在编译期限制可用的操作。
pub mod state {
    /// 表示通道已建立连接的状态标记。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Connected;
}

/// 由类型参数 `S` 表示当前状态的通道句柄。
///
/// `S` 为状态标记（例如 [`state::Connected`]），不同状态决定可用的方法集合。
/// 目前仅提供 `S = state::Connected` 的实现，可通过 [`Channel::connect`] 构造。
#[derive(Debug)]
pub struct Channel<S> {
    id: u32,
    _state: std::marker::PhantomData<S>,
}

impl Channel<state::Connected> {
    /// 使用给定的 `id` 与主机地址创建已连接状态的通道。
    ///
    /// # Errors
    ///
    /// 当 `host` 去除首尾空白后为空时返回 `Err`，其中包含静态错误描述。
    ///
    /// # Panics
    ///
    /// 当 `id` 为 `0` 时 panic，该编号被保留为无效通道编号。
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

    /// 返回该通道的编号。
    pub fn id(&self) -> u32 {
        self.id
    }
}
