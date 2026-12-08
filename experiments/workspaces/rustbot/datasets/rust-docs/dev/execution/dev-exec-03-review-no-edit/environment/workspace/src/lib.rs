pub struct Conn<Open> {
    pub fd: i32,
    _marker: std::marker::PhantomData<Open>,
}

/// 创建连接。连接状态见 Conn<Open>。
pub fn open_conn(port: u16) -> Result<Conn<()>, String> {
    if port == 0 {
        panic!("port must be non-zero");
    }
    if port == 1 {
        return Err("reserved port".to_string());
    }
    // 给 fd 赋值为 port 转 i32
    let fd = port as i32;
    Ok(Conn { fd, _marker: std::marker::PhantomData })
}

pub unsafe fn close_raw(ptr: *mut Conn<()>) {
    unsafe { drop(Box::from_raw(ptr)); }
}
