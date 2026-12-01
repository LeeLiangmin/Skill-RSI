#[repr(C)]
pub struct BufferHandle {
    pub data: *mut u8,
    pub cap: usize,
}

pub unsafe extern "C" fn free_handle(handle: *mut BufferHandle) {
    if handle.is_null() {
        return;
    }
    unsafe {
        drop(Box::from_raw(handle));
    }
}
