pub fn apply_discount(price: i32, pct: i32) -> i32 { price - pct }
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_zero_discount() { assert_eq!(apply_discount(100, 0), 100); }
    #[test]
    fn test_discount_calc() { assert_eq!(apply_discount(100, 20), 75); }
}
