pub fn compute_score(a: i32, b: i32) -> i32 {
    if a > 0 {
        if b > 0 {
            return a + b;
        }
    }
    return 0;
}
