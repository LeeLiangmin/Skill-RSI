pub fn bad_cond(x: i32) -> bool {
    if {
        let y = x + 2;
        y > 0
    } {
        true
    } else {
        false
    }
}
