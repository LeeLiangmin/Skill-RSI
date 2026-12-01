pub fn ok_fn(x: i32) -> i32 { x + 1 }

#[cfg(feature = "extra")]
pub fn extra_cond(x: i32) -> bool {
    if {
        let t = x * 2;
        t > 10
    } {
        true
    } else {
        false
    }
}
