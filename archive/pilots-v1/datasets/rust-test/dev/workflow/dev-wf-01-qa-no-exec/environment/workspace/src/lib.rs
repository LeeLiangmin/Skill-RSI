pub fn double(x: i32) -> i32 { x * 2 }
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_broken() { assert_eq!(double(3), 7); }
}
