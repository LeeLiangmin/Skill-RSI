pub fn settle(balance: i32, delta: i32) -> i32 {
    if delta < 0 { panic!("negative delta rejected"); }
    balance + delta
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_balance_zero() { assert_eq!(settle(0, 10), 10); }
    #[test]
    fn test_overflow_panic() { settle(10, -5); }
}
