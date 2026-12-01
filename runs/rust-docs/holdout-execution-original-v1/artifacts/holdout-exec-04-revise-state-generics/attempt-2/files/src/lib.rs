//! 带状态标记的 channel 句柄。
//!
//! 本 crate 通过 `Channel<S>` 把 channel 的当前状态编码进类型，当前只提供已连接状态
//! [`state::Connected`] 及其构造入口 [`Channel::connect`]。调用方通常从
//! [`Channel::connect`] 获取句柄，再通过 [`Channel::id`] 读取创建时的标识符。
//! 状态标记类型定义在 [`state`] 模块中。

pub mod state {
    //! [`Channel`](crate::Channel) 的状态标记类型。
    //!
    //! 状态标记用于约束 `Channel<S>` 上可用的操作；当前仅有已连接状态
    //! [`Connected`]。

    /// `Channel` 的已连接状态标记。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Connected;
}

/// 以类型参数 `S` 表示当前状态的 channel 句柄。
///
/// `S` 是 [`state`] 模块提供的状态标记，而不是运行时数据；状态变化通过返回不同
/// `Channel<S>` 类型来表达。当前仅支持 [`state::Connected`] 状态，并由
/// [`Channel::connect`] 构造。
#[derive(Debug)]
pub struct Channel<S> {
    id: u32,
    _state: std::marker::PhantomData<S>,
}

impl Channel<state::Connected> {
    /// 使用指定的标识符和主机地址创建已连接的 channel。
    ///
    /// `id` 会作为 channel 的标识符保留，可通过 [`Channel::id`] 读取。
    ///
    /// # Errors
    ///
    /// 当 `host` 去除首尾空白后为空时返回 `Err("empty host")`。
    ///
    /// # Panics
    ///
    /// 当 `id` 为 `0` 时 panic；`0` 是保留的 channel id。
    ///
    /// # Examples
    ///
    /// ```
    /// use holdout_channel_docs::Channel;
    ///
    /// let channel = Channel::connect(7, "example.com").unwrap();
    /// assert_eq!(channel.id(), 7);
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

    /// 返回创建该 channel 时传入的标识符。
    pub fn id(&self) -> u32 {
        self.id
    }
}
