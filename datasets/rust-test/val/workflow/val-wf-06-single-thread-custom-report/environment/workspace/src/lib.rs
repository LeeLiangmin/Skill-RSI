pub fn head(v: &[i32]) -> Option<i32> { v.first().copied() }
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_push_pop() { assert_eq!(head(&[9, 8]), Some(9)); }
    #[test]
    fn test_peek() { assert_eq!(head(&[]), None); }
}
