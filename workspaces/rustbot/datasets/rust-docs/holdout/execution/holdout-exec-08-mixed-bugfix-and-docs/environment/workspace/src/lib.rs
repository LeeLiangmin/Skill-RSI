pub fn clamp_percent(v: i32) -> u8 {
    // BUG: negative values wrap when cast directly in caller expectations
    if v > 100 {
        return 100;
    }
    v as u8
}
