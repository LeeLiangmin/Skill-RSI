//! 带状态标记的通道入口。
//!
//! 本 crate 通过类型参数记录通道当前所处的状态，外部可用的构造入口是
//! [`Channel::connect`]，它返回处于 `state::Connected` 状态的 `Channel<state::Connected>`。
//! 状态类型定义在 [`state`] 模块中。

/// 通道状态标记。
pub mod state {
    /// 表示通道已建立连接。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Connected;
}

/// 以类型参数 `S` 记录当前状态的通道。
///
/// 通道只能通过 [`Channel::connect`] 构造，该方法返回 `Channel<state::Connected>`。
/// `S` 仅用于在类型层面区分通道状态，不参与运行时数据存储。
#[derive(Debug)]
pub struct Channel<S> {
    id: u32,
    _state: std::marker::PhantomData<S>,
}

impl Channel<state::Connected> {
    /// 使用通道标识和主机地址建立已连接状态的通道。
    ///
    /// # Errors
    ///
    /// 当 `host` 去除首尾空白后为空时返回 `Err("empty host")`。
    ///
    /// # Panics
    ///
    /// 当 `id` 为 `0` 时 panic；`0` 是保留的通道标识。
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
