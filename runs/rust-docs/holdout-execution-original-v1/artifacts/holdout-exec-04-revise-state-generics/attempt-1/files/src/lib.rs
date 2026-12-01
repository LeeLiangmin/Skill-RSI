//! 类型状态通道的构造入口。
//!
//! 本 crate 用 [`Channel`] 与 [`state::Connected`] 表达一个已连接的通道：调用方经
//! [`Channel::connect`] 完成参数校验后获得 `Channel<state::Connected>`，再通过其方法
//! 读取通道标识。非法参数按严重程度分别以 panic 或错误值报告。

/// 通道状态标记类型集合。
///
/// 状态类型仅作为 [`Channel`] 的类型参数，用于在类型层面区分通道所处的阶段。
pub mod state {
    /// 表示通道已完成连接，可作为 [`Channel`](super::Channel) 的状态参数。
    #[derive(Debug, Clone, PartialEq, Eq)]
    pub struct Connected;
}

/// 绑定到状态类型 `S` 的通道句柄。
///
/// 状态类型参数用于在类型层面区分通道的生命周期阶段，目前仅实现了
/// `Channel<state::Connected>` 的构造与访问方法。由于字段私有且没有其他构造函数，
/// 外部调用方只能通过 [`Channel::connect`] 创建实例。
#[derive(Debug)]
pub struct Channel<S> {
    id: u32,
    _state: std::marker::PhantomData<S>,
}

impl Channel<state::Connected> {
    /// 校验参数并构造一个已连接状态的通道。
    ///
    /// 成功时返回 `Channel<state::Connected>`，其中 `id` 作为通道标识，`host`
    /// 为目标主机地址。
    ///
    /// # Errors
    ///
    /// 当 `host` 去除首尾空白后为空时返回 `Err("empty host")`。
    ///
    /// # Panics
    ///
    /// 当 `id` 为 `0` 时 panic；`0` 被保留为无效的通道标识。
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
