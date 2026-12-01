pub fn base_val() -> i32 { 1 }
#[cfg(feature = "extra")]
pub fn extra_val() -> i32 { 42 }
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn test_base_ok() { assert_eq!(base_val(), 1); }
    #[cfg(feature = "extra")]
    #[test]
    fn test_extra_feature() { assert_eq!(extra_val(), 42); }
}
