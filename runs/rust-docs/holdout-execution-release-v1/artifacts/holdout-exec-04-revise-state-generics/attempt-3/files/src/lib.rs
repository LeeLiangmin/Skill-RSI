//! 带类型状态标记的通道句柄。
//!
//! # 模块导航
//!
//! - [`state`]：通道状态标记类型，例如 [`state::Connected`]。
//! - [`Channel`]：通道句柄，通过状态类型参数区分通道所处的状态。
//! - [`Channel::connect`]：创建已连接通道 `Channel<state::Connected>`。

/// 通道状态标记。
///
/// 状态类型本身不携带运行时数据，仅用于在类型系统中区分通道状态。
pub mod state {
    /// 表示通道已完成连接。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Connected;
}

/// 通道句柄。
///
/// 状态参数 `S` 用于在类型层面标记通道所处的状态；当前仅为
/// `Channel<state::Connected>` 提供构造与访问方法。
#[derive(Debug)]
pub struct Channel<S> {
    id: u32,
    _state: std::marker::PhantomData<S>,
}

impl Channel<state::Connected> {
    /// 创建并返回已连接的通道。
    ///
    /// `id` 为调用方分配的非零通道标识，后续可通过 [`Channel::id`] 读取；
    /// `host` 为连接目标地址，去除首尾空白后不得为空。
    ///
    /// # Errors
    ///
    /// 当 `host` 去除首尾空白后为空时返回错误，错误信息为 `"empty host"`。
    ///
    /// # Panics
    ///
    /// 当 `id` 为 `0` 时 panic，因为 `0` 被保留为无效通道标识。
    ///
    /// # Examples
    ///
    /// ```
    /// use holdout_channel_docs::{state::Connected, Channel};
    ///
    /// let channel: Channel<Connected> = Channel::connect(1, "example.test").unwrap();
    /// assert_eq!(channel.id(), 1);
    /// ```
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

    /// 返回创建通道时传入的通道标识。
    pub fn id(&self) -> u32 {
        self.id
    }
}
